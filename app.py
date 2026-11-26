# -*- coding: utf-8 -*-
"""星火 OJ — HTTP 服务

优先用 Flask 承载（环境里装了 Flask 就走它），没有 Flask 时自动回退到
标准库 http.server，保证在任何一台只装了 Python 的电脑上都能双击启动。

启动：
    python app.py [端口] [--open] [--no-flask]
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
        self.ip = ''
        self.set_cookie = None
        self.clear_cookie = False


class Resp:
    """与具体 HTTP 实现无关的响应对象。"""

    __slots__ = ('status', 'body', 'content_type', 'headers')

    def __init__(self, status, body, content_type='application/json; charset=utf-8', headers=None):
        if isinstance(body, str):
            body = body.encode('utf-8')
        self.status = status
        self.body = body
        self.content_type = content_type
        self.headers = dict(headers or {})

    @classmethod
    def json(cls, status, payload, headers=None):
        return cls(status, json.dumps(payload, ensure_ascii=False, default=str),
                   'application/json; charset=utf-8', headers)

    @classmethod
    def error(cls, status, message):
        return cls.json(status, {'ok': False, 'error': message})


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


# ---------------------------------------------------------------- 核心分发
def dispatch(method, target, headers, raw_body, client_ip=''):
    """处理一个请求，返回 Resp。

    method  —— 'GET' / 'POST' / ...
    target  —— 请求目标，含查询串，如 '/api/problems?page=1'
    headers —— 键名全小写的字典
    raw_body—— 原始请求体（bytes），未解析
    """
    parsed = urllib.parse.urlsplit(target)
    path = parsed.path
    if '%' in path:  # 某些实现已经解码过一次，避免二次解码出错
        try:
            path = urllib.parse.unquote(path)
        except Exception:
            pass
    query = {}
    for k, v in urllib.parse.parse_qsl(parsed.query, keep_blank_values=True):
        query.setdefault(k, v)

    if not path.startswith('/api/'):
        return serve_static(path)

    req = Req()
    req.ip = client_ip or ''
    req.method = method
    req.path = path
    req.query = query
    req.headers = dict(headers)

    # 鉴权
    token = parse_cookies(headers.get('cookie')).get('oj_session')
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
        for m, pattern, fn, need_auth in api.ROUTES:
            if pattern.match(path):
                return Resp.error(405, '请求方法不被支持')
        return Resp.error(404, '接口不存在')

    try:
        ctype = (headers.get('content-type') or '').lower()
        if raw_body and 'multipart/form-data' in ctype:
            fields, files = parse_multipart(raw_body, headers.get('content-type', ''))
            req.body = fields
            req.files = files
        elif raw_body:
            try:
                req.body = json.loads(raw_body.decode('utf-8'))
            except Exception:
                req.body = {}
        if not isinstance(req.body, dict):
            req.body = {}

        if auth == 'user' and not req.user:
            return Resp.error(401, '请先登录')
        if auth == 'admin':
            if not req.user:
                return Resp.error(401, '请先登录')
            if req.user['role'] != 'admin':
                return Resp.error(403, '需要管理员权限')

        req.params = match.groups()
        result = route_fn(req)

        extra = {}
        if req.set_cookie:
            extra['Set-Cookie'] = ('oj_session=%s; Path=/; HttpOnly; SameSite=Lax; Max-Age=%d'
                                   % (req.set_cookie, 86400 * 30))
        if req.clear_cookie:
            extra['Set-Cookie'] = 'oj_session=; Path=/; HttpOnly; Max-Age=0'

        if isinstance(result, api.RawResponse):
            hdrs = dict(result.headers)
            hdrs.update(extra)
            return Resp(result.status, result.body, result.content_type, hdrs)
        return Resp.json(200, {'ok': True, 'data': result}, extra)
    except api.ApiError as e:
        return Resp.error(e.code, e.message)
    except Exception:
        traceback.print_exc()
        return Resp.error(500, '服务器内部错误')


def serve_static(path):
    if path in ('/', '/index.html'):
        file_path = os.path.join(STATIC_DIR, 'index.html')
    else:
        rel = path.lstrip('/')
        file_path = os.path.join(STATIC_DIR, rel)
        if not os.path.abspath(file_path).startswith(os.path.abspath(STATIC_DIR)):
            return Resp.error(403, '禁止访问')
        if not os.path.isfile(file_path):
            file_path = os.path.join(STATIC_DIR, 'index.html')  # SPA 回退
    if not os.path.isfile(file_path):
        return Resp.error(404, '页面不存在')
    ctype = MIME.get(os.path.splitext(file_path)[1].lower(), 'application/octet-stream')
    with open(file_path, 'rb') as f:
        data = f.read()
    return Resp(200, data, ctype, {'Cache-Control': 'no-cache'})


# ---------------------------------------------------------------- 标准库后端
class Handler(BaseHTTPRequestHandler):
    server_version = 'SparkOJ/1.1'
    protocol_version = 'HTTP/1.1'

    def log_message(self, fmt, *args):
        pass

    def _read_body(self):
        length = int(self.headers.get('Content-Length') or 0)
        if length <= 0:
            return b''
        chunks, remaining = [], length
        while remaining > 0:
            chunk = self.rfile.read(min(remaining, 1 << 20))
            if not chunk:
                break
            chunks.append(chunk)
            remaining -= len(chunk)
        return b''.join(chunks)

    def _write(self, resp):
        body = resp.body if self.command != 'HEAD' else b''
        self.send_response(resp.status)
        self.send_header('Content-Type', resp.content_type)
        self.send_header('Content-Length', str(len(resp.body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        for k, v in resp.headers.items():
            self.send_header(k, v)
        self.end_headers()
        try:
            if body:
                self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def _handle(self, method):
        try:
            headers = {k.lower(): v for k, v in self.headers.items()}
            body = self._read_body()
            self._write(dispatch(method, self.path, headers, body,
                                self.client_address[0] if self.client_address else ''))
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception:
            traceback.print_exc()
            try:
                self._write(Resp.error(500, '服务器内部错误'))
            except Exception:
                pass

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


def serve_stdlib(port):
    server = ThreadingHTTPServer(('0.0.0.0', port), Handler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print('\n正在停止服务…', flush=True)
    finally:
        server.shutdown()


# ---------------------------------------------------------------- Flask 后端
def flask_available():
    if os.environ.get('OJ_SERVER', '').lower() == 'stdlib' or '--no-flask' in sys.argv:
        return False
    try:
        import flask  # noqa: F401
        return True
    except Exception:
        return False


def build_flask_app():
    from flask import Flask, request, Response

    app = Flask(__name__, static_folder=None)
    app.config['MAX_CONTENT_LENGTH'] = 512 * 1024 * 1024
    app.config['JSON_AS_ASCII'] = False

    methods = ['GET', 'POST', 'PUT', 'DELETE', 'PATCH', 'OPTIONS', 'HEAD']

    @app.route('/', defaults={'sub': ''}, methods=methods)
    @app.route('/<path:sub>', methods=methods)
    def catch_all(sub):
        headers = {k.lower(): v for k, v in request.headers.items()}
        body = request.get_data(cache=False)
        method = 'GET' if request.method == 'HEAD' else request.method
        resp = dispatch(method, request.full_path, headers, body,
                        request.remote_addr or '')
        r = Response(resp.body, status=resp.status, content_type=resp.content_type)
        r.headers['Cache-Control'] = 'no-store'
        r.headers['X-Content-Type-Options'] = 'nosniff'
        for k, v in resp.headers.items():
            r.headers[k] = v
        return r

    @app.errorhandler(413)
    def too_large(e):
        return Response(json.dumps({'ok': False, 'error': '上传内容超过 512MB 上限'},
                                   ensure_ascii=False).encode('utf-8'),
                        status=413, content_type='application/json; charset=utf-8')

    @app.errorhandler(404)
    def not_found(e):
        return Response(json.dumps({'ok': False, 'error': '资源不存在'},
                                   ensure_ascii=False).encode('utf-8'),
                        status=404, content_type='application/json; charset=utf-8')

    return app


def serve_flask(port):
    import logging
    logging.getLogger('werkzeug').setLevel(logging.ERROR)  # 关掉每请求日志
    from werkzeug.serving import run_simple
    app = build_flask_app()
    run_simple('0.0.0.0', port, app, threaded=True, use_reloader=False, use_debugger=False)


# ---------------------------------------------------------------- 启动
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


def admin_is_default():
    """管理员密码是否仍为初始的 admin123 —— 决定控制台要不要提示默认口令。"""
    try:
        with db.get_conn() as conn:
            row = db.one(conn.execute("SELECT password FROM users WHERE username='admin'"))
        return bool(row) and db.verify_password('admin123', row['password'])
    except Exception:
        return False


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

    use_flask = flask_available()

    bar = '=' * 58
    print(bar, flush=True)
    print('  星火 OJ 已启动', flush=True)
    print(bar, flush=True)
    print('  本机访问 : http://127.0.0.1:%d' % port, flush=True)
    for ip in lan_ips():
        print('  局域网   : http://%s:%d' % (ip, port), flush=True)
    print('  管理员   : admin / admin123  （请尽快在个人中心修改密码）'
          if admin_is_default() else '  管理员   : admin（密码已自定义）', flush=True)
    if use_flask:
        try:
            from importlib.metadata import version
            fver = ' ' + version('flask')
        except Exception:
            fver = ''
        print('  Web 框架 : Flask%s（多线程）' % fver, flush=True)
    else:
        print('  Web 框架 : 标准库 http.server（未检测到 Flask，自动回退）', flush=True)
    print('  服务解释器: %s' % sys.executable, flush=True)
    print('  评测进程 : %d 个，解释器 %s' % (workers, api.judge_interpreter()), flush=True)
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

    if use_flask:
        serve_flask(port)
    else:
        serve_stdlib(port)


if __name__ == '__main__':
    main()
