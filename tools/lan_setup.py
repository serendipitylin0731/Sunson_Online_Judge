# -*- coding: utf-8 -*-
"""局域网一键配置 —— 到机房插上网线后跑一遍，确认学生能不能连上。

它做四件事：
  1. 列出本机所有 IPv4 地址，标出哪一个是「学生该用的」，并过滤掉虚拟网卡；
  2. 检查 8000 端口有没有被别的程序占用、OJ 是否已经在跑；
  3. 检查 Windows 防火墙有没有放行这个端口，`--apply` 时自动加一条入站规则；
  4. 检查当前网络是「公用」还是「专用」，公用网络下 Windows 会默默拦掉入站连接。

用法（在项目根目录）：

    python tools\\lan_setup.py                  # 只体检，不改系统
    python tools\\lan_setup.py --apply          # 加防火墙规则（需要管理员）
    python tools\\lan_setup.py --port 8080 --apply
    python tools\\lan_setup.py --fix-network    # 把「公用网络」改成「专用」
    python tools\\lan_setup.py --save           # 顺手写一份 局域网访问说明.txt

普通用户直接双击「一键配置局域网.bat」即可：它会自己申请管理员权限、跑 --apply、
然后把 OJ 启动起来。
"""
import argparse
import ctypes
import os
import re
import socket
import subprocess
import sys
import urllib.request
import webbrowser

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NO_WINDOW = 0x08000000 if os.name == 'nt' else 0

# 这些网卡的名字一看就不是给学生连的
VIRTUAL_HINTS = ('vmware', 'virtualbox', 'hyper-v', 'vethernet', 'wsl', 'tap-', 'tun',
                 'loopback', 'vpn', 'clash', 'zerotier', 'tailscale', 'docker', 'bluetooth')


# ------------------------------------------------------------------ 基础工具
def run(cmd, timeout=20):
    """执行命令并返回 (返回码, 输出)。Windows 下 netsh/ipconfig 输出是本机 ANSI 编码。"""
    try:
        p = subprocess.run(cmd, capture_output=True, timeout=timeout,
                           creationflags=NO_WINDOW)
        raw = (p.stdout or b'') + (p.stderr or b'')
        for enc in ('mbcs', 'utf-8', 'gbk'):
            try:
                return p.returncode, raw.decode(enc)
            except (UnicodeDecodeError, LookupError):
                continue
        return p.returncode, raw.decode('utf-8', 'replace')
    except FileNotFoundError:
        return 127, '找不到命令：%s' % cmd[0]
    except subprocess.TimeoutExpired:
        return 124, '命令超时'


def is_admin():
    if os.name != 'nt':
        return os.geteuid() == 0
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def port_busy(port):
    s = socket.socket()
    s.settimeout(0.4)
    try:
        return s.connect_ex(('127.0.0.1', port)) == 0
    except OSError:
        return False
    finally:
        s.close()


def http_alive(ip, port):
    try:
        with urllib.request.urlopen('http://%s:%d/api/meta' % (ip, port), timeout=2) as r:
            return r.status == 200
    except Exception:
        return False


# ------------------------------------------------------------------ 网卡
def list_adapters():
    """返回 [(适配器名, ip)]，用 ipconfig 解析，中文/英文系统都能认。"""
    code, out = run(['ipconfig'])
    if code != 0:
        return []
    items, current = [], ''
    for line in out.splitlines():
        s = line.strip()
        if not s:
            continue
        # 适配器标题行：「无线局域网适配器 WLAN:」「Ethernet adapter Ethernet:」
        # 只认带「适配器 / adapter」的行，否则「连接特定的 DNS 后缀 . . . :」也会被当成网卡名
        if s.endswith(':') and ('适配器' in s or 'adapter' in s.lower()):
            current = s.rstrip(':').strip()
            continue
        m = re.search(r'IPv4[^:]*:\s*([0-9]{1,3}(?:\.[0-9]{1,3}){3})', s, re.I)
        if m:
            items.append((current or '未知网卡', m.group(1)))
    return items


def is_virtual(name):
    low = name.lower()
    return any(h in low for h in VIRTUAL_HINTS)


def primary_ip():
    """默认路由走的那个 IP；没有外网也能用（UDP connect 不发包，只做路由选路）。"""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(('8.8.8.8', 80))
        ip = s.getsockname()[0]
        s.close()
        if ip and not ip.startswith('127.'):
            return ip
    except Exception:
        pass
    return ''


# ------------------------------------------------------------------ 防火墙 / 网络位置
def firewall_rule(name):
    code, out = run(['netsh', 'advfirewall', 'firewall', 'show', 'rule', 'name=' + name])
    if code != 0:
        return False, out.strip()[:200]
    return (name in out), out.strip()[:200]


def firewall_add(name, port):
    # 先删后加，保证端口改了之后不留旧规则
    run(['netsh', 'advfirewall', 'firewall', 'delete', 'rule', 'name=' + name])
    code, out = run(['netsh', 'advfirewall', 'firewall', 'add', 'rule',
                     'name=' + name, 'dir=in', 'action=allow', 'protocol=TCP',
                     'localport=%d' % port, 'profile=any',
                     'description=星火 OJ 局域网访问（由 lan_setup.py 添加）'])
    return code == 0, out.strip()[:300]


def firewall_delete(name):
    code, out = run(['netsh', 'advfirewall', 'firewall', 'delete', 'rule', 'name=' + name])
    return code == 0, out.strip()[:200]


def network_profiles():
    """返回 [(名称, Public/Private/DomainAuthenticated)]。"""
    ps = ('Get-NetConnectionProfile | ForEach-Object '
          '{ "$($_.Name)|$($_.NetworkCategory)" }')
    code, out = run(['powershell', '-NoProfile', '-NonInteractive', '-Command', ps], timeout=25)
    if code != 0:
        return []
    res = []
    for line in out.splitlines():
        line = line.strip()
        if '|' in line:
            name, cat = line.rsplit('|', 1)
            if cat.strip():
                res.append((name.strip(), cat.strip()))
    return res


def set_private(name):
    ps = ("Set-NetConnectionProfile -Name '%s' -NetworkCategory Private" % name.replace("'", "''"))
    code, out = run(['powershell', '-NoProfile', '-NonInteractive', '-Command', ps], timeout=25)
    return code == 0, out.strip()[:300]


# ------------------------------------------------------------------ 报告
def human_size(n):
    return '%.1f MB' % (n / 1024.0 / 1024.0) if n > 1024 * 1024 else '%.0f KB' % (n / 1024.0)


def main():
    ap = argparse.ArgumentParser(description='星火 OJ 局域网配置')
    ap.add_argument('--port', type=int, default=8000)
    ap.add_argument('--apply', action='store_true', help='添加防火墙入站规则（需要管理员）')
    ap.add_argument('--fix-network', action='store_true', help='把「公用网络」改成「专用」')
    ap.add_argument('--save', action='store_true', help='写一份 局域网访问说明.txt')
    ap.add_argument('--open', action='store_true', help='用浏览器打开访问地址')
    ap.add_argument('--remove-rule', action='store_true', help='删掉本脚本添加的防火墙规则')
    args = ap.parse_args()

    port = args.port
    rule = 'SparkOJ-%d' % port
    admin = is_admin()
    adapters = list_adapters()
    best = primary_ip()

    lines = []
    def say(text=''):
        print(text)
        lines.append(text)

    say('=' * 60)
    say('  星火 OJ · 局域网配置检查')
    say('=' * 60)
    say('  项目目录  : %s' % BASE)
    say('  主机名    : %s' % socket.gethostname())
    say('  权限      : %s' % ('管理员' if admin else '普通用户（改防火墙需要管理员）'))
    say('  监听端口  : %d' % port)
    say('')

    # ---- 地址
    say('本机 IPv4 地址：')
    usable = []
    if not adapters:
        say('  （没有读到网卡信息，请确认已插网线 / 连上 Wi-Fi）')
    for name, ip in adapters:
        virtual = is_virtual(name) or ip.startswith('127.')
        tag = ''
        if ip == best:
            tag = '  ← 推荐给学生用'
        elif virtual:
            tag = '  （虚拟网卡，学生通常连不上）'
        elif ip.startswith('169.254.'):
            tag = '  （169.254 开头 = 没拿到 DHCP 地址，检查网线）'
        if not virtual and not ip.startswith('169.254.'):
            usable.append((name, ip))
        say('  %-16s %-28s%s' % (ip, name[:26], tag))
    say('')

    if not usable:
        say('  [!] 没有找到可用的局域网地址：学生现在连不上。')
        say('      请检查：网线是否插好 / 是否连上了机房的 Wi-Fi / 是否拿到了 192.168 或 10 开头的地址。')
        say('')

    # ---- 端口与服务
    busy = port_busy(port)
    alive = http_alive('127.0.0.1', port) if busy else False
    say('端口 %d：%s' % (port, '已被占用（可能是 OJ 已经在跑）' if busy else '空闲'))
    if busy:
        say('  本机 HTTP 探测：%s' % ('能正常响应 /api/meta，OJ 正在运行' if alive
                                     else '端口被占用，但不是 OJ —— 换端口或先关掉占用程序'))
    elif usable:
        say('  OJ 还没启动：双击「启动OJ.bat」或在项目目录执行 python app.py %d' % port)
    say('')

    # ---- 防火墙
    exists, detail = firewall_rule(rule)
    say('防火墙规则「%s」：%s' % (rule, '已存在' if exists else '不存在'))
    if not exists:
        if not admin:
            say('  没有管理员权限，加不了规则。双击「一键配置局域网.bat」会自动提权。')
        elif args.apply:
            ok, msg = firewall_add(rule, port)
            say('  已添加：TCP %d 入站放行（所有网络类型）' % port if ok else '  添加失败：%s' % msg)
            exists = ok
        else:
            say('  加 --apply 自动添加，或双击「一键配置局域网.bat」。')
    elif args.apply and admin:
        ok, msg = firewall_add(rule, port)
        say('  已刷新规则（端口 %d）。' % port if ok else '  刷新失败：%s' % msg)
    say('')

    # ---- 网络位置
    profiles = network_profiles()
    if profiles:
        say('网络位置：')
        for name, cat in profiles:
            label = {'Public': '公用（Windows 会拦入站，学生连不上）',
                     'Private': '专用（可以正常访问）',
                     'DomainAuthenticated': '域网络'}.get(cat, cat)
            say('  %-28s %s' % (name[:26], label))
            if cat == 'Public' and args.fix_network:
                if not admin:
                    say('    → 需要管理员权限才能改。')
                else:
                    ok, msg = set_private(name)
                    say('    → %s' % ('已改成专用网络' if ok else '修改失败：%s' % msg))
            elif cat == 'Public':
                say('    → 加 --fix-network 自动改成专用，或手动在「网络和共享中心」里改。')
        say('')

    # ---- 结论
    say('=' * 60)
    if usable:
        ip = best or usable[0][1]
        say('  学生浏览器访问： http://%s:%d' % (ip, port))
        if len(usable) > 1:
            for _, alt in usable[1:]:
                say('  备用地址：       http://%s:%d' % (alt, port))
        say('  （学生必须和这台电脑在同一个局域网 / 同一网段）')
    else:
        say('  暂时没有可用地址，先解决网络连接。')
    say('=' * 60)

    if args.remove_rule:
        ok, msg = firewall_delete(rule)
        print('\n删除规则「%s」：%s' % (rule, '成功' if ok else msg))

    if args.save:
        path = os.path.join(BASE, '局域网访问说明.txt')
        with open(path, 'w', encoding='utf-8-sig') as f:
            f.write('\n'.join(lines) + '\n\n'
                    '学生操作：\n'
                    '1. 打开浏览器（Edge / Chrome 均可）；\n'
                    '2. 地址栏输入上面的 http:// 地址，回车；\n'
                    '3. 用自己的账号登录，没有账号找老师注册。\n\n'
                    '连不上时依次检查：\n'
                    '  1) 学生电脑能不能 ping 通这个 IP；\n'
                    '  2) 老师电脑的防火墙是否放行了 %d 端口；\n'
                    '  3) 网络位置是不是「公用网络」；\n'
                    '  4) 两边是不是在同一个网段（前三位相同）。\n' % port)
        print('\n已写入：%s' % path)

    if args.open and usable:
        webbrowser.open('http://%s:%d' % (best or usable[0][1], port))

    if not usable:
        return 2
    if busy and not alive:
        return 3          # 端口被别的程序占了，bat 会提示换端口
    return 0


if __name__ == '__main__':
    sys.exit(main())
