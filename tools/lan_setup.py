# -*- coding: utf-8 -*-
"""局域网一键配置 —— 到机房插上网线后跑一遍，确认学生能不能连上。

它做四件事：
  1. 列出本机所有 IPv4 地址，标出哪一个是「学生该用的」，并过滤掉虚拟网卡；
  2. 检查 8000 端口有没有被别的程序占用、OJ 是否已经在跑；
  3. 检查 Windows 防火墙有没有放行这个端口，`--apply` 时自动加一条入站规则；
  4. 检查当前网络是「公用」还是「专用」，并显示适用的防火墙规则。

用法（在项目根目录）：

    python tools\\lan_setup.py                  # 只体检，不改系统
    python tools\\lan_setup.py --apply          # 加防火墙规则（需要管理员）
    python tools\\lan_setup.py --port 8080 --apply
    python tools\\lan_setup.py --fix-network    # 把「公用网络」改成「专用」
    python tools\\lan_setup.py --save           # 写入 data/lan-access.txt

双击「setup-lan.bat」可以配置防火墙、保存地址，再选择是否启动 OJ。
"""
import argparse
import ctypes
import json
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
    """执行命令并返回 (返回码, 输出)，兼容 UTF-8 和 Windows 本机编码。"""
    try:
        p = subprocess.run(cmd, capture_output=True, timeout=timeout,
                           creationflags=NO_WINDOW)
        raw = (p.stdout or b'') + (p.stderr or b'')
        for enc in ('utf-8-sig', 'mbcs', 'gbk'):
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
    with socket.socket() as probe:
        try:
            if os.name == 'nt':
                probe.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            probe.bind(('0.0.0.0', port))
        except OSError:
            return True
        return False


def http_alive(ip, port):
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open('http://%s:%d/api/meta' % (ip, port), timeout=2) as r:
            meta = json.loads(r.read(65536))
        settings = meta['data']['settings']
        return meta['ok'] is True and 'site_name' in settings and 'registration_open' in settings
    except (OSError, ValueError, TypeError, KeyError):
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
        heading = re.search(r'(?:适配器|\badapter)\s+(.+):$', s, re.I)
        if heading:
            current = heading[1].strip()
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
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(('8.8.8.8', 80))
            ip = s.getsockname()[0]
        if ip and not ip.startswith('127.'):
            return ip
    except Exception:
        pass
    return ''


def physical_adapters():
    command = 'Get-NetAdapter -Physical | Select-Object -ExpandProperty Name'
    code, out = run(['powershell', '-NoProfile', '-NonInteractive', '-Command', command], timeout=10)
    return {line.strip().casefold() for line in out.splitlines()} if code == 0 else set()


# ------------------------------------------------------------------ 防火墙 / 网络位置
def firewall_rule(name):
    code, out = run(['netsh', 'advfirewall', 'firewall', 'show', 'rule', 'name=' + name])
    if code != 0:
        return False, out.strip()[:200]
    return (name in out), out.strip()[:200]


def firewall_add(name, port):
    target = ['rule', 'name=' + name]
    operation = ['set', *target, 'new'] if firewall_rule(name)[0] else ['add', *target, 'dir=in']
    code, out = run(['netsh', 'advfirewall', 'firewall', *operation,
                     'action=allow', 'enable=yes', 'protocol=TCP',
                     'localport=%d' % port, 'remoteip=LocalSubnet', 'profile=any',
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
    ps = ("Set-NetConnectionProfile -Name '%s' -NetworkCategory Private -ErrorAction Stop" % name.replace("'", "''"))
    code, out = run(['powershell', '-NoProfile', '-NonInteractive', '-Command', ps], timeout=25)
    return code == 0, out.strip()[:300]


def configure_network(args, rule, say):
    ok = True
    if args.remove_rule:
        ok, detail = firewall_delete(rule)
        say('删除防火墙规则「%s」：%s' % (rule, '成功' if ok else detail))
    elif args.apply:
        ok, detail = firewall_add(rule, args.port)
        say('防火墙规则「%s」：%s' % (rule, '已放行本地子网的 TCP 入站访问' if ok else detail))
    if args.fix_network:
        for name, category in network_profiles():
            if category == 'Public' and not is_virtual(name):
                changed, detail = set_private(name)
                ok = changed and ok
                say('网络「%s」：%s' % (name, '已改为专用' if changed else detail))
    return ok


def elevate_config(args):
    params = [os.path.abspath(__file__), '--configure-only', '--port', str(args.port)]
    for enabled, flag in ((args.apply, '--apply'), (args.fix_network, '--fix-network'),
                          (args.remove_rule, '--remove-rule')):
        if enabled:
            params.append(flag)
    env = dict(os.environ, SPARK_OJ_SETUP_PYTHON=sys.executable,
               SPARK_OJ_SETUP_ARGS=subprocess.list2cmdline(params))
    command = ('try { $p = Start-Process -FilePath $env:SPARK_OJ_SETUP_PYTHON '
               '-ArgumentList $env:SPARK_OJ_SETUP_ARGS -Verb RunAs -WindowStyle Hidden '
               '-Wait -PassThru -ErrorAction Stop; exit $p.ExitCode } '
               'catch { Write-Error $_.Exception.Message; exit 1 }')
    try:
        return subprocess.call(['powershell', '-NoProfile', '-NonInteractive', '-Command', command], env=env) == 0
    except OSError:
        return False


def main():
    ap = argparse.ArgumentParser(description='星火 OJ 局域网配置')
    ap.add_argument('--port', type=int, default=8000)
    ap.add_argument('--apply', action='store_true', help='添加防火墙入站规则（需要管理员）')
    ap.add_argument('--fix-network', action='store_true', help='把「公用网络」改成「专用」')
    ap.add_argument('--save', action='store_true', help='写入 data/lan-access.txt')
    ap.add_argument('--open', action='store_true', help='用浏览器打开访问地址')
    ap.add_argument('--remove-rule', action='store_true', help='删掉本脚本添加的防火墙规则')
    ap.add_argument('--lan', action='store_true', help=argparse.SUPPRESS)
    ap.add_argument('--configure-only', action='store_true', help=argparse.SUPPRESS)
    args = ap.parse_args()

    port = args.port
    if not 1 <= port <= 65535:
        ap.error('端口须为 1–65535 的整数')
    rule = 'SparkOJ-%d' % port
    admin = is_admin()
    if args.configure_only:
        return 0 if admin and configure_network(args, rule, print) else 1

    launch = args.lan and not args.remove_rule
    args.apply = args.apply or launch
    args.save = args.save or launch
    adapters = list_adapters()
    best = primary_ip()
    physical = physical_adapters()
    usable = [(name, ip) for name, ip in adapters
              if not is_virtual(name) and not ip.startswith(('127.', '169.254.', '0.'))]
    preferred = sorted(usable, key=lambda item: (item[0].casefold() not in physical, item[1] != best))
    recommended = preferred[0][1] if preferred else ''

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
    if not adapters:
        say('  （没有读到网卡信息，请确认已插网线 / 连上 Wi-Fi）')
    for name, ip in adapters:
        virtual = is_virtual(name) or ip.startswith('127.')
        tag = ''
        if ip == recommended:
            tag = '  ← 推荐给学生用'
        elif virtual:
            tag = '  （虚拟网卡，学生通常连不上）'
        elif ip.startswith('169.254.'):
            tag = '  （169.254 开头 = 没拿到 DHCP 地址，检查网线）'
        say('  %-16s %-28s%s' % (ip, name[:26], tag))
    say('')

    if not usable:
        say('  [!] 没有找到可用的局域网地址：学生现在连不上。')
        say('      请检查：网线是否插好 / 是否连上了机房的 Wi-Fi / 是否拿到了 192.168 或 10 开头的地址。')
        say('')

    # ---- 端口与服务
    busy = port_busy(port)
    reachable = recommended and busy and http_alive(recommended, port)
    alive = reachable or (busy and http_alive('127.0.0.1', port))
    say('端口 %d：%s' % (port, '已被占用' if busy else '空闲'))
    if busy:
        if reachable:
            say('  OJ 已在推荐的局域网地址响应，无需重复启动。')
        elif alive:
            say('  OJ 已在本机运行。学生需要访问时，请先停止现有服务，再用局域网方式启动。')
        else:
            say('  此端口未检测到 OJ。请选择其他端口，或检查当前占用此端口的程序。')
    elif usable:
        say('  OJ 还没启动：在项目目录执行 python app.py %d --open' % port)
    say('')

    # ---- 防火墙
    if launch and not usable:
        return 2
    if launch and busy and not alive:
        return 3
    configured = True
    if args.apply or args.fix_network or args.remove_rule:
        if admin:
            configured = configure_network(args, rule, say)
        elif args.lan and os.name == 'nt' and os.environ.get('OJ_NO_ELEVATE') != '1':
            say('正在申请管理员权限，用于配置防火墙或网络位置。')
            configured = elevate_config(args)
            say('系统配置已完成。' if configured else '系统配置未完成，请检查权限或防火墙提示。')
        else:
            say('修改防火墙或网络位置需要管理员权限。')
            configured = False
    exists, _ = firewall_rule(rule)
    say('防火墙规则「%s」：%s' % (rule, '已存在' if exists else '不存在'))
    say('')

    # ---- 网络位置
    profiles = network_profiles()
    if profiles:
        say('网络位置：')
        for name, cat in profiles:
            label = {'Public': '公用', 'Private': '专用',
                     'DomainAuthenticated': '域网络'}.get(cat, cat)
            say('  %-28s %s' % (name[:26], label))
        say('')

    # ---- 结论
    say('=' * 60)
    if usable:
        say('  服务启动后学生访问： http://%s:%d' % (recommended, port))
        for _, alt in preferred[1:]:
            say('  备用地址：           http://%s:%d' % (alt, port))
        say('  （学生电脑与服务端需要位于可以互通的局域网）')
    else:
        say('  暂时没有可用地址，先解决网络连接。')
    say('=' * 60)

    if args.save:
        output_dir = os.path.join(BASE, 'data')
        os.makedirs(output_dir, exist_ok=True)
        path = os.path.join(output_dir, 'lan-access.txt')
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
                    '  4) 两台电脑所在的网络是否互通。\n' % port)
        print('\n已写入：%s' % path)

    if not configured:
        return 1
    if args.remove_rule:
        return 0
    if args.open and usable:
        webbrowser.open('http://%s:%d' % (recommended, port))

    if not usable:
        return 2
    if busy and not alive:
        return 3          # 端口被别的程序占了，bat 会提示换端口
    if launch and not busy:
        try:
            answer = input('\n现在启动 OJ 服务吗？[y/N] ').strip().casefold()
        except (EOFError, KeyboardInterrupt):
            return 0
        if answer in ('y', 'yes'):
            return subprocess.call([sys.executable, os.path.join(BASE, 'app.py'), str(port), '--open'], cwd=BASE)
    return 0


if __name__ == '__main__':
    sys.exit(main())
