# -*- coding: utf-8 -*-
"""星火 OJ — 纯标准库 HTTP 服务

启动：python app.py [端口]
默认监听 0.0.0.0:8000，局域网内其他机器用 http://本机IP:8000 访问。
"""
import os
import sys
import json
import time
import socket
import threading
import traceback
import urllib.parse
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

import db
import api

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, 'static')
MIME = {
    '.html': 'text/html; charset=utf-8',
    '.css': 'text/css; charset=utf-8',
    '.js': 'application/javascript; charset=utf-8',
    '.json': 'application/json; charset=utf-8',
    '.svg': 'image/svg+xml',
    '.png': 'image/png',
    '.jpg': 'image/jpeg',
    '.jpeg': 'image/jpeg',
    '.gif': 'image/gif',
    '.ico': 'image/x-icon',
    '.woff2': 'font/woff2',
    '.txt': 'text/plain; charset=utf-8',
    '.md': 'text/plain; charset=utf-8',
}


class Req:
    def __init__(self):
        self.method = ''
        self.path = ''
        self.params = ()
        self.query = {}
        self.headers = {}
        self.body = {}
        self.files = {}
        self.user = None
        self.token = None
        self.set_cookie = None
        self.clear_cookie = False


def parse_cookies(header):
    out = {}
    if not header:
        return out
    for part in header.split(';'):
        if '=' in part:
            k, v = part.split('=', 1)
            out[k.strip()] = v.strip()
    return out


def parse_multipart(body, content_type):
    """返回 (fields, files)"""
    fields, files = {}, {}
    try:
        boundary = content_type.split('boundary=', 1)[1].strip().strip('"')
    except IndexError:
        return fields, files
    delim = b'--' + boundary.encode('utf-8', 'replace')
    segments = body.split(delim)
    for seg in segments:
        if not seg or seg in (b'--', b'--\r\n', b'\r\n'):
            continue
        seg = seg.lstrip(b'\r\n')
        if seg.startswith(b'--'):
            continue
        if b'\r\n\r\n' not in seg:
            continue
        head, content = seg.split(b'\r\n\r\n', 1)
        if content.endswith(b'\r\n'):
            content = content[:-2]
        headers = {}
        for line in head.decode('utf-8', 'replace').split('\r\n'):
            if ':' in line:
                k, v = line.split(':', 1)
                headers[k.strip().lower()] = v.strip()
        disp = headers.get('content-disposition', '')
        name = ''
        filename = ''
        for piece in disp.split(';'):
            piece = piece.strip()
            if piece.startswith('name='):
                name = piece[5:].strip('"')
            elif piece.startswith('filename='):
                filename = piece[9:].strip('"')
        if not name:
            continue
        if filename:
            files[name] = {'filename': filename, 'content': content,
                           'content_type': headers.get('content-type', '')}
        else:
            fields[name] = content.decode('utf-8', 'replace')
    return fields, files


class Handler(BaseHTTPRequestHandler):
    server_version = 'SparkOJ/1.0'
    protocol_version = 'HTTP/1.1'

    def log_message(self, fmt, *args):
        # 只记录 API 错误，避免刷屏
        pass

    # ------------------------------------------------------------ 基础
    def _send(self, status, body, content_type='application/json; charset=utf-8', headers=None):
        if isinstance(body, str):
            body = body.encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        try:
            if self.command != 'HEAD':
                self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def _json(self, status, payload, extra_headers=None):
        self._send(status, json.dumps(payload, ensure_ascii=False, default=str),
                   'application/json; charset=utf-8', extra_headers)

    def _error(self, status, message):
        self._json(status, {'ok': False, 'error': message})

    # ------------------------------------------------------------ 请求解析
    def _read_body(self):
        length = int(self.headers.get('Content-Length') or 0)
        if length <= 0:
            return b''
        chunks = []
        remaining = length
        while remaining > 0:
            chunk = self.rfile.read(min(remaining, 1 << 20))
            if not chunk:
                break
            chunks.append(chunk)
            remaining -= len(chunk)
        return b''.join(chunks)

    def _handle(self, method):
        parsed = urllib.parse.urlsplit(self.path)
        path = urllib.parse.unquote(parsed.path)
        query = {}
        for k, v in urllib.parse.parse_qsl(parsed.query, keep_blank_values=True):
            query.setdefault(k, v)

        if not path.startswith('/api/'):
            return self._serve_static(path)

        req = Req()
        req.method = method
        req.path = path
        req.query = query
        req.headers = dict(self.headers)

        # 鉴权
        cookies = parse_cookies(self.headers.get('Cookie'))
        token = cookies.get('oj_session')
        req.token = token
        if token:
            try:
                with db.get_conn() as conn:
                    row = db.one(conn.execute(
                        'SELECT u.*, s.expires_at FROM sessions s JOIN users u ON u.id=s.user_id '
                        'WHERE s.token=?', (token,)))
                    if row and row['expires_at'] > time.time() and row['status'] == 'active':
                        row.pop('expires_at', None)
                        req.user = row
            except Exception:
                traceback.print_exc()

        route_fn, auth, match = None, 'guest', None
        for m, pattern, fn, need_auth in api.ROUTES:
            mt = pattern.match(path)
            if mt and m == method:
                route_fn, auth, match = fn, need_auth, mt
                break
        if route_fn is None:
            # 同一路径其他方法
            for m, pattern, fn, need_auth in api.ROUTES:
                if pattern.match(path):
                    return self._error(405, '请求方法不被支持')
            return self._error(404, '接口不存在')

        try:
            body = self._read_body()
            ctype = (self.headers.get('Content-Type') or '').lower()
            if body and 'multipart/form-data' in ctype:
                fields, files = parse_multipart(body, self.headers.get('Content-Type'))
                req.body = fields
                req.files = files
            elif body:
                try:
                    req.body = json.loads(body.decode('utf-8'))
                except Exception:
                    req.body = {}
            if not isinstance(req.body, dict):
                req.body = {}

            if auth == 'user' and not req.user:
                return self._error(401, '请先登录')
            if auth == 'admin':
                if not req.user:
                    return self._error(401, '请先登录')
                if req.user['role'] != 'admin':
                    return self._error(403, '需要管理员权限')

            req.params = match.groups()
            result = route_fn(req)

            extra = {}
            if req.set_cookie:
                extra['Set-Cookie'] = ('oj_session=%s; Path=/; HttpOnly; SameSite=Lax; Max-Age=%d'
                                       % (req.set_cookie, 86400 * 30))
            if req.clear_cookie:
                extra['Set-Cookie'] = 'oj_session=; Path=/; HttpOnly; Max-Age=0'

            if isinstance(result, api.RawResponse):
                headers = dict(result.headers)
                headers.update(extra)
                return self._send(result.status, result.body, result.content_type, headers)
            self._json(200, {'ok': True, 'data': result}, extra)
        except api.ApiError as e:
            self._error(e.code, e.message)
        except Exception:
            traceback.print_exc()
            self._error(500, '服务器内部错误')

    def do_GET(self):
        self._handle('GET')

    def do_HEAD(self):
        self._handle('GET')

    def do_POST(self):
        self._handle('POST')

    def do_PUT(self):
        self._handle('PUT')

    def do_DELETE(self):
        self._handle('DELETE')

    # ------------------------------------------------------------ 静态文件
    def _serve_static(self, path):
        if path in ('/', '/index.html'):
            file_path = os.path.join(STATIC_DIR, 'index.html')
        else:
            rel = path.lstrip('/')
            file_path = os.path.join(STATIC_DIR, rel)
            if not os.path.abspath(file_path).startswith(os.path.abspath(STATIC_DIR)):
                return self._error(403, '禁止访问')
            if not os.path.isfile(file_path):
                # SPA 回退
                file_path = os.path.join(STATIC_DIR, 'index.html')
        if not os.path.isfile(file_path):
            return self._error(404, '页面不存在')
        ext = os.path.splitext(file_path)[1].lower()
        ctype = MIME.get(ext, 'application/octet-stream')
        with open(file_path, 'rb') as f:
            data = f.read()
        cache = 'no-cache'
        self._send(200, data, ctype, {'Cache-Control': cache})


def lan_ips():
    ips = []
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(('8.8.8.8', 80))
        ips.append(s.getsockname()[0])
        s.close()
    except Exception:
        pass
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ip = info[4][0]
            if ip not in ips and not ip.startswith('127.'):
                ips.append(ip)
    except Exception:
        pass
    return ips


def main():
    port = 8000
    if len(sys.argv) > 1:
        try:
            port = int(sys.argv[1])
        except ValueError:
            pass

    db.init_db()
    workers = 2
    try:
        with db.get_conn() as conn:
            workers = int(db.get_setting(conn, 'judge_workers', '2') or 2)
    except Exception:
        pass
    api.start_workers(workers)
    recovered = api.recover_pending()

    server = ThreadingHTTPServer(('0.0.0.0', port), Handler)
    bar = '=' * 58
    print(bar, flush=True)
    print('  星火 OJ 已启动', flush=True)
    print(bar, flush=True)
    print('  本机访问 : http://127.0.0.1:%d' % port, flush=True)
    for ip in lan_ips():
        print('  局域网   : http://%s:%d' % (ip, port), flush=True)
    print('  管理员   : admin / admin123  （请尽快在个人中心修改密码）', flush=True)
    print('  评测进程 : %d 个，解释器 %s' % (workers, sys.executable), flush=True)
    if recovered:
        print('  已恢复 %d 条未完成的评测' % recovered, flush=True)
    print(bar, flush=True)
    print('  按 Ctrl+C 停止服务', flush=True)
    if '--open' in sys.argv:
        def _open_browser():
            try:
                import webbrowser
                webbrowser.open('http://127.0.0.1:%d' % port)
            except Exception:
                pass
        threading.Timer(1.4, _open_browser).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print('\n正在停止服务…')
    finally:
        server.shutdown()


if __name__ == '__main__':
    main()
