# -*- coding: utf-8 -*-
"""登录保护命令行工具 —— 账号被锁、又进不去后台时的救命绳。

用法（在项目根目录执行，服务开着也能用）：

    python tools\\login_guard.py                 # 看最近 24 小时谁在猜密码
    python tools\\login_guard.py --unlock admin  # 解锁某个账号
    python tools\\login_guard.py --unlock-ip 192.168.1.23
    python tools\\login_guard.py --clear         # 清空所有失败记录（慎用）
    python tools\\login_guard.py --off           # 临时关掉登录保护
    python tools\\login_guard.py --on            # 重新开启

只读写 data/oj.db，不依赖 HTTP 服务，所以后台进不去的时候正好用它。
"""
import argparse
import os
import sys
import time

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE not in sys.path:
    sys.path.insert(0, BASE)
from oj import db  # noqa: E402


def show(conn):
    rules = {
        '开关': '开' if (db.get_setting(conn, 'login_guard', '1') or '1') == '1' else '关',
        '同一 IP 失败上限': db.get_setting(conn, 'login_ip_limit', '10'),
        '同一账号失败上限': db.get_setting(conn, 'login_user_limit', '5'),
        '锁定时长(秒)': db.get_setting(conn, 'login_lock_seconds', '600'),
    }
    print('当前策略：' + '，'.join('%s %s' % kv for kv in rules.items()))
    since = time.time() - 86400
    rows = conn.execute(
        'SELECT username, ip, COUNT(*) fails, MAX(created_at) last FROM login_attempts '
        'WHERE success=0 AND created_at>=? GROUP BY username, ip '
        'ORDER BY fails DESC LIMIT 20', (since,)).fetchall()
    if not rows:
        print('\n最近 24 小时没有失败的登录尝试。')
        return
    print('\n最近 24 小时失败次数（账号 + IP）：')
    print('  %-18s %-16s %6s  %s' % ('账号', 'IP', '次数', '最后一次'))
    for r in rows:
        print('  %-18s %-16s %6d  %s'
              % (r['username'] or '-', r['ip'] or '-', r['fails'],
                 time.strftime('%m-%d %H:%M:%S', time.localtime(r['last']))))
    print('\n解锁：--unlock 账号  或  --unlock-ip IP')


def main():
    ap = argparse.ArgumentParser(description='星火 OJ 登录保护工具')
    ap.add_argument('--list', action='store_true', help='查看最近的失败记录（默认动作）')
    ap.add_argument('--unlock', metavar='用户名', help='清掉该账号的失败记录')
    ap.add_argument('--unlock-ip', metavar='IP', help='清掉该 IP 的失败记录')
    ap.add_argument('--clear', action='store_true', help='清空所有失败记录')
    ap.add_argument('--off', action='store_true', help='关闭登录保护')
    ap.add_argument('--on', action='store_true', help='开启登录保护')
    args = ap.parse_args()

    if not os.path.isfile(db.DB_PATH):
        print('找不到数据库：%s' % db.DB_PATH)
        return 1
    conn = db.connect()
    try:
        if args.unlock:
            n = conn.execute('DELETE FROM login_attempts WHERE username=? AND success=0',
                             (args.unlock,)).rowcount
            conn.commit()
            print('已解除账号「%s」的锁定，清掉 %d 条失败记录。' % (args.unlock, n))
        elif args.unlock_ip:
            n = conn.execute('DELETE FROM login_attempts WHERE ip=? AND success=0',
                             (args.unlock_ip,)).rowcount
            conn.commit()
            print('已解除 IP「%s」的锁定，清掉 %d 条失败记录。' % (args.unlock_ip, n))
        elif args.clear:
            n = conn.execute('DELETE FROM login_attempts').rowcount
            conn.commit()
            print('已清空登录流水，共 %d 条。' % n)
        elif args.off or args.on:
            db.set_setting(conn, 'login_guard', '1' if args.on else '0')
            conn.commit()
            print('登录保护已%s。' % ('开启' if args.on else '关闭'))
        else:
            show(conn)
    finally:
        conn.close()
    return 0


if __name__ == '__main__':
    sys.exit(main())
