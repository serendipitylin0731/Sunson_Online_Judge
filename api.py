# -*- coding: utf-8 -*-
"""星火 OJ — 全部 HTTP API

约定：处理函数返回的数据会被包成 {"ok": true, "data": ...}；
抛 ApiError 则返回 {"ok": false, "error": "..."}。
"""
import os
import re
import sys
import json
import time
import uuid
import queue
import shutil
import sqlite3
import datetime
import threading
import traceback

import db
import judge
import xlsx

ROUTES = []


def route(method, pattern, auth='guest'):
    def deco(fn):
        ROUTES.append((method.upper(), re.compile('^' + pattern + '$'), fn, auth))
        return fn
    return deco


class ApiError(Exception):
    def __init__(self, message, code=400):
        super().__init__(message)
        self.message = message
        self.code = code


class RawResponse:
    """用于文件下载等非 JSON 响应。"""

    def __init__(self, body, content_type='application/octet-stream', headers=None, status=200):
        self.body = body
        self.content_type = content_type
        self.headers = headers or {}
        self.status = status


def need(cond, msg, code=400):
    if not cond:
        raise ApiError(msg, code)


def jl(text, default):
    try:
        v = json.loads(text) if text else default
        return v if v is not None else default
    except Exception:
        return default


def public_user(u):
    if not u:
        return None
    u = dict(u)
    return {
        'id': u['id'], 'username': u['username'], 'display_name': u['display_name'],
        'email': u.get('email', ''), 'role': u['role'], 'status': u['status'],
        'points': u['points'], 'bio': u.get('bio', ''),
        'created_at': u['created_at'], 'last_login': u.get('last_login'),
        'level': db.level_of(u['points']),
    }


def load_user(req):
    if not req.user:
        return None
    return req.user


def check_problem_access(conn, p, user):
    if user and user['role'] == 'admin':
        return
    if not p['visible']:
        raise ApiError('题目未公开', 403)
    if p['contest_only']:
        r = db.one(conn.execute(
            'SELECT c.id FROM contest_problems cp JOIN contests c ON c.id=cp.contest_id '
            'WHERE cp.problem_id=? AND c.start_at <= ? LIMIT 1', (p['id'], db.now_str())))
        if not r:
            raise ApiError('该题目仅在比赛中可见', 403)


def problem_card(p, status_map=None):
    tags = jl(p.get('tags'), [])
    return {
        'id': p['id'], 'title': p['title'], 'difficulty': p['difficulty'], 'tags': tags,
        'submit_count': p.get('submit_count', 0), 'ac_count': p.get('ac_count', 0),
        'visible': p['visible'], 'contest_only': p['contest_only'],
        'my_status': (status_map or {}).get(p['id'], ''),
    }


# =====================================================================
# 评测队列
# =====================================================================
JUDGE_QUEUE = queue.Queue()
WORKERS = []
_worker_lock = threading.Lock()


def judge_interpreter():
    """当前生效的评测解释器。

    后台「站点设置」里的 judge_python 优先；留空或路径失效时回退到
    运行服务的这个解释器（环境变量 OJ_JUDGE_PYTHON 也能覆盖）。
    """
    try:
        with db.get_conn() as conn:
            p = (db.get_setting(conn, 'judge_python', '') or '').strip()
    except Exception:
        p = ''
    if p and os.path.isfile(p):
        judge.set_interpreter(p)
        return p
    judge.set_interpreter('')
    return judge.interpreter()


def enqueue(sid):
    JUDGE_QUEUE.put(sid)


def judge_one(sid):
    with db.get_conn() as conn:
        s = db.one(conn.execute('SELECT * FROM submissions WHERE id=?', (sid,)))
        if not s:
            return
        conn.execute("UPDATE submissions SET status='JD' WHERE id=?", (sid,))
        p = db.one(conn.execute('SELECT * FROM problems WHERE id=?', (s['problem_id'],)))
        tcs = db.rows(conn.execute(
            'SELECT input, output FROM testcases WHERE problem_id=? ORDER BY ordinal, id',
            (s['problem_id'],)))

    if not p:
        with db.get_conn() as conn:
            conn.execute("UPDATE submissions SET status='SE', message=? WHERE id=?", ('题目已被删除', sid))
        return
    if not tcs:
        with db.get_conn() as conn:
            conn.execute("UPDATE submissions SET status='SE', message=? WHERE id=?",
                         ('该题目还没有测试数据，请联系管理员', sid))
        return

    status, score, tused, detail, msg = judge.judge(
        s['code'], tcs, p['time_limit'], p['memory_limit'], python=judge_interpreter())

    with db.get_conn() as conn:
        conn.execute(
            "UPDATE submissions SET status=?, score=?, time_used=?, detail=?, message=?, judged_at=? WHERE id=?",
            (status, score, tused, json.dumps(detail, ensure_ascii=False), msg, db.now_str(), sid))
        if status == 'AC':
            award_for_submission(conn, s)


def award_for_submission(conn, s):
    uid, pid = s['user_id'], s['problem_id']
    if not s.get('contest_id'):
        # 首次通过某题 → 难度积分
        prior = db.one(conn.execute(
            "SELECT id FROM submissions WHERE user_id=? AND problem_id=? AND status='AC' AND id<? LIMIT 1",
            (uid, pid, s['id'])))
        if not prior:
            p = db.one(conn.execute('SELECT difficulty, title FROM problems WHERE id=?', (pid,)))
            gain = jl(db.get_setting(conn, 'difficulty_points', '{}'), {}).get(p['difficulty'], 5) \
                if p else 5
            db.award_points_once(conn, uid, 'problem', pid, int(gain),
                                 '首次通过：%s' % (p['title'] if p else pid))
    else:
        db.award_points_once(conn, uid, 'contest', s['contest_id'], 5,
                             '参加竞赛获得积分')

    aid = s.get('assignment_id')
    if aid and not s.get('contest_id'):
        check_assignment_reward(conn, uid, aid)


def check_assignment_reward(conn, uid, aid):
    a = db.one(conn.execute('SELECT * FROM assignments WHERE id=?', (aid,)))
    if not a:
        return
    if db.now_str() > a['end_at']:
        return  # 逾期不再发放完成奖励
    pids = [r['problem_id'] for r in conn.execute(
        'SELECT problem_id FROM assignment_problems WHERE assignment_id=?', (aid,))]
    if not pids:
        return
    solved = {r['problem_id'] for r in conn.execute(
        "SELECT DISTINCT problem_id FROM submissions WHERE user_id=? AND assignment_id=? AND status='AC'",
        (uid, aid))}
    for pid in pids:
        if pid not in solved:
            # 也接受在题库里做过的（比赛/普通提交）成绩
            r = db.one(conn.execute(
                "SELECT id FROM submissions WHERE user_id=? AND problem_id=? AND status='AC' LIMIT 1",
                (uid, pid)))
            if not r:
                return
    db.award_points_once(conn, uid, 'assignment', aid, int(a['reward']),
                         '完成作业：%s' % a['title'])


def worker_loop():
    while True:
        sid = JUDGE_QUEUE.get()
        try:
            judge_one(sid)
        except Exception:
            traceback.print_exc()
            try:
                with db.get_conn() as conn:
                    conn.execute("UPDATE submissions SET status='SE', message=? WHERE id=?",
                                 ('评测系统异常', sid))
            except Exception:
                pass
        finally:
            JUDGE_QUEUE.task_done()


def start_workers(count=2):
    with _worker_lock:
        while len(WORKERS) < count:
            t = threading.Thread(target=worker_loop, daemon=True, name='judge-%d' % len(WORKERS))
            t.start()
            WORKERS.append(t)


def recover_pending():
    with db.get_conn() as conn:
        ids = [r['id'] for r in conn.execute(
            "SELECT id FROM submissions WHERE status IN ('PD','JD') ORDER BY id")]
        conn.execute("UPDATE submissions SET status='PD' WHERE status='JD'")
    for sid in ids:
        enqueue(sid)
    return len(ids)


# =====================================================================
# 元信息 / 统计
# =====================================================================
def site_meta(conn):
    st = db.all_settings(conn)
    stats = {
        'problems': db.one(conn.execute('SELECT COUNT(*) c FROM problems WHERE visible=1 AND contest_only=0'))['c'],
        'users': db.one(conn.execute("SELECT COUNT(*) c FROM users WHERE status='active'"))['c'],
        'submissions': db.one(conn.execute('SELECT COUNT(*) c FROM submissions'))['c'],
        'accepted': db.one(conn.execute("SELECT COUNT(*) c FROM submissions WHERE status='AC'"))['c'],
    }
    anns = db.rows(conn.execute(
        'SELECT id,title,content,pinned,created_at FROM announcements ORDER BY pinned DESC, id DESC LIMIT 6'))
    return {
        'settings': {
            'site_name': st.get('site_name', '星火 OJ'),
            'site_subtitle': st.get('site_subtitle', ''),
            'registration_open': st.get('registration_open', '1') == '1',
            'auto_approve': st.get('auto_approve', '0') == '1',
            'footer_text': st.get('footer_text', ''),
            'difficulty_points': jl(st.get('difficulty_points'), db.DIFF_POINTS),
        },
        'difficulties': db.DIFFICULTIES,
        'tags': db.ALL_TAGS,
        'stats': stats,
        'announcements': anns,
        'levels': [{'threshold': t, 'name': n} for t, n in db.LEVELS],
    }


@route('GET', r'/api/meta')
def api_meta(req):
    with db.get_conn() as conn:
        return site_meta(conn)


# =====================================================================
# 认证
# =====================================================================
USERNAME_RE = re.compile(r'^[A-Za-z0-9_]{3,20}$')


@route('POST', r'/api/auth/register')
def api_register(req):
    b = req.body
    username = (b.get('username') or '').strip()
    password = b.get('password') or ''
    display = (b.get('display_name') or '').strip() or username
    email = (b.get('email') or '').strip()
    need(USERNAME_RE.match(username), '用户名需为 3-20 位字母、数字或下划线')
    need(len(password) >= 6, '密码至少 6 位')
    need(len(display) <= 20, '昵称最多 20 个字符')
    with db.get_conn() as conn:
        need(db.get_setting(conn, 'registration_open', '1') == '1', '当前未开放注册，请联系管理员', 403)
        exist = db.one(conn.execute('SELECT id FROM users WHERE username=?', (username,)))
        need(not exist, '该用户名已被占用')
        auto = db.get_setting(conn, 'auto_approve', '0') == '1'
        status = 'active' if auto else 'pending'
        conn.execute(
            'INSERT INTO users(username,password,display_name,email,role,status,points,created_at) '
            'VALUES(?,?,?,?,?,?,0,?)',
            (username, db.hash_password(password), display, email, 'user', status, db.now_str()))
        return {'status': status,
                'message': '注册成功，可以直接登录' if auto else '注册申请已提交，请等待管理员审核'}


@route('POST', r'/api/auth/login')
def api_login(req):
    username = (req.body.get('username') or '').strip()
    password = req.body.get('password') or ''
    with db.get_conn() as conn:
        u = db.one(conn.execute('SELECT * FROM users WHERE username=?', (username,)))
        need(u and db.verify_password(password, u['password']), '用户名或密码错误', 401)
        need(u['status'] != 'banned', '该账号已被封禁，请联系管理员', 403)
        need(u['status'] != 'pending', '账号正在等待管理员审核，请稍后再试', 403)
        token = uuid.uuid4().hex + uuid.uuid4().hex[:8]
        conn.execute('INSERT INTO sessions(token,user_id,created_at,expires_at) VALUES(?,?,?,?)',
                     (token, u['id'], db.now_str(), time.time() + 86400 * 30))
        conn.execute('UPDATE users SET last_login=? WHERE id=?', (db.now_str(), u['id']))
        conn.execute('DELETE FROM sessions WHERE expires_at < ?', (time.time(),))
        req.set_cookie = token
        u['last_login'] = db.now_str()
        return {'user': public_user(u), 'token': token}


@route('POST', r'/api/auth/logout', auth='user')
def api_logout(req):
    with db.get_conn() as conn:
        conn.execute('DELETE FROM sessions WHERE token=?', (req.token,))
    req.clear_cookie = True
    return {'ok': True}


@route('GET', r'/api/auth/me', auth='user')
def api_me(req):
    with db.get_conn() as conn:
        u = req.user
        st = {
            'solved': db.one(conn.execute(
                "SELECT COUNT(DISTINCT problem_id) c FROM submissions WHERE user_id=? AND status='AC'",
                (u['id'],)))['c'],
            'submissions': db.one(conn.execute(
                'SELECT COUNT(*) c FROM submissions WHERE user_id=?', (u['id'],)))['c'],
            'rank': db.one(conn.execute(
                'SELECT COUNT(*)+1 c FROM users WHERE points > ? AND status="active"', (u['points'],)))['c'],
            'redemptions': db.one(conn.execute(
                'SELECT COUNT(*) c FROM redemptions WHERE user_id=?', (u['id'],)))['c'],
        }
        return {'user': public_user(u), 'stats': st}


@route('POST', r'/api/auth/profile', auth='user')
def api_update_profile(req):
    b = req.body
    display = (b.get('display_name') or '').strip()
    bio = (b.get('bio') or '').strip()[:200]
    email = (b.get('email') or '').strip()[:80]
    need(1 <= len(display) <= 20, '昵称长度需为 1-20')
    with db.get_conn() as conn:
        conn.execute('UPDATE users SET display_name=?, bio=?, email=? WHERE id=?',
                     (display, bio, email, req.user['id']))
        u = db.one(conn.execute('SELECT * FROM users WHERE id=?', (req.user['id'],)))
        return {'user': public_user(u)}


@route('POST', r'/api/auth/password', auth='user')
def api_change_password(req):
    old = req.body.get('old_password') or ''
    new = req.body.get('new_password') or ''
    need(len(new) >= 6, '新密码至少 6 位')
    with db.get_conn() as conn:
        u = db.one(conn.execute('SELECT * FROM users WHERE id=?', (req.user['id'],)))
        need(db.verify_password(old, u['password']), '原密码不正确')
        conn.execute('UPDATE users SET password=? WHERE id=?', (db.hash_password(new), u['id']))
        return {'ok': True}


# =====================================================================
# 题库
# =====================================================================
@route('GET', r'/api/problems')
def api_problems(req):
    q = req.query
    page = max(1, int(q.get('page') or 1))
    size = min(100, max(1, int(q.get('page_size') or 20)))
    where, params = [], []
    if not (req.user and req.user['role'] == 'admin'):
        where.append('p.visible=1 AND p.contest_only=0')
    kw = (q.get('keyword') or '').strip()
    if kw:
        where.append('(p.title LIKE ? OR p.id = ?)')
        params += ['%' + kw + '%', int(kw) if kw.isdigit() else -1]
    if q.get('difficulty'):
        where.append('p.difficulty = ?')
        params.append(q['difficulty'])
    if q.get('tag'):
        where.append('p.tags LIKE ?')
        params.append('%' + q['tag'] + '%')
    sql_where = ('WHERE ' + ' AND '.join(where)) if where else ''
    with db.get_conn() as conn:
        total = db.one(conn.execute('SELECT COUNT(*) c FROM problems p ' + sql_where, params))['c']
        items = db.rows(conn.execute(
            'SELECT p.*, '
            '(SELECT COUNT(*) FROM submissions s WHERE s.problem_id=p.id) submit_count, '
            "(SELECT COUNT(DISTINCT s.user_id) FROM submissions s WHERE s.problem_id=p.id AND s.status='AC') ac_count "
            'FROM problems p ' + sql_where + ' ORDER BY p.id ASC LIMIT ? OFFSET ?',
            params + [size, (page - 1) * size]))
        status_map = {}
        if req.user:
            for r in conn.execute('SELECT problem_id,status FROM submissions WHERE user_id=? ORDER BY id',
                                  (req.user['id'],)):
                if r['status'] == 'AC':
                    status_map[r['problem_id']] = 'AC'
                elif status_map.get(r['problem_id']) != 'AC':
                    status_map[r['problem_id']] = r['status']
        return {'total': total, 'page': page, 'page_size': size,
                'items': [problem_card(p, status_map) for p in items]}


@route('GET', r'/api/problems/(\d+)')
def api_problem_detail(req):
    pid = int(req.params[0])
    with db.get_conn() as conn:
        p = db.one(conn.execute('SELECT * FROM problems WHERE id=?', (pid,)))
        need(p, '题目不存在', 404)
        check_problem_access(conn, p, req.user)
        submit_count = db.one(conn.execute('SELECT COUNT(*) c FROM submissions WHERE problem_id=?', (pid,)))['c']
        ac_users = db.one(conn.execute(
            "SELECT COUNT(DISTINCT user_id) c FROM submissions WHERE problem_id=? AND status='AC'", (pid,)))['c']
        tc_count = db.one(conn.execute('SELECT COUNT(*) c FROM testcases WHERE problem_id=?', (pid,)))['c']
        data = {
            'id': p['id'], 'title': p['title'], 'difficulty': p['difficulty'],
            'tags': jl(p['tags'], []), 'description': p['description'],
            'input_desc': p['input_desc'], 'output_desc': p['output_desc'],
            'samples': jl(p['samples'], []), 'hint': p['hint'], 'source': p['source'],
            'time_limit': p['time_limit'], 'memory_limit': p['memory_limit'],
            'submit_count': submit_count, 'ac_count': ac_users, 'testcase_count': tc_count,
            'contest_only': p['contest_only'], 'visible': p['visible'],
            'my_best': None,
        }
        if req.user:
            r = db.one(conn.execute(
                "SELECT status,score,time_used,id FROM submissions WHERE user_id=? AND problem_id=? "
                "ORDER BY (status='AC') DESC, score DESC, id ASC LIMIT 1",
                (req.user['id'], pid)))
            data['my_best'] = r
            data['my_attempts'] = db.one(conn.execute(
                'SELECT COUNT(*) c FROM submissions WHERE user_id=? AND problem_id=?',
                (req.user['id'], pid)))['c']
        return data


# =====================================================================
# 提交 & 评测记录
# =====================================================================
@route('POST', r'/api/submissions', auth='user')
def api_submit(req):
    b = req.body
    pid = int(b.get('problem_id') or 0)
    code = b.get('code') or ''
    need(pid, '缺少题目 ID')
    need(code.strip(), '代码不能为空')
    need(len(code) <= 256 * 1024, '代码过长（上限 256KB）')
    cid = int(b['contest_id']) if b.get('contest_id') else None
    aid = int(b['assignment_id']) if b.get('assignment_id') else None
    with db.get_conn() as conn:
        p = db.one(conn.execute('SELECT * FROM problems WHERE id=?', (pid,)))
        need(p, '题目不存在', 404)
        check_problem_access(conn, p, req.user)
        if cid:
            c = db.one(conn.execute('SELECT * FROM contests WHERE id=?', (cid,)))
            need(c, '竞赛不存在', 404)
            now = db.now_str()
            need(c['start_at'] <= now <= c['end_at'], '当前不在比赛时间内')
            need(db.one(conn.execute(
                'SELECT id FROM contest_problems WHERE contest_id=? AND problem_id=?', (cid, pid))),
                '该题目不属于这场比赛')
        if aid:
            a = db.one(conn.execute('SELECT * FROM assignments WHERE id=?', (aid,)))
            need(a, '作业不存在', 404)
        cur = conn.execute(
            'INSERT INTO submissions(user_id,problem_id,contest_id,assignment_id,lang,code,status,created_at) '
            "VALUES(?,?,?,?,?,?,'PD',?)",
            (req.user['id'], pid, cid, aid, 'python3', code, db.now_str()))
        sid = cur.lastrowid
    enqueue(sid)
    return {'id': sid}


@route('GET', r'/api/submissions')
def api_submissions(req):
    q = req.query
    page = max(1, int(q.get('page') or 1))
    size = min(100, max(1, int(q.get('page_size') or 20)))
    where, params = [], []
    if q.get('mine') == '1':
        need(req.user, '请先登录', 401)
        where.append('s.user_id=?')
        params.append(req.user['id'])
    if q.get('user_id'):
        where.append('s.user_id=?')
        params.append(int(q['user_id']))
    if q.get('problem_id'):
        where.append('s.problem_id=?')
        params.append(int(q['problem_id']))
    if q.get('contest_id'):
        where.append('s.contest_id=?')
        params.append(int(q['contest_id']))
    if q.get('assignment_id'):
        where.append('s.assignment_id=?')
        params.append(int(q['assignment_id']))
    if q.get('status'):
        where.append('s.status=?')
        params.append(q['status'])
    if q.get('keyword'):
        where.append('(u.display_name LIKE ? OR u.username LIKE ?)')
        params += ['%' + q['keyword'] + '%'] * 2
    sql_where = ('WHERE ' + ' AND '.join(where)) if where else ''
    with db.get_conn() as conn:
        total = db.one(conn.execute(
            'SELECT COUNT(*) c FROM submissions s JOIN users u ON u.id=s.user_id ' + sql_where, params))['c']
        items = db.rows(conn.execute(
            'SELECT s.id,s.user_id,s.problem_id,s.contest_id,s.assignment_id,s.status,s.score,'
            's.time_used,s.created_at, u.display_name, u.username, p.title AS problem_title, '
            'p.difficulty, c.title AS contest_title '
            'FROM submissions s JOIN users u ON u.id=s.user_id '
            'JOIN problems p ON p.id=s.problem_id LEFT JOIN contests c ON c.id=s.contest_id '
            + sql_where + ' ORDER BY s.id DESC LIMIT ? OFFSET ?', params + [size, (page - 1) * size]))
        return {'total': total, 'page': page, 'page_size': size, 'items': items}


@route('GET', r'/api/submissions/(\d+)')
def api_submission_detail(req):
    sid = int(req.params[0])
    with db.get_conn() as conn:
        s = db.one(conn.execute(
            'SELECT s.*, u.display_name, u.username, p.title AS problem_title, p.difficulty, '
            'c.title AS contest_title FROM submissions s '
            'JOIN users u ON u.id=s.user_id JOIN problems p ON p.id=s.problem_id '
            'LEFT JOIN contests c ON c.id=s.contest_id WHERE s.id=?', (sid,)))
        need(s, '记录不存在', 404)
        is_owner = req.user and req.user['id'] == s['user_id']
        is_admin = req.user and req.user['role'] == 'admin'
        detail = jl(s['detail'], [])
        data = {
            'id': s['id'], 'status': s['status'], 'score': s['score'],
            'time_used': s['time_used'], 'created_at': s['created_at'],
            'judged_at': s['judged_at'], 'message': s['message'],
            'problem_id': s['problem_id'], 'problem_title': s['problem_title'],
            'difficulty': s['difficulty'], 'contest_id': s['contest_id'],
            'contest_title': s['contest_title'], 'assignment_id': s['assignment_id'],
            'user': {'id': s['user_id'], 'display_name': s['display_name'], 'username': s['username']},
            'detail': detail,
            'detail_count': len(detail),
        }
        if is_owner or is_admin:
            data['code'] = s['code']
        else:
            # 比赛结束前，别人的代码不可见
            if s['contest_id']:
                c = db.one(conn.execute('SELECT end_at FROM contests WHERE id=?', (s['contest_id'],)))
                if c and db.now_str() < c['end_at']:
                    data['code'] = None
                    data['code_hidden'] = '比赛结束前不能查看他人代码'
                else:
                    data['code'] = s['code']
            else:
                data['code'] = s['code']
        return data


@route('POST', r'/api/submissions/(\d+)/rejudge', auth='admin')
def api_rejudge(req):
    sid = int(req.params[0])
    with db.get_conn() as conn:
        need(db.one(conn.execute('SELECT id FROM submissions WHERE id=?', (sid,))), '记录不存在', 404)
        conn.execute("UPDATE submissions SET status='PD', score=0, detail='[]', message='' WHERE id=?", (sid,))
    enqueue(sid)
    return {'ok': True}


# =====================================================================
# 竞赛
# =====================================================================
def contest_status(c):
    now = db.now_str()
    if now < c['start_at']:
        return 'upcoming'
    if now <= c['end_at']:
        return 'running'
    return 'ended'


def contest_brief(conn, c, user):
    st = contest_status(c)
    pc = db.one(conn.execute('SELECT COUNT(*) c FROM contest_problems WHERE contest_id=?', (c['id'],)))['c']
    participants = db.one(conn.execute(
        'SELECT COUNT(DISTINCT user_id) c FROM contest_users WHERE contest_id=?', (c['id'],)))['c']
    joined = 0
    if user:
        joined = 1 if db.one(conn.execute(
            'SELECT id FROM contest_users WHERE contest_id=? AND user_id=?', (c['id'], user['id']))) else 0
    d = {'id': c['id'], 'title': c['title'], 'description': c['description'],
         'start_at': c['start_at'], 'end_at': c['end_at'], 'kind': c['kind'],
         'status': st, 'problem_count': pc, 'participants': participants,
         'joined': joined, 'need_password': bool(c['password']), 'visible': c['visible']}
    return d


@route('GET', r'/api/contests')
def api_contests(req):
    with db.get_conn() as conn:
        cs = db.rows(conn.execute('SELECT * FROM contests ORDER BY start_at DESC'))
        if not (req.user and req.user['role'] == 'admin'):
            cs = [c for c in cs if c['visible']]
        return [contest_brief(conn, c, req.user) for c in cs]


@route('GET', r'/api/contests/(\d+)')
def api_contest_detail(req):
    cid = int(req.params[0])
    with db.get_conn() as conn:
        c = db.one(conn.execute('SELECT * FROM contests WHERE id=?', (cid,)))
        need(c, '竞赛不存在', 404)
        data = contest_brief(conn, c, req.user)
        is_admin = req.user and req.user['role'] == 'admin'
        started = c['start_at'] <= db.now_str()
        probs = db.rows(conn.execute(
                'SELECT cp.alias, cp.problem_id, p.title, p.difficulty '
                'FROM contest_problems cp JOIN problems p ON p.id=cp.problem_id '
                'WHERE cp.contest_id=? ORDER BY cp.id', (cid,)))
        my_map = {}
        if req.user:
            for r in conn.execute(
                    'SELECT problem_id,status,score FROM submissions WHERE user_id=? AND contest_id=?',
                    (req.user['id'], cid)):
                cur = my_map.get(r['problem_id'])
                if cur is None or (cur['status'] != 'AC' and r['status'] == 'AC'):
                    my_map[r['problem_id']] = {'status': r['status'], 'score': r['score']}
        plist = []
        for p in probs:
            item = {'alias': p['alias'], 'problem_id': p['problem_id'],
                    'difficulty': p['difficulty'],
                    'title': p['title'] if (started or is_admin) else '？？？',
                    'my': my_map.get(p['problem_id'])}
            plist.append(item)
        data['problems'] = plist
        data['started'] = started
        data['standings'] = compute_standings(conn, c) if started else []
        return data


def compute_standings(conn, c):
    cps = db.rows(conn.execute(
        'SELECT alias, problem_id FROM contest_problems WHERE contest_id=? ORDER BY id', (c['id'],)))
    if not cps:
        return []
    alias_of = {p['problem_id']: p['alias'] for p in cps}
    subs = db.rows(conn.execute(
        'SELECT s.*, u.display_name, u.username FROM submissions s JOIN users u ON u.id=s.user_id '
        "WHERE s.contest_id=? AND s.status NOT IN ('PD','JD') ORDER BY s.id", (c['id'],)))
    start_ts = _ts(c['start_at'])
    board = {}
    first_blood = {}
    for s in subs:
        uid = s['user_id']
        b = board.setdefault(uid, {'user': {'id': uid, 'display_name': s['display_name'],
                                            'username': s['username']},
                                   'solved': 0, 'penalty': 0, 'score': 0,
                                   'attempts': {}, 'ac': set(), 'best': {}})
        pid = s['problem_id']
        if c['kind'] == 'acm':
            if pid in b['ac']:
                continue
            if s['status'] == 'AC':
                b['ac'].add(pid)
                b['solved'] += 1
                mins = max(0, int((_ts(s['created_at']) - start_ts) / 60))
                b['penalty'] += mins + 20 * b['attempts'].get(pid, 0)
                first_blood.setdefault(pid, s['display_name'])
            else:
                b['attempts'][pid] = b['attempts'].get(pid, 0) + 1
        else:
            if s['status'] == 'AC':
                b['best'][pid] = 100
            else:
                b['best'][pid] = max(b['best'].get(pid, 0), s['score'])
    out = []
    for uid, b in board.items():
        if c['kind'] == 'acm':
            b['score'] = b['solved']
        else:
            b['score'] = sum(b['best'].values())
            b['solved'] = sum(1 for v in b['best'].values() if v == 100)
        b['problems'] = {alias_of.get(pid, '?'): {
            'status': ('AC' if pid in b['ac'] else ('WA' if b['attempts'].get(pid) else ''))
            if c['kind'] == 'acm' else b['best'].get(pid, 0),
        } for pid in alias_of}
        del b['attempts'], b['ac'], b['best']
        out.append(b)
    if c['kind'] == 'acm':
        out.sort(key=lambda x: (-x['solved'], x['penalty'], x['user']['id']))
    else:
        out.sort(key=lambda x: (-x['score'], x['user']['id']))
    for i, b in enumerate(out):
        b['rank'] = i + 1
    return out


def _ts(s):
    try:
        return datetime.datetime.strptime(s, '%Y-%m-%d %H:%M:%S').timestamp()
    except Exception:
        return time.time()


@route('POST', r'/api/contests/(\d+)/register', auth='user')
def api_contest_register(req):
    cid = int(req.params[0])
    with db.get_conn() as conn:
        c = db.one(conn.execute('SELECT * FROM contests WHERE id=?', (cid,)))
        need(c, '竞赛不存在', 404)
        need(c['visible'] or req.user['role'] == 'admin', '竞赛不存在', 404)
        if c['password']:
            need((req.body.get('password') or '') == c['password'], '比赛密码不正确')
        conn.execute('INSERT OR IGNORE INTO contest_users(contest_id,user_id,created_at) VALUES(?,?,?)',
                     (cid, req.user['id'], db.now_str()))
        return {'ok': True}


# =====================================================================
# 作业
# =====================================================================
def assignment_brief(conn, a, user):
    pids = [r['problem_id'] for r in conn.execute(
        'SELECT problem_id FROM assignment_problems WHERE assignment_id=?', (a['id'],))]
    now = db.now_str()
    st = 'upcoming' if now < a['start_at'] else ('running' if now <= a['end_at'] else 'ended')
    solved = 0
    if user:
        solved = db.one(conn.execute(
            "SELECT COUNT(DISTINCT problem_id) c FROM submissions WHERE user_id=? AND status='AC' "
            'AND problem_id IN (%s)' % (','.join('?' * len(pids)) or '0'),
            [user['id']] + pids))['c']
    return {'id': a['id'], 'title': a['title'], 'description': a['description'],
            'start_at': a['start_at'], 'end_at': a['end_at'], 'reward': a['reward'],
            'status': st, 'problem_count': len(pids), 'solved': solved,
            'visible': a['visible'], 'done': bool(pids) and solved >= len(pids)}


@route('GET', r'/api/assignments')
def api_assignments(req):
    with db.get_conn() as conn:
        items = db.rows(conn.execute('SELECT * FROM assignments ORDER BY end_at DESC'))
        if not (req.user and req.user['role'] == 'admin'):
            items = [a for a in items if a['visible']]
        return [assignment_brief(conn, a, req.user) for a in items]


@route('GET', r'/api/assignments/(\d+)')
def api_assignment_detail(req):
    aid = int(req.params[0])
    with db.get_conn() as conn:
        a = db.one(conn.execute('SELECT * FROM assignments WHERE id=?', (aid,)))
        need(a, '作业不存在', 404)
        is_admin = req.user and req.user['role'] == 'admin'
        need(a['visible'] or is_admin, '作业不存在', 404)
        data = assignment_brief(conn, a, req.user)
        probs = db.rows(conn.execute(
            'SELECT ap.problem_id, ap.score, p.title, p.difficulty FROM assignment_problems ap '
            'JOIN problems p ON p.id=ap.problem_id WHERE ap.assignment_id=? ORDER BY ap.id', (aid,)))
        mine = {}
        if req.user:
            for r in conn.execute(
                    'SELECT problem_id,status,score FROM submissions WHERE user_id=? AND assignment_id=?',
                    (req.user['id'], aid)):
                cur = mine.get(r['problem_id'])
                if cur is None or (cur['status'] != 'AC' and r['status'] == 'AC'):
                    mine[r['problem_id']] = {'status': r['status'], 'score': r['score']}
        data['problems'] = [dict(p, my=mine.get(p['problem_id'])) for p in probs]
        if is_admin:
            users = db.rows(conn.execute("SELECT id,display_name,username,points FROM users WHERE status='active' ORDER BY id"))
            pids = [p['problem_id'] for p in probs]
            prog = []
            for u in users:
                row = {'user': u, 'solved': 0, 'total': len(pids), 'cells': {}}
                if pids:
                    for r in conn.execute(
                        "SELECT problem_id, status FROM submissions WHERE user_id=? AND status='AC' "
                        'AND problem_id IN (%s) GROUP BY problem_id' % ','.join('?' * len(pids)),
                            [u['id']] + pids):
                        row['cells'][r['problem_id']] = 'AC'
                row['solved'] = len(row['cells'])
                prog.append(row)
            data['progress'] = prog
        return data


# =====================================================================
# 资料
# =====================================================================
@route('GET', r'/api/resources')
def api_resources(req):
    kw = (req.query.get('keyword') or '').strip()
    cat = req.query.get('category') or ''
    where, params = [], []
    if kw:
        where.append('(title LIKE ? OR description LIKE ?)')
        params += ['%' + kw + '%'] * 2
    if cat:
        where.append('category=?')
        params.append(cat)
    sql_where = ('WHERE ' + ' AND '.join(where)) if where else ''
    with db.get_conn() as conn:
        items = db.rows(conn.execute(
            'SELECT r.*, u.display_name AS uploader FROM resources r LEFT JOIN users u ON u.id=r.uploader_id '
            + sql_where + ' ORDER BY r.id DESC', params))
        cats = [r['category'] for r in conn.execute('SELECT DISTINCT category FROM resources ORDER BY category')]
        return {'items': items, 'categories': cats}


@route('GET', r'/api/resources/(\d+)/download')
def api_resource_download(req):
    rid = int(req.params[0])
    with db.get_conn() as conn:
        r = db.one(conn.execute('SELECT * FROM resources WHERE id=?', (rid,)))
        need(r, '资料不存在', 404)
        if r['kind'] == 'link':
            return RawResponse(b'', 'text/plain', {'Location': r['url']}, 302)
        conn.execute('UPDATE resources SET downloads = downloads + 1 WHERE id=?', (rid,))
    path = os.path.join(db.UPLOAD_DIR, r['filename'])
    need(os.path.isfile(path), '文件已丢失，请联系管理员', 404)
    with open(path, 'rb') as f:
        data = f.read()
    import urllib.parse as up
    disp = "attachment; filename*=UTF-8''%s" % up.quote(r['orig_name'] or r['filename'])
    return RawResponse(data, 'application/octet-stream',
                       {'Content-Disposition': disp})


# =====================================================================
# 积分
# =====================================================================
@route('GET', r'/api/points/log')
def api_points_log(req):
    q = req.query
    page = max(1, int(q.get('page') or 1))
    size = min(100, max(1, int(q.get('page_size') or 20)))
    uid = int(q['user_id']) if q.get('user_id') else (req.user['id'] if req.user else 0)
    need(uid, '请先登录', 401)
    with db.get_conn() as conn:
        total = db.one(conn.execute('SELECT COUNT(*) c FROM points_log WHERE user_id=?', (uid,)))['c']
        items = db.rows(conn.execute(
            'SELECT * FROM points_log WHERE user_id=? ORDER BY id DESC LIMIT ? OFFSET ?',
            (uid, size, (page - 1) * size)))
        earned = db.one(conn.execute(
            'SELECT COALESCE(SUM(delta),0) s FROM points_log WHERE user_id=? AND delta>0', (uid,)))['s']
        spent = db.one(conn.execute(
            'SELECT COALESCE(SUM(delta),0) s FROM points_log WHERE user_id=? AND delta<0', (uid,)))['s']
        return {'total': total, 'page': page, 'page_size': size, 'items': items,
                'earned': earned, 'spent': spent}


@route('GET', r'/api/points/rank')
def api_points_rank(req):
    with db.get_conn() as conn:
        items = db.rows(conn.execute(
            "SELECT u.id,u.display_name,u.username,u.points, "
            "(SELECT COUNT(DISTINCT problem_id) FROM submissions s WHERE s.user_id=u.id AND s.status='AC') solved "
            'FROM users u WHERE u.status=\'active\' ORDER BY u.points DESC, u.id ASC LIMIT 50'))
        for i, it in enumerate(items):
            it['rank'] = i + 1
            it['level'] = db.level_of(it['points'])
        return items


# =====================================================================
# 积分商城
# =====================================================================
@route('GET', r'/api/mall')
def api_mall(req):
    with db.get_conn() as conn:
        items = db.rows(conn.execute(
            'SELECT * FROM mall_items ' + ('' if (req.user and req.user['role'] == 'admin') else 'WHERE visible=1')
            + ' ORDER BY sort ASC, id ASC'))
        return items


@route('POST', r'/api/mall/(\d+)/redeem', auth='user')
def api_mall_redeem(req):
    iid = int(req.params[0])
    count = max(1, int(req.body.get('count') or 1))
    note = (req.body.get('note') or '').strip()[:200]
    with db.get_conn() as conn:
        it = db.one(conn.execute('SELECT * FROM mall_items WHERE id=?', (iid,)))
        need(it and it['visible'], '商品不存在', 404)
        need(it['stock'] != 0, '该商品已兑完')
        need(it['stock'] < 0 or it['stock'] >= count, '库存不足')
        cost = it['cost'] * count
        u = db.one(conn.execute('SELECT * FROM users WHERE id=?', (req.user['id'],)))
        need(u['points'] >= cost, '积分不足，还需要 %d 积分' % (cost - u['points']))
        conn.execute('UPDATE users SET points = points - ? WHERE id=?', (cost, u['id']))
        bal = db.one(conn.execute('SELECT points FROM users WHERE id=?', (u['id'],)))['points']
        conn.execute('INSERT INTO points_log(user_id,delta,balance,reason,ref_type,ref_id,created_at) '
                     "VALUES(?,?,?,?,'mall',?,?)",
                     (u['id'], -cost, bal, '兑换商品：%s ×%d' % (it['name'], count), iid, db.now_str()))
        if it['stock'] > 0:
            conn.execute('UPDATE mall_items SET stock = stock - ? WHERE id=?', (count, iid))
        conn.execute('INSERT INTO redemptions(user_id,item_id,item_name,cost,count,note,status,created_at) '
                     "VALUES(?,?,?,?,?,?,'pending',?)",
                     (u['id'], iid, it['name'], cost, count, note, db.now_str()))
        return {'points': bal, 'message': '兑换申请已提交，请找管理员领取实物'}


@route('GET', r'/api/redemptions')
def api_redemptions(req):
    with db.get_conn() as conn:
        if req.user and req.user['role'] == 'admin' and req.query.get('all') == '1':
            items = db.rows(conn.execute(
                'SELECT r.*, u.display_name, u.username FROM redemptions r JOIN users u ON u.id=r.user_id '
                'ORDER BY (r.status=\'pending\') DESC, r.id DESC LIMIT 300'))
        else:
            need(req.user, '请先登录', 401)
            items = db.rows(conn.execute(
                'SELECT r.*, u.display_name, u.username FROM redemptions r JOIN users u ON u.id=r.user_id '
                'WHERE r.user_id=? ORDER BY r.id DESC', (req.user['id'],)))
        return items


@route('POST', r'/api/redemptions/(\d+)/handle', auth='admin')
def api_redeem_handle(req):
    rid = int(req.params[0])
    action = req.body.get('action') or ''
    note = (req.body.get('note') or '').strip()[:200]
    need(action in ('approved', 'rejected', 'delivered'), '无效的操作')
    with db.get_conn() as conn:
        r = db.one(conn.execute('SELECT * FROM redemptions WHERE id=?', (rid,)))
        need(r, '记录不存在', 404)
        if action == 'rejected' and r['status'] != 'rejected':
            db.award_points(conn, r['user_id'], r['cost'], '兑换被驳回，退回积分：%s' % r['item_name'],
                            'refund', rid)
            it = db.one(conn.execute('SELECT stock FROM mall_items WHERE id=?', (r['item_id'],)))
            if it and it['stock'] >= 0:
                conn.execute('UPDATE mall_items SET stock = stock + ? WHERE id=?', (r['count'], r['item_id']))
        conn.execute('UPDATE redemptions SET status=?, admin_note=?, handled_at=? WHERE id=?',
                     (action, note, db.now_str(), rid))
        return {'ok': True}


# =====================================================================
# 管理端
# =====================================================================
@route('GET', r'/api/admin/overview', auth='admin')
def api_admin_overview(req):
    with db.get_conn() as conn:
        s = {
            'users': db.one(conn.execute('SELECT COUNT(*) c FROM users'))['c'],
            'pending_users': db.one(conn.execute("SELECT COUNT(*) c FROM users WHERE status='pending'"))['c'],
            'problems': db.one(conn.execute('SELECT COUNT(*) c FROM problems'))['c'],
            'submissions': db.one(conn.execute('SELECT COUNT(*) c FROM submissions'))['c'],
            'today_submissions': db.one(conn.execute(
                "SELECT COUNT(*) c FROM submissions WHERE created_at >= ?",
                (db.now_str(time.time() - 86400),)))['c'],
            'contests': db.one(conn.execute('SELECT COUNT(*) c FROM contests'))['c'],
            'assignments': db.one(conn.execute('SELECT COUNT(*) c FROM assignments'))['c'],
            'pending_redemptions': db.one(conn.execute(
                "SELECT COUNT(*) c FROM redemptions WHERE status='pending'"))['c'],
        }
        recent = db.rows(conn.execute(
            'SELECT s.id,s.status,s.score,s.created_at,u.display_name,p.title AS problem_title '
            'FROM submissions s JOIN users u ON u.id=s.user_id JOIN problems p ON p.id=s.problem_id '
            'ORDER BY s.id DESC LIMIT 12'))
        by_status = db.rows(conn.execute(
            'SELECT status, COUNT(*) c FROM submissions GROUP BY status ORDER BY c DESC'))
        return {'stats': s, 'recent': recent, 'by_status': by_status}


# ---------- 题目
@route('GET', r'/api/admin/problems/(\d+)', auth='admin')
def api_admin_problem_get(req):
    pid = int(req.params[0])
    with db.get_conn() as conn:
        p = db.one(conn.execute('SELECT * FROM problems WHERE id=?', (pid,)))
        need(p, '题目不存在', 404)
        p['tags'] = jl(p['tags'], [])
        p['samples'] = jl(p['samples'], [])
        p['testcases'] = db.rows(conn.execute(
            'SELECT id,input,output FROM testcases WHERE problem_id=? ORDER BY ordinal,id', (pid,)))
        return p


def _problem_payload(b):
    title = (b.get('title') or '').strip()
    need(1 <= len(title) <= 80, '标题长度需为 1-80 字')
    diff = b.get('difficulty') or '入门'
    need(diff in db.DIFFICULTIES, '难度值不合法')
    tags = [t for t in (b.get('tags') or []) if isinstance(t, str)][:8]
    samples = []
    for s in (b.get('samples') or [])[:10]:
        samples.append({'input': str(s.get('input', '')), 'output': str(s.get('output', ''))})
    tcs = []
    for t in (b.get('testcases') or [])[:60]:
        tcs.append({'input': str(t.get('input', '')), 'output': str(t.get('output', ''))})
    return {
        'title': title, 'difficulty': diff, 'tags': json.dumps(tags, ensure_ascii=False),
        'description': b.get('description') or '', 'input_desc': b.get('input_desc') or '',
        'output_desc': b.get('output_desc') or '', 'samples': json.dumps(samples, ensure_ascii=False),
        'hint': b.get('hint') or '', 'source': (b.get('source') or '')[:40],
        'time_limit': max(100, min(20000, int(b.get('time_limit') or 1000))),
        'memory_limit': max(16, min(1024, int(b.get('memory_limit') or 256))),
        'visible': 1 if b.get('visible', True) else 0,
        'contest_only': 1 if b.get('contest_only') else 0,
    }, tcs


@route('POST', r'/api/admin/problems', auth='admin')
def api_admin_problem_create(req):
    d, tcs = _problem_payload(req.body)
    with db.get_conn() as conn:
        cur = conn.execute(
            'INSERT INTO problems(title,difficulty,tags,description,input_desc,output_desc,samples,hint,'
            'source,time_limit,memory_limit,visible,contest_only,created_by,created_at) '
            'VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
            (d['title'], d['difficulty'], d['tags'], d['description'], d['input_desc'],
             d['output_desc'], d['samples'], d['hint'], d['source'], d['time_limit'],
             d['memory_limit'], d['visible'], d['contest_only'], req.user['id'], db.now_str()))
        pid = cur.lastrowid
        for i, t in enumerate(tcs):
            conn.execute('INSERT INTO testcases(problem_id,input,output,ordinal) VALUES(?,?,?,?)',
                         (pid, t['input'], t['output'], i))
        return {'id': pid}


@route('PUT', r'/api/admin/problems/(\d+)', auth='admin')
def api_admin_problem_update(req):
    pid = int(req.params[0])
    d, tcs = _problem_payload(req.body)
    with db.get_conn() as conn:
        need(db.one(conn.execute('SELECT id FROM problems WHERE id=?', (pid,))), '题目不存在', 404)
        conn.execute(
            'UPDATE problems SET title=?,difficulty=?,tags=?,description=?,input_desc=?,output_desc=?,'
            'samples=?,hint=?,source=?,time_limit=?,memory_limit=?,visible=?,contest_only=? WHERE id=?',
            (d['title'], d['difficulty'], d['tags'], d['description'], d['input_desc'],
             d['output_desc'], d['samples'], d['hint'], d['source'], d['time_limit'],
             d['memory_limit'], d['visible'], d['contest_only'], pid))
        if 'testcases' in req.body:
            conn.execute('DELETE FROM testcases WHERE problem_id=?', (pid,))
            for i, t in enumerate(tcs):
                conn.execute('INSERT INTO testcases(problem_id,input,output,ordinal) VALUES(?,?,?,?)',
                             (pid, t['input'], t['output'], i))
        return {'id': pid}


@route('DELETE', r'/api/admin/problems/(\d+)', auth='admin')
def api_admin_problem_delete(req):
    pid = int(req.params[0])
    with db.get_conn() as conn:
        conn.execute('DELETE FROM testcases WHERE problem_id=?', (pid,))
        conn.execute('DELETE FROM contest_problems WHERE problem_id=?', (pid,))
        conn.execute('DELETE FROM assignment_problems WHERE problem_id=?', (pid,))
        conn.execute('DELETE FROM problems WHERE id=?', (pid,))
        return {'ok': True}


# ---------- 用户
@route('GET', r'/api/admin/users', auth='admin')
def api_admin_users(req):
    kw = (req.query.get('keyword') or '').strip()
    where, params = '', []
    if kw:
        where = 'WHERE username LIKE ? OR display_name LIKE ?'
        params = ['%' + kw + '%'] * 2
    with db.get_conn() as conn:
        items = db.rows(conn.execute('SELECT * FROM users ' + where +
                                     " ORDER BY (status='pending') DESC, id ASC", params))
        return [dict(public_user(u), solved=db.one(conn.execute(
            "SELECT COUNT(DISTINCT problem_id) c FROM submissions WHERE user_id=? AND status='AC'",
            (u['id'],)))['c']) for u in items]


@route('POST', r'/api/admin/users/(\d+)', auth='admin')
def api_admin_user_action(req):
    uid = int(req.params[0])
    action = req.body.get('action')
    with db.get_conn() as conn:
        u = db.one(conn.execute('SELECT * FROM users WHERE id=?', (uid,)))
        need(u, '用户不存在', 404)
        if action == 'approve':
            conn.execute("UPDATE users SET status='active' WHERE id=?", (uid,))
        elif action == 'reject':
            need(u['role'] != 'admin', '不能删除管理员')
            conn.execute('DELETE FROM users WHERE id=?', (uid,))
        elif action == 'ban':
            need(u['role'] != 'admin', '不能封禁管理员')
            conn.execute("UPDATE users SET status='banned' WHERE id=?", (uid,))
            conn.execute('DELETE FROM sessions WHERE user_id=?', (uid,))
        elif action == 'unban':
            conn.execute("UPDATE users SET status='active' WHERE id=?", (uid,))
        elif action == 'set_role':
            role = req.body.get('role')
            need(role in ('admin', 'user'), '角色不合法')
            need(uid != req.user['id'] or role == 'admin', '不能取消自己的管理员权限')
            conn.execute('UPDATE users SET role=? WHERE id=?', (role, uid))
        elif action == 'reset_password':
            pw = req.body.get('password') or '123456'
            need(len(pw) >= 6, '密码至少 6 位')
            conn.execute('UPDATE users SET password=? WHERE id=?', (db.hash_password(pw), uid))
            conn.execute('DELETE FROM sessions WHERE user_id=?', (uid,))
            return {'message': '密码已重置为：' + pw}
        elif action == 'adjust_points':
            delta = int(req.body.get('delta') or 0)
            reason = (req.body.get('reason') or '管理员调整').strip()[:50]
            db.award_points(conn, uid, delta, reason, 'admin', req.user['id'])
        else:
            raise ApiError('未知操作')
        return {'ok': True}


# =====================================================================
# 学生批量导入（Excel / CSV）
# =====================================================================
IMPORT_MAX_ROWS = 1000
IMPORT_TEMPLATE_COLS = ('用户名', '密码', '昵称', '邮箱', '初始积分')

_HEADER_ALIASES = {
    'username': ('用户名', '账号', '帐号', '学号', '登录名', '用户', 'username', 'user', 'account', 'login'),
    'password': ('密码', '初始密码', '登录密码', 'password', 'pwd', 'pass'),
    'display_name': ('昵称', '姓名', '名字', '真实姓名', '学生姓名', 'displayname', 'name', 'nickname'),
    'email': ('邮箱', '电子邮箱', '邮件', 'email', 'mail'),
    'points': ('初始积分', '积分', '起始积分', 'points', 'point', 'score'),
}


def _norm_key(text):
    """表头归一化：去掉括号里的备注、星号、空格和标点，统一小写。"""
    text = re.sub(r'[\(（][^\)）]*[\)）]', '', str(text or ''))
    text = text.replace('*', '').replace('＊', '').replace('：', '').replace(':', '')
    return re.sub(r'[\s_\-·、/]', '', text).lower()


_HEADER_LOOKUP = {}
for _f, _al in _HEADER_ALIASES.items():
    for _a in _al:
        _HEADER_LOOKUP[_norm_key(_a)] = _f


def _map_header(row):
    mapping = {}
    for idx, cell in enumerate(row):
        field = _HEADER_LOOKUP.get(_norm_key(cell))
        if field and field not in mapping:
            mapping[field] = idx
    return mapping


def _cell(row, idx):
    if idx is None or idx >= len(row):
        return ''
    return str(row[idx]).replace('\u200b', '').replace('\ufeff', '').strip()


def _template_xlsx():
    guide = [
        ['列名', '填写规则'],
        ['用户名', '必填。3-20 位字母、数字或下划线，登录时使用；例如 stu01'],
        ['密码', '选填。至少 6 位；留空则使用导入时填写的「默认密码」（默认 123456）'],
        ['昵称', '选填。显示名称，最多 20 个字；留空则与用户名相同'],
        ['邮箱', '选填。例如 zhangsan@school.cn，可留空'],
        ['初始积分', '选填。整数，留空按 0 处理'],
        ['', ''],
        ['填写示例', 'stu01 , 123456 , 张三 , zhangsan@school.cn , 0'],
        ['', '上面这行表示：用户名 stu01、密码 123456、昵称 张三、邮箱 zhangsan@school.cn、积分 0'],
        ['', ''],
        ['注意事项', '只填写第 1 个工作表「学生名单」，第一行的表头请勿修改或删除'],
        ['', '每行一个学生，空白行会自动忽略；单次最多导入 %d 行' % IMPORT_MAX_ROWS],
        ['', '用户名与已有账号重复时，按导入窗口里选择的「重复用户名」方式跳过或更新'],
        ['', '导入后学生默认「正常」状态可直接登录，也可以选择先放进待审核列表'],
        ['', '保存后如果提示格式不对，请确认文件后缀是 .xlsx（或另存为 .csv）'],
    ]
    return xlsx.build_xlsx([
        {'name': '学生名单', 'rows': [list(IMPORT_TEMPLATE_COLS)],
         'widths': [18, 16, 16, 26, 12]},
        {'name': '填写说明', 'rows': guide, 'widths': [22, 92],
         'note_rows': list(range(2, len(guide) + 1))},
    ])


@route('GET', r'/api/admin/users/template', auth='admin')
def api_admin_user_template(req):
    if (req.query.get('format') or '').lower() in ('csv', 'txt'):
        body = ('\ufeff' + ','.join(IMPORT_TEMPLATE_COLS) + '\r\n').encode('utf-8')
        return RawResponse(body, 'text/csv; charset=utf-8', {
            'Content-Disposition': 'attachment; filename="students_template.csv"'})
    return RawResponse(_template_xlsx(),
                       'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', {
                           'Content-Disposition': 'attachment; filename="students_template.xlsx"'})


@route('POST', r'/api/admin/users/import', auth='admin')
def api_admin_users_import(req):
    f = (req.files or {}).get('file')
    need(f is not None, '请选择要导入的表格文件')
    data = f.get('content') or b''
    need(data, '文件是空的')
    need(len(data) <= 8 * 1024 * 1024, '文件不能超过 8MB')
    try:
        rows = xlsx.read_table(data)
    except Exception:
        traceback.print_exc()
        raise ApiError('无法解析这个文件，请使用「下载模板」得到的 .xlsx 或 .csv')
    need(rows, '表格里没有读到内容')

    default_pw = (req.body.get('default_password') or '123456').strip()
    need(len(default_pw) >= 6, '默认密码至少 6 位')
    status = 'pending' if req.body.get('status') == 'pending' else 'active'
    on_dup = 'update' if req.body.get('on_duplicate') == 'update' else 'skip'

    header, first = None, 0
    for i, row in enumerate(rows[:10]):
        m = _map_header(row)
        if 'username' in m:
            header, first = m, i + 1
            break
    has_header = header is not None
    if not has_header:  # 没有表头 → 先按模板列顺序读，若一条都导不进去再报错
        header = {'username': 0, 'password': 1, 'display_name': 2, 'email': 3, 'points': 4}
        first = 0

    body_rows = rows[first:]
    need(len(body_rows) <= IMPORT_MAX_ROWS, '单次最多导入 %d 行，请拆分文件后分批导入' % IMPORT_MAX_ROWS)

    created = updated = skipped = 0
    issues = []
    seen = set()
    hash_cache = {}  # 同一密码只算一次 PBKDF2（120000 轮约 50ms，批量导入必须合并）
    with db.get_conn() as conn:
        for offset, row in enumerate(body_rows):
            line = first + offset + 1
            username = _cell(row, header.get('username'))
            pwd = _cell(row, header.get('password'))
            display = _cell(row, header.get('display_name'))
            email = _cell(row, header.get('email'))
            raw_points = _cell(row, header.get('points'))
            if not any((username, pwd, display, email, raw_points)):
                continue

            if not username:
                issues.append({'row': line, 'username': '', 'kind': 'error', 'reason': '用户名为空'})
                continue
            if not USERNAME_RE.match(username):
                issues.append({'row': line, 'username': username, 'kind': 'error',
                               'reason': '用户名需为 3-20 位字母、数字或下划线'})
                continue
            if username in seen:
                issues.append({'row': line, 'username': username, 'kind': 'error',
                               'reason': '文件内该用户名重复'})
                continue
            seen.add(username)

            if pwd and len(pwd) < 6:
                issues.append({'row': line, 'username': username, 'kind': 'error',
                               'reason': '密码少于 6 位'})
                continue
            pwd = pwd or default_pw
            display = display[:20] or username
            email = email[:60]
            if email and '@' not in email:
                issues.append({'row': line, 'username': username, 'kind': 'warn',
                               'reason': '邮箱格式不正确，已按留空处理'})
                email = ''
            try:
                points = max(0, min(int(float(raw_points)), 100000)) if raw_points else 0
            except ValueError:
                points = 0

            exist = db.one(conn.execute('SELECT id, role FROM users WHERE username=?', (username,)))
            if exist:
                if exist['role'] == 'admin':
                    skipped += 1
                    issues.append({'row': line, 'username': username, 'kind': 'skip',
                                   'reason': '管理员账号，不参与导入'})
                    continue
                if on_dup == 'update':
                    conn.execute('UPDATE users SET display_name=?, email=? WHERE id=?',
                                 (display, email, exist['id']))
                    if pwd != default_pw:
                        if pwd not in hash_cache:
                            hash_cache[pwd] = db.hash_password(pwd)
                        conn.execute('UPDATE users SET password=? WHERE id=?',
                                     (hash_cache[pwd], exist['id']))
                    updated += 1
                else:
                    skipped += 1
                    issues.append({'row': line, 'username': username, 'kind': 'skip',
                                   'reason': '用户名已存在，已跳过'})
                continue
            if pwd not in hash_cache:
                hash_cache[pwd] = db.hash_password(pwd)
            cur = conn.execute(
                'INSERT INTO users(username,password,display_name,email,role,status,points,created_at) '
                'VALUES(?,?,?,?,?,?,?,?)',
                (username, hash_cache[pwd], display, email, 'user', status, 0, db.now_str()))
            if points:
                db.award_points(conn, cur.lastrowid, points, '导入学生账号时的初始积分', 'import', 0)
            created += 1

    if not has_header and not created and not updated:
        raise ApiError('没有识别到「用户名」列：请用「下载模板」得到的表格填写，'
                       '并保留第一行表头（用户名 / 密码 / 昵称 / 邮箱 / 初始积分）')

    return {'created': created, 'updated': updated, 'skipped': skipped,
            'total': len(body_rows), 'default_password': default_pw,
            'issues': issues[:300], 'issue_count': len(issues)}


# ---------- 竞赛
def _contest_payload(b):
    title = (b.get('title') or '').strip()
    need(1 <= len(title) <= 60, '竞赛标题长度需为 1-60 字')
    start = (b.get('start_at') or '').replace('T', ' ')
    end = (b.get('end_at') or '').replace('T', ' ')
    if len(start) == 16:
        start += ':00'
    if len(end) == 16:
        end += ':00'
    need(len(start) == 19 and len(end) == 19, '时间格式不正确')
    need(start < end, '结束时间必须晚于开始时间')
    return {'title': title, 'description': b.get('description') or '',
            'start_at': start, 'end_at': end,
            'kind': 'ioi' if b.get('kind') == 'ioi' else 'acm',
            'password': b.get('password') or '',
            'visible': 1 if b.get('visible', True) else 0}


@route('POST', r'/api/admin/contests', auth='admin')
def api_admin_contest_create(req):
    d = _contest_payload(req.body)
    with db.get_conn() as conn:
        cur = conn.execute(
            'INSERT INTO contests(title,description,start_at,end_at,kind,password,visible,created_at) '
            'VALUES(?,?,?,?,?,?,?,?)',
            (d['title'], d['description'], d['start_at'], d['end_at'], d['kind'],
             d['password'], d['visible'], db.now_str()))
        cid = cur.lastrowid
        _save_contest_problems(conn, cid, req.body.get('problem_ids') or [])
        return {'id': cid}


def _save_contest_problems(conn, cid, pids):
    conn.execute('DELETE FROM contest_problems WHERE contest_id=?', (cid,))
    for i, pid in enumerate(pids[:26]):
        conn.execute('INSERT INTO contest_problems(contest_id,problem_id,alias) VALUES(?,?,?)',
                     (cid, int(pid), chr(ord('A') + i)))


@route('PUT', r'/api/admin/contests/(\d+)', auth='admin')
def api_admin_contest_update(req):
    cid = int(req.params[0])
    d = _contest_payload(req.body)
    with db.get_conn() as conn:
        need(db.one(conn.execute('SELECT id FROM contests WHERE id=?', (cid,))), '竞赛不存在', 404)
        conn.execute('UPDATE contests SET title=?,description=?,start_at=?,end_at=?,kind=?,password=?,visible=? '
                     'WHERE id=?', (d['title'], d['description'], d['start_at'], d['end_at'],
                                    d['kind'], d['password'], d['visible'], cid))
        if 'problem_ids' in req.body:
            _save_contest_problems(conn, cid, req.body.get('problem_ids') or [])
        return {'ok': True}


@route('DELETE', r'/api/admin/contests/(\d+)', auth='admin')
def api_admin_contest_delete(req):
    cid = int(req.params[0])
    with db.get_conn() as conn:
        conn.execute('DELETE FROM contest_problems WHERE contest_id=?', (cid,))
        conn.execute('DELETE FROM contest_users WHERE contest_id=?', (cid,))
        conn.execute('DELETE FROM contests WHERE id=?', (cid,))
        return {'ok': True}


@route('GET', r'/api/admin/contests/(\d+)', auth='admin')
def api_admin_contest_get(req):
    cid = int(req.params[0])
    with db.get_conn() as conn:
        c = db.one(conn.execute('SELECT * FROM contests WHERE id=?', (cid,)))
        need(c, '竞赛不存在', 404)
        c['problem_ids'] = [r['problem_id'] for r in conn.execute(
            'SELECT problem_id FROM contest_problems WHERE contest_id=? ORDER BY id', (cid,))]
        return c


# ---------- 作业
def _assign_payload(b):
    title = (b.get('title') or '').strip()
    need(1 <= len(title) <= 60, '作业标题长度需为 1-60 字')
    start = (b.get('start_at') or '').replace('T', ' ')
    end = (b.get('end_at') or '').replace('T', ' ')
    if len(start) == 16:
        start += ':00'
    if len(end) == 16:
        end += ':00'
    need(len(start) == 19 and len(end) == 19, '时间格式不正确')
    need(start < end, '截止时间必须晚于开始时间')
    return {'title': title, 'description': b.get('description') or '',
            'start_at': start, 'end_at': end,
            'reward': max(0, min(500, int(b.get('reward') or 0))),
            'visible': 1 if b.get('visible', True) else 0}


@route('POST', r'/api/admin/assignments', auth='admin')
def api_admin_assignment_create(req):
    d = _assign_payload(req.body)
    with db.get_conn() as conn:
        cur = conn.execute(
            'INSERT INTO assignments(title,description,start_at,end_at,reward,visible,created_at) '
            'VALUES(?,?,?,?,?,?,?)',
            (d['title'], d['description'], d['start_at'], d['end_at'], d['reward'],
             d['visible'], db.now_str()))
        aid = cur.lastrowid
        _save_assignment_problems(conn, aid, req.body.get('problem_ids') or [])
        return {'id': aid}


def _save_assignment_problems(conn, aid, pids):
    conn.execute('DELETE FROM assignment_problems WHERE assignment_id=?', (aid,))
    for pid in pids[:50]:
        conn.execute('INSERT INTO assignment_problems(assignment_id,problem_id,score) VALUES(?,?,100)',
                     (aid, int(pid)))


@route('PUT', r'/api/admin/assignments/(\d+)', auth='admin')
def api_admin_assignment_update(req):
    aid = int(req.params[0])
    d = _assign_payload(req.body)
    with db.get_conn() as conn:
        need(db.one(conn.execute('SELECT id FROM assignments WHERE id=?', (aid,))), '作业不存在', 404)
        conn.execute('UPDATE assignments SET title=?,description=?,start_at=?,end_at=?,reward=?,visible=? '
                     'WHERE id=?', (d['title'], d['description'], d['start_at'], d['end_at'],
                                    d['reward'], d['visible'], aid))
        if 'problem_ids' in req.body:
            _save_assignment_problems(conn, aid, req.body.get('problem_ids') or [])
        return {'ok': True}


@route('DELETE', r'/api/admin/assignments/(\d+)', auth='admin')
def api_admin_assignment_delete(req):
    aid = int(req.params[0])
    with db.get_conn() as conn:
        conn.execute('DELETE FROM assignment_problems WHERE assignment_id=?', (aid,))
        conn.execute('DELETE FROM assignments WHERE id=?', (aid,))
        return {'ok': True}


@route('GET', r'/api/admin/assignments/(\d+)', auth='admin')
def api_admin_assignment_get(req):
    aid = int(req.params[0])
    with db.get_conn() as conn:
        a = db.one(conn.execute('SELECT * FROM assignments WHERE id=?', (aid,)))
        need(a, '作业不存在', 404)
        a['problem_ids'] = [r['problem_id'] for r in conn.execute(
            'SELECT problem_id FROM assignment_problems WHERE assignment_id=? ORDER BY id', (aid,))]
        return a


# ---------- 资料
@route('POST', r'/api/admin/resources', auth='admin')
def api_admin_resource_create(req):
    b = req.body
    title = (b.get('title') or '').strip()
    need(1 <= len(title) <= 80, '标题长度需为 1-80 字')
    kind = b.get('kind') or 'file'
    with db.get_conn() as conn:
        if kind == 'link':
            url = (b.get('url') or '').strip()
            need(url.startswith('http://') or url.startswith('https://'), '请输入合法的链接地址')
            conn.execute('INSERT INTO resources(title,description,category,kind,url,uploader_id,created_at) '
                         'VALUES(?,?,?,?,?,?,?)',
                         (title, b.get('description') or '', b.get('category') or '学习资料',
                          'link', url, req.user['id'], db.now_str()))
        else:
            f = req.files.get('file')
            need(f and f.get('content'), '请选择要上传的文件')
            need(len(f['content']) <= 200 * 1024 * 1024, '文件不能超过 200MB')
            ext = os.path.splitext(f['filename'])[1][:12]
            fname = uuid.uuid4().hex + ext
            with open(os.path.join(db.UPLOAD_DIR, fname), 'wb') as fp:
                fp.write(f['content'])
            conn.execute('INSERT INTO resources(title,description,category,kind,filename,orig_name,size,'
                         'uploader_id,created_at) VALUES(?,?,?,?,?,?,?,?,?)',
                         (title, b.get('description') or '', b.get('category') or '学习资料',
                          'file', fname, f['filename'], len(f['content']), req.user['id'], db.now_str()))
        return {'ok': True}


@route('DELETE', r'/api/admin/resources/(\d+)', auth='admin')
def api_admin_resource_delete(req):
    rid = int(req.params[0])
    with db.get_conn() as conn:
        r = db.one(conn.execute('SELECT * FROM resources WHERE id=?', (rid,)))
        need(r, '资料不存在', 404)
        if r['kind'] == 'file' and r['filename']:
            try:
                os.remove(os.path.join(db.UPLOAD_DIR, r['filename']))
            except OSError:
                pass
        conn.execute('DELETE FROM resources WHERE id=?', (rid,))
        return {'ok': True}


# ---------- 商城
@route('POST', r'/api/admin/mall', auth='admin')
def api_admin_mall_create(req):
    b = req.body
    name = (b.get('name') or '').strip()
    need(1 <= len(name) <= 40, '商品名称长度需为 1-40 字')
    with db.get_conn() as conn:
        conn.execute('INSERT INTO mall_items(name,description,icon,category,cost,stock,visible,sort,created_at) '
                     'VALUES(?,?,?,?,?,?,?,?,?)',
                     (name, b.get('description') or '', b.get('icon') or '🎁',
                      b.get('category') or '实物', max(1, int(b.get('cost') or 10)),
                      int(b.get('stock') if b.get('stock') is not None else -1),
                      1 if b.get('visible', True) else 0, int(b.get('sort') or 0), db.now_str()))
        return {'ok': True}


@route('PUT', r'/api/admin/mall/(\d+)', auth='admin')
def api_admin_mall_update(req):
    iid = int(req.params[0])
    b = req.body
    with db.get_conn() as conn:
        need(db.one(conn.execute('SELECT id FROM mall_items WHERE id=?', (iid,))), '商品不存在', 404)
        conn.execute('UPDATE mall_items SET name=?,description=?,icon=?,category=?,cost=?,stock=?,visible=?,'
                     'sort=? WHERE id=?',
                     ((b.get('name') or '').strip(), b.get('description') or '', b.get('icon') or '🎁',
                      b.get('category') or '实物', max(1, int(b.get('cost') or 10)),
                      int(b.get('stock') if b.get('stock') is not None else -1),
                      1 if b.get('visible', True) else 0, int(b.get('sort') or 0), iid))
        return {'ok': True}


@route('DELETE', r'/api/admin/mall/(\d+)', auth='admin')
def api_admin_mall_delete(req):
    iid = int(req.params[0])
    with db.get_conn() as conn:
        conn.execute('DELETE FROM mall_items WHERE id=?', (iid,))
        return {'ok': True}


# ---------- 公告 & 设置
@route('POST', r'/api/admin/announcements', auth='admin')
def api_admin_ann_create(req):
    title = (req.body.get('title') or '').strip()
    need(title, '请填写公告标题')
    with db.get_conn() as conn:
        conn.execute('INSERT INTO announcements(title,content,pinned,created_at) VALUES(?,?,?,?)',
                     (title, req.body.get('content') or '', 1 if req.body.get('pinned') else 0, db.now_str()))
        return {'ok': True}


@route('DELETE', r'/api/admin/announcements/(\d+)', auth='admin')
def api_admin_ann_delete(req):
    with db.get_conn() as conn:
        conn.execute('DELETE FROM announcements WHERE id=?', (int(req.params[0]),))
        return {'ok': True}


@route('GET', r'/api/admin/settings', auth='admin')
def api_admin_settings_get(req):
    with db.get_conn() as conn:
        s = db.all_settings(conn)
    s['judge_python_effective'] = judge_interpreter()
    s['server_python'] = sys.executable
    return s


@route('PUT', r'/api/admin/settings', auth='admin')
def api_admin_settings(req):
    allowed = {'site_name', 'site_subtitle', 'registration_open', 'auto_approve',
               'difficulty_points', 'footer_text', 'judge_workers', 'judge_python'}
    body = req.body or {}
    # 评测解释器：留空表示跟随服务解释器；填了就必须是个真实存在的文件
    py = (body.get('judge_python') or '').strip()
    if py and not os.path.isfile(py):
        raise ApiError('评测解释器路径不存在：%s' % py)
    with db.get_conn() as conn:
        for k, v in body.items():
            if k in allowed:
                db.set_setting(conn, k, v)
        if 'judge_workers' in body:
            try:
                start_workers(max(1, min(8, int(body.get('judge_workers') or 2))))
            except Exception:
                pass
        judge_interpreter()
        return {'settings': db.all_settings(conn), 'judge_python_effective': judge_interpreter()}
