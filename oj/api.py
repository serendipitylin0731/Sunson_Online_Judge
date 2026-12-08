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
import hashlib
import sqlite3
import datetime
import threading
import traceback
from collections import Counter
from dataclasses import dataclass, field
from itertools import count
from pathlib import Path, PurePosixPath

from . import code_template, db, judge, plagiarism, problem_import, scoring, xlsx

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


SUBMISSION_PERIOD_MINUTES = {'1h': 60, '2h': 120, '24h': 1440, '3days': 4320, '7days': 10080}


def submission_period_start(period):
    need(period in SUBMISSION_PERIOD_MINUTES, '评测记录时间范围无效')
    return db.now_str(time.time() - SUBMISSION_PERIOD_MINUTES[period] * 60)


def pagination(query, max_size):
    def positive_int(key, default):
        value = query.get(key, default)
        message = '%s 必须为正整数' % key
        need(re.fullmatch(r'[0-9]+', value), message)
        try:
            number = int(value)
        except ValueError:
            raise ApiError(message) from None
        need(number > 0, message)
        return number

    page = positive_int('page', '1')
    size = min(max_size, positive_int('page_size', '20'))
    need(page - 1 <= (2**63 - 1) // size, '页码超出范围')
    return page, size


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
    points = u['points'] if u['role'] != 'admin' else None
    return {
        'id': u['id'], 'uid': u['uid'], 'username': u['uid'] or u['username'], 'display_name': u['display_name'],
        'real_name': u.get('real_name', ''),
        'name_locked': bool(u.get('name_locked')),
        'email': u.get('email', ''), 'role': u['role'], 'status': u['status'],
        'points': points, 'bio': u.get('bio', ''),
        'created_at': u['created_at'], 'last_login': u.get('last_login'),
        'level': db.level_of(points) if points is not None else None,
    }


def _visible_name(is_admin):
    """SQL 表达式，调用方使用 u 作为用户表别名。"""
    return "COALESCE(NULLIF(u.real_name, ''), u.display_name)" if is_admin else 'u.display_name'


def _visible_login_id(is_admin):
    return 'COALESCE(u.uid, u.username)' if is_admin else 'NULL'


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


def discussion_unlocked(conn, pid, user):
    return bool(user and (user['role'] == 'admin' or conn.execute(
        "SELECT 1 FROM submissions WHERE user_id=? AND problem_id=? AND status='AC' LIMIT 1",
        (user['id'], pid)).fetchone()))


def check_discussion_access(conn, pid, user):
    if pid:
        problem = db.one(conn.execute('SELECT id,visible,contest_only FROM problems WHERE id=?', (pid,)))
        need(problem, '题目不存在', 404)
        check_problem_access(conn, problem, user)
        need(discussion_unlocked(conn, pid, user), '通过本题后可查看题解和讨论', 403)


def problem_card(p, status_map=None):
    tags = jl(p.get('tags'), [])
    return {
        'id': p['id'], 'title': p['title'], 'difficulty': p['difficulty'], 'tags': tags,
        'submit_count': p.get('submit_count', 0), 'ac_count': p.get('ac_count', 0),
        'visible': p['visible'], 'contest_only': p['contest_only'],
        'has_code_template': bool(p.get('code_template')),
        'my_status': (status_map or {}).get(p['id'], ''),
    }


def _problem_max_points(conn, problem):
    return sum(_problem_weights(conn, problem))


_SUBMISSION_SCORE_TEXT = "COALESCE(NULLIF(s.score_exact,''),CAST(s.score AS TEXT))"


# ---------------------------------------------------------------- 班级辅助
def class_name_map(conn):
    return {r['id']: r['name'] for r in conn.execute('SELECT id,name FROM classes')}


def class_ids_of_user(conn, uid):
    if not uid:
        return set()
    return {r['class_id'] for r in conn.execute(
        'SELECT class_id FROM class_members WHERE user_id=?', (uid,))}


def assignment_audience(conn, a):
    """返回 (班级 ID 列表, 班级名列表, 是否面向全体)。"""
    ids = [int(x) for x in jl(a.get('class_ids'), []) if str(x).isdigit()]
    if not ids:
        return [], [], True
    names = class_name_map(conn)
    keep = [i for i in ids if i in names]
    return keep, [names[i] for i in keep], not keep


def can_see_assignment(conn, a, user):
    if user and user['role'] == 'admin':
        return True
    if not a['visible']:
        return False
    ids, _, everyone = assignment_audience(conn, a)
    if everyone:
        return True
    if not user:
        return False
    return bool(class_ids_of_user(conn, user['id']) & set(ids))


# =====================================================================
# 评测队列
# =====================================================================
JUDGE_QUEUE = queue.PriorityQueue()
WORKERS = []
_worker_lock = threading.Lock()
_judge_sequence = count()
_SUBMISSION_PRIORITY, _SAMPLE_PRIORITY = 0, 1
_MAX_SAMPLE_JOBS = 32
_MAX_SAMPLE_RESULTS = 256
_SAMPLE_RESULT_TTL = 300
_sample_lock = threading.Lock()
_sample_active = {}
_sample_results = {}


@dataclass
class _SampleRun:
    user_id: int
    problem_id: int
    status: str = 'PD'
    cases: list = field(default_factory=list)
    message: str = ''
    expires_at: float = 0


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
    JUDGE_QUEUE.put((_SUBMISSION_PRIORITY, next(_judge_sequence), sid))


def _prune_sample_results(now):
    # 调用方须持有 _sample_lock。结果按完成顺序存放。
    while _sample_results:
        oldest = next(iter(_sample_results))
        if len(_sample_results) <= _MAX_SAMPLE_RESULTS and _sample_results[oldest].expires_at > now:
            break
        del _sample_results[oldest]


def _finish_sample_run(run_id, status, cases, message):
    with _sample_lock:
        run = _sample_active.pop(run_id, None)
        if run is not None:
            run.status, run.cases, run.message = status, cases, message
            _store_sample_result(run_id, run)


def _store_sample_result(run_id, run):
    # 调用方须持有 _sample_lock。
    now = time.monotonic()
    run.expires_at = now + _SAMPLE_RESULT_TTL
    _sample_results[run_id] = run
    _prune_sample_results(now)


def _sample_problem(conn, pid, user):
    need(0 < pid <= 2**63 - 1, '题目不存在', 404)
    problem = db.one(conn.execute(
        'SELECT id,visible,contest_only,samples,code_template,score_mode,time_limit,memory_limit '
        'FROM problems WHERE id=?', (pid,)))
    need(problem, '题目不存在', 404)
    check_problem_access(conn, problem, user)
    return problem


def _public_sample_cases(problem):
    samples = jl(problem['samples'], [])
    need(isinstance(samples, list) and all(
        isinstance(sample, dict) and all(isinstance(sample.get(key), str) for key in ('input', 'output'))
        for sample in samples), '题目样例格式不正确，请联系管理员')
    need(samples, '这道题没有公开样例，无法试运行')
    return samples


def _judge_sample_run(run_id, code, samples, time_limit, memory_limit):
    with _sample_lock:
        run = _sample_active[run_id]
        run.status = 'JD'
    cases = []
    try:
        with db.get_conn() as conn:
            user = db.one(conn.execute(
                "SELECT id,role FROM users WHERE id=? AND status='active'", (run.user_id,)))
            need(user, '账号不可用', 403)
            _sample_problem(conn, run.problem_id, user)
        status, _, _, cases, message = judge.judge(code, samples, time_limit, memory_limit, python=judge_interpreter())
    except ApiError as exc:
        status, message = 'SE', exc.message
    except Exception:
        traceback.print_exc()
        status, message = 'SE', '样例评测系统异常，请联系管理员'
    message = message[:1200]
    for case in cases:
        case.pop('score', None)
        case.pop('max_score', None)
        if case['status'] == 'SE':
            case['message'] = '样例评测系统异常，请联系管理员'
    # 编译失败或评测环境故障会中断 judge，其他样例仍给出明确结果。
    unfinished_status = 'CE' if status == 'CE' else 'SE'
    cases.extend({'case': i, 'status': unfinished_status, 'time': 0, 'message': message}
                 for i in range(len(cases) + 1, len(samples) + 1))
    _finish_sample_run(run_id, status, cases, message)


def _problem_weights(conn, problem):
    if problem['score_mode'] == 'blanks':
        item_count = len(jl(problem['blank_keys'], []))
    else:
        item_count = conn.execute('SELECT COUNT(*) FROM testcases WHERE problem_id=?', (problem['id'],)).fetchone()[0]
    return scoring.resolve_case_points(problem['case_points'], item_count)


def judge_one(sid):
    with db.get_conn() as conn:
        s = db.one(conn.execute('SELECT * FROM submissions WHERE id=?', (sid,)))
        if not s or s['status'] == 'VOID':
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
    keys = jl(p['blank_keys'], [])
    weights = scoring.resolve_case_points(p['case_points'], len(keys) if p['score_mode'] == 'blanks' else len(tcs))
    if s['blank_response'] or p['score_mode'] == 'blanks':
        if (not s['blank_response'] or p['score_mode'] != 'blanks'
                or s['template_version'] != code_template.version(p['code_template'], 'blanks')):
            status, score, tused, detail, msg = 'SE', 0, 0, [], '题目的填空模板已修改，请重新提交'
        else:
            status, score, tused, detail, msg = judge.grade_blanks(
                jl(s['blank_response'], []), keys, case_points=weights)
    elif not tcs:
        status, score, tused, detail, msg = 'SE', 0, 0, [], '该题目还没有测试数据，请联系管理员'
    else:
        status, score, tused, detail, msg = judge.judge(
            s['code'], tcs, p['time_limit'], p['memory_limit'], python=judge_interpreter(),
            case_points=weights)

    stored_score, exact_score = scoring.split_points(score)
    with db.get_conn() as conn:
        conn.execute(
            'UPDATE submissions SET status=?,score=?,score_exact=?,max_score=?,time_used=?,detail=?,message=?,'
            'judged_at=? WHERE id=?',
            (status, stored_score, exact_score, scoring.points_text(sum(weights)), tused,
             json.dumps(detail, ensure_ascii=False), msg, db.now_str(), sid))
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
        points = db.reward_setting(conn, 'contest_ac_points')
        db.award_points_once(conn, uid, 'contest', s['contest_id'], points,
                             '竞赛通过奖励')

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
        priority, _, job = JUDGE_QUEUE.get()
        try:
            if priority == _SAMPLE_PRIORITY:
                _judge_sample_run(*job)
                continue
            sid = job
            judge_one(sid)
        except Exception:
            traceback.print_exc()
            if priority == _SAMPLE_PRIORITY:
                _finish_sample_run(job[0], 'SE', [], '样例评测系统异常，请联系管理员')
                continue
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
def _problem_tags(conn):
    return db.rows(conn.execute("SELECT id,name,category FROM problem_tags ORDER BY category='',category,name"))


def site_meta(conn, signed_in):
    st = db.all_settings(conn)
    settings = {
        'site_name': st.get('site_name', '星火 OJ'),
        'site_subtitle': st.get('site_subtitle', ''),
        'registration_open': st.get('registration_open', '1') == '1',
        'auto_approve': st.get('auto_approve', '0') == '1',
        'footer_text': st.get('footer_text', ''),
    }
    if not signed_in:
        return {'settings': settings}
    settings['difficulty_points'] = jl(st.get('difficulty_points'), db.DIFF_POINTS)
    stats = {
        'problems': db.one(conn.execute('SELECT COUNT(*) c FROM problems WHERE visible=1 AND contest_only=0'))['c'],
        'users': db.one(conn.execute("SELECT COUNT(*) c FROM users WHERE status='active'"))['c'],
        'submissions': db.one(conn.execute('SELECT COUNT(*) c FROM submissions'))['c'],
        'accepted': db.one(conn.execute("SELECT COUNT(*) c FROM submissions WHERE status='AC'"))['c'],
    }
    anns = db.rows(conn.execute(
        'SELECT id,title,content,pinned,created_at FROM announcements WHERE show_on_home=1 '
        'ORDER BY pinned DESC, id DESC LIMIT 6'))
    tags = _problem_tags(conn)
    groups = {}
    for tag in tags:
        groups.setdefault(tag['category'] or '未分类', []).append(tag['name'])
    return {
        'settings': settings,
        'difficulties': db.DIFFICULTIES,
        'tags': [tag['name'] for tag in tags],
        'tag_groups': [{'name': category, 'tags': names} for category, names in groups.items()],
        'stats': stats,
        'announcements': anns,
        'levels': [{'threshold': t, 'name': n} for t, n in db.LEVELS],
    }


@route('GET', r'/api/meta')
def api_meta(req):
    with db.get_conn() as conn:
        return site_meta(conn, bool(req.user))


@route('GET', r'/api/home', auth='user')
def api_home(req):
    timestamp = time.time()
    now, later = db.now_str(timestamp), db.now_str(timestamp + 24 * 3600)
    running, upcoming = [], []
    with db.get_conn() as conn:
        classes = {str(cid) for cid in class_ids_of_user(conn, req.user['id'])}
        assignments = db.rows(conn.execute(
            'SELECT id,title,start_at,end_at,class_ids FROM assignments '
            'WHERE visible=1 AND start_at<=? AND end_at>=?', (later, now)))
        for item in assignments:
            audience = jl(item.pop('class_ids'), [])
            if audience and classes.isdisjoint(map(str, audience)):
                continue
            item['kind'] = 'assignment'
            (running if item['start_at'] <= now else upcoming).append(item)
        contests = db.rows(conn.execute(
            'SELECT c.id,c.title,c.start_at,c.end_at FROM contests c '
            'WHERE c.visible=1 AND c.start_at<=? AND c.end_at>=? AND '
            '(c.start_at>? OR EXISTS(SELECT 1 FROM contest_users u WHERE u.contest_id=c.id AND u.user_id=?))',
            (later, now, now, req.user['id'])))
        for item in contests:
            item['kind'] = 'contest'
            (running if item['start_at'] <= now else upcoming).append(item)
    return {'running': sorted(running, key=lambda item: item['end_at']),
            'upcoming': sorted(upcoming, key=lambda item: item['start_at'])}


# =====================================================================
# 认证
# =====================================================================
def _student_uid(value):
    uid = value.strip() if isinstance(value, str) else ''
    need(uid and len(uid) <= 64 and uid.isprintable(), 'UID 必填，最多 64 个可显示字符')
    return uid


def _legacy_login_user(conn, login_id):
    return db.one(conn.execute('SELECT * FROM users WHERE username=? AND uid IS NULL', (login_id,)))


def _login_user(conn, login_id):
    legacy = _legacy_login_user(conn, login_id)
    if legacy and legacy['role'] == 'admin':
        return legacy
    return db.one(conn.execute('SELECT * FROM users WHERE uid=?', (login_id,))) or legacy


@route('POST', r'/api/auth/register')
def api_register(req):
    b = req.body
    uid = _student_uid(b.get('uid'))
    name = (b.get('real_name') or '').strip()
    password = b.get('password') or ''
    display = (b.get('display_name') or '').strip() or _imported_nickname(name, uid)
    email = (b.get('email') or '').strip()
    need(1 <= len(name) <= 20, '真实姓名需为 1-20 字')
    need(isinstance(password, str) and len(password) >= 6, '密码至少 6 位')
    need(len(display) <= 20, '昵称最多 20 个字符')
    with db.get_conn() as conn:
        conn.execute('BEGIN IMMEDIATE')
        need(db.get_setting(conn, 'registration_open', '1') == '1', '当前未开放注册，请联系管理员', 403)
        need(not _login_user(conn, uid), '该 UID 已被占用')
        auto = db.get_setting(conn, 'auto_approve', '0') == '1'
        status = 'active' if auto else 'pending'
        conn.execute(
            'INSERT INTO users(username,uid,password,display_name,real_name,email,role,status,created_at) '
            "VALUES(?,?,?,?,?,?,'user',?,?)",
            (uuid.uuid4().hex, uid, db.hash_password(password), display, name, email, status, db.now_str()))
        return {'status': status,
                'message': '注册成功，可以直接登录' if auto else '注册申请已提交，请等待管理员审核'}


# =====================================================================
# 登录保护：防止有人拿字典猜密码
# =====================================================================
def _login_rules(conn):
    """从设置里读阈值，越界就夹到安全区间，防止管理员填 0 把自己锁死。"""
    def num(key, default, lo, hi):
        try:
            v = int(db.get_setting(conn, key, str(default)) or default)
        except (TypeError, ValueError):
            v = default
        return max(lo, min(hi, v))
    return {
        'on': (db.get_setting(conn, 'login_guard', '1') or '1') == '1',
        'ip_limit': num('login_ip_limit', 10, 3, 100),
        'user_limit': num('login_user_limit', 5, 3, 50),
        'lock': num('login_lock_seconds', 600, 30, 86400),
    }


def _login_blocked(conn, ip, username, rules):
    """还要等多少秒才能再试；0 表示放行。

    用的是滑动窗口：只看最近 lock 秒内的失败次数，超了就按「最后一次失败」往后推 lock 秒。
    被拒绝的尝试不会写进流水，否则窗口永远滑不出去，人就真被永久锁死了。
    """
    if not rules['on']:
        return 0
    now = time.time()
    since = now - rules['lock']
    wait = 0
    if ip:
        row = db.one(conn.execute(
            'SELECT COUNT(*) c, MAX(created_at) t FROM login_attempts '
            'WHERE ip=? AND success=0 AND created_at>=?', (ip, since)))
        if row['c'] >= rules['ip_limit']:
            wait = max(wait, int(rules['lock'] - (now - row['t'])) + 1)
    if username:
        row = db.one(conn.execute(
            'SELECT COUNT(*) c, MAX(created_at) t FROM login_attempts '
            'WHERE username=? AND success=0 AND created_at>=?', (username, since)))
        if row['c'] >= rules['user_limit']:
            wait = max(wait, int(rules['lock'] - (now - row['t'])) + 1)
    return max(0, wait)


def _remember_login(conn, ip, username, success):
    conn.execute('INSERT INTO login_attempts(ip,username,success,created_at) VALUES(?,?,?,?)',
                 (ip, username, 1 if success else 0, time.time()))
    if success and username:
        # 登录成功后清掉这个账号的失败记录：老师想起密码了，不该继续被上次的失误连累
        conn.execute('DELETE FROM login_attempts WHERE username=? AND success=0', (username,))
    conn.execute('DELETE FROM login_attempts WHERE created_at < ?', (time.time() - 86400,))


@route('POST', r'/api/auth/login')
def api_login(req):
    login_id = req.body.get('uid', req.body.get('username'))
    login_id = login_id.strip() if isinstance(login_id, str) else ''
    password = req.body.get('password') or ''
    ip = req.ip or ''
    with db.get_conn() as conn:
        rules = _login_rules(conn)
        wait = _login_blocked(conn, ip, login_id, rules)
        if wait > 0:
            raise ApiError('尝试次数过多，请约 %d 分钟后再试（或联系管理员解锁）'
                           % max(1, (wait + 59) // 60), 429)
        u = _login_user(conn, login_id)
        if not (u and isinstance(password, str) and db.verify_password(password, u['password'])):
            _remember_login(conn, ip, login_id, False)
            conn.commit()          # 先落盘：下面抛 ApiError 会让 with 回滚，失败记录不能丢
            raise ApiError('登录标识或密码错误', 401)
        need(u['status'] != 'banned', '该账号已被封禁，请联系管理员', 403)
        need(u['status'] != 'pending', '账号正在等待管理员审核，请稍后再试', 403)
        _remember_login(conn, ip, login_id, True)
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
            'rank': None if u['role'] == 'admin' else conn.execute(
                "SELECT COUNT(*)+1 FROM users WHERE status='active' AND role<>'admin' "
                "AND (points>? OR (points=? AND id<?))", (u['points'], u['points'], u['id'])).fetchone()[0],
            'redemptions': None if u['role'] == 'admin' else db.one(conn.execute(
                'SELECT COUNT(*) c FROM redemptions WHERE user_id=?', (u['id'],)))['c'],
        }
        return {'user': public_user(u), 'stats': st}


@route('POST', r'/api/auth/profile', auth='user')
def api_update_profile(req):
    b = req.body
    bio = (b.get('bio') or '').strip()[:200]
    email = (b.get('email') or '').strip()[:80]
    with db.get_conn() as conn:
        conn.execute('BEGIN IMMEDIATE')
        uid = req.user['id']
        user = db.one(conn.execute('SELECT * FROM users WHERE id=?', (uid,)))
        need(user, '账号不存在', 404)
        need('uid' not in b or b['uid'] == user['uid'], 'UID 由管理员分配', 403)
        display = b.get('display_name', user['display_name'])
        real_name = b.get('real_name', user['real_name'])
        need(isinstance(display, str), '昵称须为文本')
        need(isinstance(real_name, str), '真实姓名须为文本')
        display = display.strip()
        real_name = real_name.strip()
        if user['role'] == 'user' or user['name_locked']:
            need(real_name == user['real_name'], '真实姓名由管理员管理', 403)
        need(1 <= len(display) <= 20, '昵称长度需为 1-20')
        need(len(real_name) <= 20, '真实姓名最多 20 个字符')
        conn.execute('UPDATE users SET display_name=?, real_name=?, bio=?, email=? WHERE id=?',
                     (display, real_name, bio, email, uid))
        u = db.one(conn.execute('SELECT * FROM users WHERE id=?', (uid,)))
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
PROBLEM_TAG_MATCH = ("EXISTS (SELECT 1 FROM json_each("
                     "CASE WHEN json_valid(p.tags) THEN p.tags ELSE '[]' END) AS tag WHERE tag.value=?)")


@route('GET', r'/api/problems', auth='user')
def api_problems(req):
    q = req.query
    page, size = pagination(q, 1000)
    where, params = [], []
    if not (req.user and req.user['role'] == 'admin'):
        where.append('p.visible=1 AND p.contest_only=0')
    kw = (q.get('keyword') or '').strip()
    if kw:
        where.append('(p.title LIKE ? OR p.id = ?)')
        params += ['%' + kw + '%', int(kw) if kw.isdigit() else -1]
    if q.get('difficulty'):
        where.append('p.difficulty = ?')
        params.append(db.normalize_difficulty(q['difficulty']))
    if q.get('tag'):
        where.append(PROBLEM_TAG_MATCH)
        params.append(q['tag'])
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


@route('GET', r'/api/problems/(\d+)', auth='user')
def api_problem_detail(req):
    pid = int(req.params[0])
    with db.get_conn() as conn:
        p = db.one(conn.execute('SELECT * FROM problems WHERE id=?', (pid,)))
        need(p, '题目不存在', 404)
        check_problem_access(conn, p, req.user)
        submit_count = db.one(conn.execute('SELECT COUNT(*) c FROM submissions WHERE problem_id=?', (pid,)))['c']
        ac_users = db.one(conn.execute(
            "SELECT COUNT(DISTINCT user_id) c FROM submissions WHERE problem_id=? AND status='AC'", (pid,)))['c']
        tc_count = (len(jl(p['blank_keys'], [])) if p['score_mode'] == 'blanks' else
                    conn.execute('SELECT COUNT(*) FROM testcases WHERE problem_id=?', (pid,)).fetchone()[0])
        unlocked = discussion_unlocked(conn, pid, req.user)
        post_count = db.one(conn.execute(
            'SELECT COUNT(*) c FROM posts WHERE problem_id=? AND reply_to=0', (pid,)))['c']
        solution_count = db.one(conn.execute(
            "SELECT COUNT(*) c FROM posts WHERE problem_id=? AND reply_to=0 AND kind='solution'", (pid,)))['c']
        data = {
            'id': p['id'], 'title': p['title'], 'difficulty': p['difficulty'],
            'tags': jl(p['tags'], []), 'description': p['description'],
            'input_desc': p['input_desc'], 'output_desc': p['output_desc'],
            'samples': jl(p['samples'], []), 'hint': p['hint'], 'source': p['source'],
            'time_limit': p['time_limit'], 'memory_limit': p['memory_limit'],
            'submit_count': submit_count, 'ac_count': ac_users, 'testcase_count': tc_count,
            'max_score': scoring.wire_points(sum(scoring.resolve_case_points(p['case_points'], tc_count))),
            'score_mode': p['score_mode'],
            'post_count': post_count if unlocked else 0, 'solution_count': solution_count if unlocked else 0,
            'discussion_unlocked': unlocked,
            'contest_only': p['contest_only'], 'visible': p['visible'],
            'editor': code_template.editor(p['code_template'], p['score_mode']) if p['code_template'] else None,
            'my_best': None,
        }
        if req.user:
            r = db.one(conn.execute(
                'SELECT status,score,score_exact,max_score,time_used,id FROM submissions s WHERE user_id=? AND problem_id=? '
                f"ORDER BY (status='AC') DESC,length({_SUBMISSION_SCORE_TEXT}) DESC, {_SUBMISSION_SCORE_TEXT} DESC,id ASC LIMIT 1",
                (req.user['id'], pid)))
            if r:
                r['score'] = scoring.wire_points(scoring.submission_points(r))
                r['max_score'] = scoring.wire_points(scoring.parse_points(r['max_score']))
                r.pop('score_exact')
            data['my_best'] = r
            data['my_attempts'] = db.one(conn.execute(
                'SELECT COUNT(*) c FROM submissions WHERE user_id=? AND problem_id=?',
                (req.user['id'], pid)))['c']
        return data


# =====================================================================
# 提交 & 评测记录
# =====================================================================
def _submission_code(problem, body, *, sample_run=False):
    template, score_mode = problem['code_template'], problem['score_mode']
    violations = []
    if template:
        need('code' not in body, '此题需要通过填空编辑器提交')
        need(body.get('template_version') == code_template.version(template, score_mode),
             '题目代码模板已更新，请刷新题目后再提交', 409)
        answers = body.get('answers')
        try:
            violations = code_template.blank_semicolon_indices(template, answers)
            if violations:
                code = code_template.assemble_for_display(template, answers)
            elif sample_run:
                code = code_template.assemble(template, answers, allow_blank_comment=score_mode == 'blanks')
            else:
                code = code_template.assemble(template, answers, literal=score_mode == 'blanks')
        except code_template.TemplateError as exc:
            raise ApiError(str(exc)) from None
    else:
        need('template_version' not in body, '题目已改为普通编程题，请刷新题目后再提交', 409)
        code = body.get('code')
    need(isinstance(code, str) and code.strip(), '代码不能为空')
    need(len(code) <= code_template.MAX_CODE, '代码过长（上限 256KB）')
    return code, violations


@route('POST', r'/api/problems/([0-9]{1,19})/sample-runs', auth='user')
def api_start_sample_run(req):
    pid = int(req.params[0])
    need(isinstance(req.body, dict), '试运行请求格式不正确')
    with db.get_conn() as conn:
        problem = _sample_problem(conn, pid, req.user)
        samples = _public_sample_cases(problem)
        code, violations = _submission_code(problem, req.body, sample_run=True)
    run_id = uuid.uuid4().hex
    run = _SampleRun(req.user['id'], pid)
    with _sample_lock:
        _prune_sample_results(time.monotonic())
        need(all(active.user_id != run.user_id for active in _sample_active.values()),
             '已有样例试运行在等待或执行，请稍候', 409)
        if violations:
            run.status = 'VOID'
            run.message = code_template.blank_semicolon_message(violations)
            run.cases = [{'case': i, 'status': 'VOID', 'time': 0, 'message': run.message}
                         for i in range(1, len(samples) + 1)]
            _store_sample_result(run_id, run)
            return {'id': run_id, 'status': run.status, 'cases': run.cases, 'message': run.message}
        need(len(_sample_active) < _MAX_SAMPLE_JOBS, '样例试运行队列已满，请稍后重试', 429)
        _sample_active[run_id] = run
        job = (run_id, code, samples, problem['time_limit'], problem['memory_limit'])
        JUDGE_QUEUE.put((_SAMPLE_PRIORITY, next(_judge_sequence), job))
    return {'id': run_id, 'status': 'PD'}


@route('GET', r'/api/problems/([0-9]{1,19})/sample-runs/([0-9a-f]{32})', auth='user')
def api_sample_run_status(req):
    pid, run_id = int(req.params[0]), req.params[1]
    with _sample_lock:
        _prune_sample_results(time.monotonic())
        run = _sample_active.get(run_id) or _sample_results.get(run_id)
        need(run and run.problem_id == pid and run.user_id == req.user['id'], '试运行记录不存在或已过期', 404)
        result = {'status': run.status, 'cases': run.cases, 'message': run.message}
    with db.get_conn() as conn:
        problem = db.one(conn.execute('SELECT id,visible,contest_only FROM problems WHERE id=?', (pid,)))
        need(problem, '题目不存在', 404)
        check_problem_access(conn, problem, req.user)
    return result


@route('POST', r'/api/submissions', auth='user')
def api_submit(req):
    b = req.body
    need(isinstance(b, dict), '提交请求格式不正确')
    pid = int(b.get('problem_id') or 0)
    need(pid, '缺少题目 ID')
    cid = int(b['contest_id']) if b.get('contest_id') else None
    aid = int(b['assignment_id']) if b.get('assignment_id') else None
    with db.get_conn() as conn:
        p = db.one(conn.execute('SELECT * FROM problems WHERE id=?', (pid,)))
        need(p, '题目不存在', 404)
        check_problem_access(conn, p, req.user)
        template = p['code_template']
        code, violations = _submission_code(p, b)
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
            need(can_see_assignment(conn, a, req.user), '这份作业没有下发给你的班级', 403)
            need(db.one(conn.execute(
                'SELECT id FROM assignment_problems WHERE assignment_id=? AND problem_id=?', (aid, pid))),
                '该题目不属于这份作业')
        blank_response, template_version = '', ''
        if template and p['score_mode'] == 'blanks':
            blank_response = json.dumps(b['answers'], ensure_ascii=False)
            template_version = b['template_version']
        weights = _problem_weights(conn, p)
        max_score = scoring.points_text(sum(weights))
        now = db.now_str()
        message = code_template.blank_semicolon_message(violations) if violations else ''
        detail = [{'case': i, 'status': 'VOID', 'time': 0, 'message': '单行填空不得包含分号'}
                  for i in violations]
        if p['score_mode'] == 'blanks':
            for case in detail:
                case.update(score=0, max_score=scoring.wire_points(weights[case['case'] - 1]))
        cur = conn.execute(
            'INSERT INTO submissions(user_id,problem_id,contest_id,assignment_id,lang,code,status,created_at,'
            'blank_response,template_version,detail,message,judged_at,max_score) '
            "SELECT ?,?,?,?,'python3',?,?,?,?,?,?,?,?,? WHERE EXISTS "
            '(SELECT 1 FROM problems p WHERE p.id=? AND p.code_template=? AND p.score_mode=? AND p.case_points=? '
            "AND ((p.score_mode='blanks' AND p.blank_keys=?) OR (p.score_mode='tests' AND "
            '(SELECT COUNT(*) FROM testcases t WHERE t.problem_id=p.id)=?)))',
            (req.user['id'], pid, cid, aid, code, 'VOID' if violations else 'PD', now,
             blank_response, template_version, json.dumps(detail, ensure_ascii=False), message, now if violations else None,
             max_score, pid, template, p['score_mode'], p['case_points'], p['blank_keys'], len(weights)))
        need(cur.rowcount == 1, '题目已更新，请刷新题目后再提交', 409)
        sid = cur.lastrowid
    if violations:
        return {'id': sid, 'status': 'VOID', 'message': message}
    enqueue(sid)
    return {'id': sid}


@route('GET', r'/api/submissions', auth='user')
def api_submissions(req):
    q = req.query
    is_admin = req.user['role'] == 'admin'
    name = _visible_name(is_admin)
    page, size = pagination(q, 100)
    where, params = [], []
    identifiers = {}
    if q.get('mine') == '1':
        where.append('s.user_id=?')
        params.append(req.user['id'])
    for key in ('user_id', 'problem_id', 'contest_id', 'assignment_id'):
        if not q.get(key):
            continue
        try:
            number = int(q[key])
        except ValueError:
            raise ApiError('%s 必须为正整数' % key) from None
        need(0 < number <= 2**63 - 1, '%s 超出范围' % key)
        identifiers[key] = number
        where.append(f's.{key}=?')
        params.append(number)
    period = q.get('period')
    if period:
        where.append('s.created_at>=?')
        params.append(submission_period_start(period))
    if q.get('status'):
        where.append('s.status=?')
        params.append(q['status'])
    if q.get('keyword'):
        where.append(f'(u.display_name LIKE ? OR u.real_name LIKE ? OR {_visible_login_id(True)} LIKE ?)'
                     if is_admin else 'u.display_name LIKE ?')
        params += ['%' + q['keyword'] + '%'] * (3 if is_admin else 1)
    sql_where = ('WHERE ' + ' AND '.join(where)) if where else ''
    with db.get_conn() as conn:
        scope = None
        if 'contest_id' in identifiers:
            contest = db.one(conn.execute('SELECT id,title,visible,start_at FROM contests WHERE id=?',
                                          (identifiers['contest_id'],)))
            need(contest and (contest['visible'] or is_admin), '竞赛不存在', 404)
            need(is_admin or contest['start_at'] <= db.now_str(), '竞赛开始后可查看评测记录', 403)
            scope = {'kind': 'contest', 'id': contest['id'], 'title': contest['title']}
        if 'assignment_id' in identifiers:
            assignment = db.one(conn.execute('SELECT id,title,visible,class_ids FROM assignments WHERE id=?',
                                             (identifiers['assignment_id'],)))
            need(assignment, '作业不存在', 404)
            need(can_see_assignment(conn, assignment, req.user), '这份作业没有下发给你的班级', 403)
            scope = {'kind': 'assignment', 'id': assignment['id'], 'title': assignment['title']}
        total = db.one(conn.execute(
            'SELECT COUNT(*) c FROM submissions s JOIN users u ON u.id=s.user_id ' + sql_where, params))['c']
        items = db.rows(conn.execute(
            'SELECT s.id,s.user_id,s.problem_id,s.contest_id,s.assignment_id,s.status,s.score,s.score_exact,s.max_score,'
            f's.time_used,s.created_at, {name} AS display_name, {_visible_login_id(is_admin)} AS username, '
            "COALESCE(p.title, 'P' || s.problem_id || '（题目已删除）') AS problem_title, "
            'p.difficulty, c.title AS contest_title '
            'FROM submissions s JOIN users u ON u.id=s.user_id '
            'LEFT JOIN problems p ON p.id=s.problem_id LEFT JOIN contests c ON c.id=s.contest_id '
            + sql_where + ' ORDER BY s.id DESC LIMIT ? OFFSET ?', params + [size, (page - 1) * size]))
        for item in items:
            item['score'] = scoring.wire_points(scoring.submission_points(item))
            item['max_score'] = scoring.wire_points(scoring.parse_points(item['max_score']))
            item.pop('score_exact')
        return {'total': total, 'page': page, 'page_size': size, 'items': items, 'scope': scope}


@route('GET', r'/api/submissions/(\d+)', auth='user')
def api_submission_detail(req):
    sid = int(req.params[0])
    is_admin = req.user['role'] == 'admin'
    name = _visible_name(is_admin)
    with db.get_conn() as conn:
        s = db.one(conn.execute(
            f'SELECT s.*, {name} AS display_name, {_visible_login_id(is_admin)} AS username, '
            "COALESCE(p.title, 'P' || s.problem_id || '（题目已删除）') AS problem_title, p.difficulty, "
            'c.title AS contest_title FROM submissions s '
            'JOIN users u ON u.id=s.user_id LEFT JOIN problems p ON p.id=s.problem_id '
            'LEFT JOIN contests c ON c.id=s.contest_id WHERE s.id=?', (sid,)))
        need(s, '记录不存在', 404)
        is_owner = req.user and req.user['id'] == s['user_id']
        detail = jl(s['detail'], [])
        data = {
            'id': s['id'], 'status': s['status'], 'score': scoring.wire_points(scoring.submission_points(s)),
            'max_score': scoring.wire_points(scoring.parse_points(s['max_score'])),
            'time_used': s['time_used'], 'created_at': s['created_at'],
            'judged_at': s['judged_at'], 'message': s['message'],
            'problem_id': s['problem_id'], 'problem_title': s['problem_title'],
            'difficulty': s['difficulty'], 'contest_id': s['contest_id'],
            'contest_title': s['contest_title'], 'assignment_id': s['assignment_id'],
            'user': {'id': s['user_id'], 'display_name': s['display_name'], 'username': s['username']},
            'detail': detail,
            'score_mode': 'blanks' if s['blank_response'] else 'tests',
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
        conn.execute('BEGIN IMMEDIATE')
        submission = db.one(conn.execute('SELECT status,problem_id,max_score FROM submissions WHERE id=?', (sid,)))
        need(submission, '记录不存在', 404)
        need(submission['status'] != 'VOID', '作废的提交不能重新评测', 409)
        problem = db.one(conn.execute('SELECT id,score_mode,case_points,blank_keys FROM problems WHERE id=?',
                                      (submission['problem_id'],)))
        max_score = scoring.points_text(sum(_problem_weights(conn, problem))) if problem else submission['max_score']
        conn.execute("UPDATE submissions SET status='PD',score=0,score_exact='',max_score=?,detail='[]',message='' "
                     'WHERE id=?', (max_score, sid))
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


@route('GET', r'/api/contests', auth='user')
def api_contests(req):
    with db.get_conn() as conn:
        cs = db.rows(conn.execute('SELECT * FROM contests ORDER BY start_at DESC'))
        if not (req.user and req.user['role'] == 'admin'):
            cs = [c for c in cs if c['visible']]
        return [contest_brief(conn, c, req.user) for c in cs]


_CONTEST_UNSCORED = {'PD', 'JD', 'VOID'}
_CONTEST_RULES = {
    'acm': 'ACM（通过题数优先，题数相同按罚时排序）',
    'ioi': 'IOI（每题取最高得分，按总分排序）',
    'oi': 'OI（每题取最后一次有效评测的得分，按总分排序，无罚时）',
}


def _contest_result(submission):
    return {'status': submission['status'], 'score': scoring.submission_points(submission),
            'max_score': scoring.parse_points(submission['max_score'])}


def _choose_contest_result(kind, current, submission):
    result = _contest_result(submission)
    if kind == 'oi' or current is None:
        return result
    if (result['score'], result['status'] == 'AC') > (current['score'], current['status'] == 'AC'):
        return result
    return current


@route('GET', r'/api/contests/(\d+)', auth='user')
def api_contest_detail(req):
    cid = int(req.params[0])
    with db.get_conn() as conn:
        c = db.one(conn.execute('SELECT * FROM contests WHERE id=?', (cid,)))
        need(c, '竞赛不存在', 404)
        data = contest_brief(conn, c, req.user)
        try:
            data['start_ts'], data['end_ts'] = (
                datetime.datetime.fromisoformat(c[key]).timestamp() for key in ('start_at', 'end_at'))
        except (TypeError, ValueError, OverflowError, OSError):
            data['start_ts'] = data['end_ts'] = None
        is_admin = req.user and req.user['role'] == 'admin'
        started = c['start_at'] <= db.now_str()
        probs = db.rows(conn.execute(
            'SELECT cp.alias, cp.problem_id, p.id, p.title, p.difficulty, '
            'p.score_mode, p.blank_keys, p.case_points '
            'FROM contest_problems cp JOIN problems p ON p.id=cp.problem_id '
            'WHERE cp.contest_id=? ORDER BY cp.id', (cid,)))
        my_map = {}
        unscored = {}
        if req.user:
            for r in conn.execute(
                    'SELECT problem_id,status,score,score_exact,max_score FROM submissions '
                    'WHERE user_id=? AND contest_id=? ORDER BY id',
                    (req.user['id'], cid)):
                pid = r['problem_id']
                cur = my_map.get(pid)
                if c['kind'] == 'acm':
                    if cur is None or (cur['status'] != 'AC' and r['status'] == 'AC'):
                        my_map[pid] = _contest_result(r)
                elif r['status'] in _CONTEST_UNSCORED:
                    unscored[pid] = _contest_result(r)
                else:
                    my_map[pid] = _choose_contest_result(c['kind'], cur, r)
        show_problems = started or is_admin
        plist = []
        for p in probs:
            result = my_map.get(p['problem_id']) or unscored.get(p['problem_id'])
            my = ({'status': result['status'], 'score': scoring.wire_points(result['score']),
                   'max_score': scoring.wire_points(result['max_score'])} if result else None)
            item = {'alias': p['alias'], 'problem_id': p['problem_id'],
                    'difficulty': p['difficulty'],
                    'title': p['title'] if show_problems else '？？？', 'my': my}
            if show_problems and c['kind'] != 'acm':
                item['max_score'] = scoring.wire_points(_problem_max_points(conn, p))
            plist.append(item)
        data['problems'] = plist
        data['started'] = started
        data['standings'] = compute_standings(conn, c, is_admin=is_admin) if started else []
        return data


def compute_standings(conn, c, *, is_admin=False):
    cps = db.rows(conn.execute(
        'SELECT alias, problem_id FROM contest_problems WHERE contest_id=? ORDER BY id', (c['id'],)))
    if not cps:
        return []
    alias_of = {p['problem_id']: p['alias'] for p in cps}
    subs = db.rows(conn.execute(
        f'SELECT s.*, {_visible_name(is_admin)} AS display_name, {_visible_login_id(is_admin)} AS username '
        'FROM submissions s JOIN users u ON u.id=s.user_id '
        "WHERE s.contest_id=? AND s.status NOT IN ('PD','JD','VOID') ORDER BY s.id", (c['id'],)))
    kind = c['kind']
    start_ts = _ts(c['start_at']) if kind == 'acm' else None
    board = {}
    for s in subs:
        pid = s['problem_id']
        if kind != 'acm' and pid not in alias_of:
            continue
        uid = s['user_id']
        b = board.setdefault(uid, {'user': {'id': uid, 'display_name': s['display_name'],
                                            'username': s['username']},
                                   'solved': 0, 'penalty': 0, 'score': 0,
                                   'attempts': {}, 'ac': set(), 'best': {}})
        if kind == 'acm':
            if pid in b['ac']:
                continue
            if s['status'] == 'AC':
                b['ac'].add(pid)
                b['solved'] += 1
                mins = max(0, int((_ts(s['created_at']) - start_ts) / 60))
                b['penalty'] += mins + 20 * b['attempts'].get(pid, 0)
            else:
                b['attempts'][pid] = b['attempts'].get(pid, 0) + 1
        else:
            b['best'][pid] = _choose_contest_result(kind, b['best'].get(pid), s)
            if s['status'] == 'AC':
                b['ac'].add(pid)
    out = []
    for b in board.values():
        if kind == 'acm':
            b['score'] = b['solved']
            b['problems'] = {alias: {
                'status': 'AC' if pid in b['ac'] else ('WA' if b['attempts'].get(pid) else ''),
            } for pid, alias in alias_of.items()}
        else:
            b['score'] = sum(result['score'] for result in b['best'].values())
            accepted = ({pid for pid, result in b['best'].items() if result['status'] == 'AC'}
                        if kind == 'oi' else b['ac'])
            b['solved'] = len(accepted)
            b['problems'] = {}
            for pid, alias in alias_of.items():
                result = b['best'].get(pid)
                b['problems'][alias] = {
                    'status': scoring.wire_points(result['score']) if result else 0,
                    'verdict': result['status'] if result else '',
                    'accepted': pid in accepted,
                }
        del b['attempts'], b['ac'], b['best']
        out.append(b)
    if kind == 'acm':
        out.sort(key=lambda x: (-x['solved'], x['penalty'], x['user']['id']))
    else:
        out.sort(key=lambda x: (-x['score'], x['user']['id']))
    for i, b in enumerate(out):
        b['rank'] = i + 1
        b['score'] = scoring.wire_points(b['score'])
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
    try:
        start_ts, end_ts = (datetime.datetime.fromisoformat(a[key]).timestamp() for key in ('start_at', 'end_at'))
    except (TypeError, ValueError, OverflowError, OSError):
        start_ts = end_ts = None
    solved = 0
    if user:
        solved = db.one(conn.execute(
            "SELECT COUNT(DISTINCT problem_id) c FROM submissions WHERE user_id=? AND status='AC' "
            'AND problem_id IN (%s)' % (','.join('?' * len(pids)) or '0'),
            [user['id']] + pids))['c']
    cids, cnames, everyone = assignment_audience(conn, a)
    return {'id': a['id'], 'title': a['title'], 'description': a['description'],
            'start_at': a['start_at'], 'end_at': a['end_at'], 'reward': a['reward'],
            'start_ts': start_ts, 'end_ts': end_ts,
            'status': st, 'problem_count': len(pids), 'solved': solved,
            'class_ids': cids, 'class_names': cnames,
            'audience': '全体学生' if everyone else '、'.join(cnames) or '（班级已删除）',
            'visible': a['visible'], 'done': bool(pids) and solved >= len(pids)}


@route('GET', r'/api/assignments', auth='user')
def api_assignments(req):
    with db.get_conn() as conn:
        items = db.rows(conn.execute('SELECT * FROM assignments ORDER BY end_at DESC'))
        items = [a for a in items if can_see_assignment(conn, a, req.user)]
        return [assignment_brief(conn, a, req.user) for a in items]


@route('GET', r'/api/assignments/(\d+)', auth='user')
def api_assignment_detail(req):
    aid = int(req.params[0])
    with db.get_conn() as conn:
        a = db.one(conn.execute('SELECT * FROM assignments WHERE id=?', (aid,)))
        need(a, '作业不存在', 404)
        is_admin = req.user and req.user['role'] == 'admin'
        need(can_see_assignment(conn, a, req.user), '这份作业没有下发给你的班级', 403)
        data = assignment_brief(conn, a, req.user)
        probs = db.rows(conn.execute(
            'SELECT ap.problem_id, ap.score, p.title, p.difficulty FROM assignment_problems ap '
            'JOIN problems p ON p.id=ap.problem_id WHERE ap.assignment_id=? ORDER BY ap.id', (aid,)))
        mine = {}
        if req.user:
            for r in conn.execute(
                    'SELECT problem_id,status,score,score_exact FROM submissions WHERE user_id=? AND assignment_id=?',
                    (req.user['id'], aid)):
                cur = mine.get(r['problem_id'])
                if cur is None or (cur['status'] != 'AC' and r['status'] == 'AC'):
                    mine[r['problem_id']] = {'status': r['status'], 'score': scoring.wire_points(scoring.submission_points(r))}
        data['problems'] = [dict(p, my=mine.get(p['problem_id'])) for p in probs]
        cids = data['class_ids']
        audience = "u.status='active' AND u.role='user'"
        if cids:
            audience += (' AND u.id IN (SELECT user_id FROM class_members WHERE class_id IN (%s))'
                         % ','.join('?' * len(cids)))
        identity = 'u.uid,u.display_name,u.real_name' if is_admin else 'u.display_name'
        order = 'COALESCE(u.uid,u.username)' if is_admin else 'u.display_name,u.id'
        users = db.rows(conn.execute(f'SELECT u.id,{identity} FROM users u WHERE {audience} ORDER BY {order}', cids))
        cells_by_user = {}
        if probs and users:
            for result in conn.execute(
                    'SELECT s.user_id,s.problem_id FROM assignment_problems ap '
                    'JOIN problems p ON p.id=ap.problem_id '
                    "JOIN submissions s ON s.problem_id=ap.problem_id AND s.status='AC' "
                    'JOIN users u ON u.id=s.user_id '
                    f'WHERE ap.assignment_id=? AND {audience} GROUP BY s.user_id,s.problem_id', [aid] + cids):
                cells_by_user.setdefault(result['user_id'], {})[result['problem_id']] = 'AC'
        data['progress'] = []
        for user in users:
            cells = cells_by_user.get(user.pop('id'), {})
            data['progress'].append({'user': user, 'solved': len(cells), 'total': len(probs), 'cells': cells})
        return data


# =====================================================================
# 班级分组
# =====================================================================
@route('GET', r'/api/classes', auth='user')
def api_classes(req):
    with db.get_conn() as conn:
        items = db.rows(conn.execute('SELECT * FROM classes ORDER BY id'))
        for c in items:
            c['member_count'] = db.one(conn.execute(
                'SELECT COUNT(*) c FROM class_members WHERE class_id=?', (c['id'],)))['c']
        if req.user and req.user['role'] == 'admin':
            return items
        mine = class_ids_of_user(conn, req.user['id']) if req.user else set()
        return [c for c in items if c['id'] in mine]


@route('GET', r'/api/admin/classes/(\d+)', auth='admin')
def api_admin_class_get(req):
    cid = int(req.params[0])
    with db.get_conn() as conn:
        c = db.one(conn.execute('SELECT * FROM classes WHERE id=?', (cid,)))
        need(c, '班级不存在', 404)
        c['members'] = db.rows(conn.execute(
            f'SELECT u.id,{_visible_login_id(True)} AS username,{_visible_name(True)} AS display_name,u.real_name,u.uid,u.status,u.points '
            'FROM class_members m '
            'JOIN users u ON u.id=m.user_id WHERE m.class_id=? ORDER BY username', (cid,)))
        return c


@route('POST', r'/api/admin/classes', auth='admin')
def api_admin_class_create(req):
    name = (req.body.get('name') or '').strip()
    need(1 <= len(name) <= 30, '班级名称需为 1-30 字')
    with db.get_conn() as conn:
        need(not db.one(conn.execute('SELECT id FROM classes WHERE name=?', (name,))), '同名班级已存在')
        cur = conn.execute('INSERT INTO classes(name,description,created_at) VALUES(?,?,?)',
                           (name, (req.body.get('description') or '').strip()[:200], db.now_str()))
        return {'id': cur.lastrowid}


@route('PUT', r'/api/admin/classes/(\d+)', auth='admin')
def api_admin_class_update(req):
    cid = int(req.params[0])
    name = (req.body.get('name') or '').strip()
    need(1 <= len(name) <= 30, '班级名称需为 1-30 字')
    with db.get_conn() as conn:
        need(db.one(conn.execute('SELECT id FROM classes WHERE id=?', (cid,))), '班级不存在', 404)
        dup = db.one(conn.execute('SELECT id FROM classes WHERE name=? AND id<>?', (name, cid)))
        need(not dup, '同名班级已存在')
        conn.execute('UPDATE classes SET name=?, description=? WHERE id=?',
                     (name, (req.body.get('description') or '').strip()[:200], cid))
        return {'ok': True}


@route('DELETE', r'/api/admin/classes/(\d+)', auth='admin')
def api_admin_class_delete(req):
    cid = int(req.params[0])
    with db.get_conn() as conn:
        conn.execute('DELETE FROM class_members WHERE class_id=?', (cid,))
        conn.execute('DELETE FROM classes WHERE id=?', (cid,))
        # 作业里引用的这个班一并摘掉
        for a in db.rows(conn.execute('SELECT id,class_ids FROM assignments')):
            ids = [int(x) for x in jl(a['class_ids'], []) if str(x).isdigit()]
            if cid in ids:
                conn.execute('UPDATE assignments SET class_ids=? WHERE id=?',
                             (json.dumps([i for i in ids if i != cid]), a['id']))
        return {'ok': True}


@route('POST', r'/api/admin/classes/(\d+)/members', auth='admin')
def api_admin_class_members(req):
    cid = int(req.params[0])
    mode = req.body.get('mode') or 'set'
    raw = req.body.get('user_ids') or []
    need(isinstance(raw, list), 'user_ids 需为数组')
    ids = set()
    for x in raw[:2000]:
        try:
            ids.add(int(x))
        except (TypeError, ValueError):
            continue
    with db.get_conn() as conn:
        need(db.one(conn.execute('SELECT id FROM classes WHERE id=?', (cid,))), '班级不存在', 404)
        current = {r['user_id'] for r in conn.execute(
            'SELECT user_id FROM class_members WHERE class_id=?', (cid,))}
        if mode == 'add':
            target = current | ids
        elif mode == 'remove':
            target = current - ids
        else:
            target = ids
        if target:
            marks = ','.join('?' * len(target))
            valid = {r['id'] for r in conn.execute(
                "SELECT id FROM users WHERE role='user' AND id IN (%s)" % marks, list(target))}
        else:
            valid = set()
        conn.execute('DELETE FROM class_members WHERE class_id=?', (cid,))
        for uid in valid:
            conn.execute('INSERT INTO class_members(class_id,user_id,created_at) VALUES(?,?,?)',
                         (cid, uid, db.now_str()))
        return {'count': len(valid), 'added': len(valid - current), 'removed': len(current - valid)}


# =====================================================================
# 讨论区 / 题解
# =====================================================================
POST_SELECT = (
    'SELECT p.*, {login_id} AS username, {name} AS display_name, u.role, pr.title AS problem_title, pr.difficulty, '
    '(SELECT COUNT(*) FROM posts r WHERE r.reply_to=p.id) reply_count, '
    '(SELECT COUNT(*) FROM post_likes l WHERE l.post_id=p.id) like_count '
    'FROM posts p JOIN users u ON u.id=p.user_id '
    'LEFT JOIN problems pr ON pr.id=p.problem_id ')


def _excerpt(text, n=260):
    """列表摘要：去掉 Markdown 记号与代码块，避免卡片里出现一堆反引号。"""
    t = re.sub(r'```[\s\S]*?```', ' ', text or '')
    t = re.sub(r'`([^`]*)`', r'\1', t)
    t = re.sub(r'!\[[^\]]*\]\([^)]*\)', ' ', t)
    t = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', t)
    t = re.sub(r'[*_>#~]', '', t)
    t = re.sub(r'\$([^$]*)\$', r'\1', t)
    t = re.sub(r'\s+', ' ', t).strip()
    return (t[:n] + '…') if len(t) > n else t


def post_item(r, my_like=False, full=False):
    d = {
        'id': r['id'], 'problem_id': r['problem_id'], 'problem_title': r.get('problem_title') or '',
        'difficulty': r.get('difficulty') or '', 'kind': r['kind'], 'title': r['title'],
        'reply_to': r['reply_to'], 'pinned': r['pinned'], 'likes': r['like_count'],
        'my_like': bool(my_like), 'reply_count': r['reply_count'],
        'created_at': r['created_at'], 'updated_at': r.get('updated_at'),
        'user': {'id': r['user_id'], 'display_name': r['display_name'],
                 'username': r['username'], 'role': r['role']},
    }
    if full:
        d['content'] = r['content']
    else:
        d['excerpt'] = _excerpt(r['content'])
    return d


def liked_set(conn, ids, uid):
    if not uid or not ids:
        return set()
    marks = ','.join('?' * len(ids))
    return {r['post_id'] for r in conn.execute(
        'SELECT post_id FROM post_likes WHERE user_id=? AND post_id IN (%s)' % marks,
        [uid] + list(ids))}


@route('GET', r'/api/posts', auth='user')
def api_posts(req):
    q = req.query
    page, size = pagination(q, 60)
    where, params = ['p.reply_to=0'], []
    pid_filter = 0
    if q.get('problem_id'):
        pid_filter = int(q['problem_id'])
        where.append('p.problem_id=?')
        params.append(pid_filter)
    if q.get('kind') in ('solution', 'comment'):
        where.append('p.kind=?')
        params.append(q['kind'])
    kw = (q.get('keyword') or '').strip()
    if kw:
        where.append('(p.title LIKE ? OR p.content LIKE ?)')
        params += ['%' + kw + '%'] * 2
    if q.get('user_id'):
        where.append('p.user_id=?')
        params.append(int(q['user_id']))
    sql_where = 'WHERE ' + ' AND '.join(where)
    with db.get_conn() as conn:
        check_discussion_access(conn, pid_filter, req.user)
        access, access_params = '', []
        if req.user['role'] != 'admin':
            access = (" AND (p.problem_id=0 OR (EXISTS (SELECT 1 FROM submissions s "
                      "WHERE s.problem_id=p.problem_id AND s.user_id=? AND s.status='AC') "
                      "AND EXISTS (SELECT 1 FROM problems pr WHERE pr.id=p.problem_id AND pr.visible=1 "
                      "AND (pr.contest_only=0 OR EXISTS (SELECT 1 FROM contest_problems cp "
                      "JOIN contests c ON c.id=cp.contest_id WHERE cp.problem_id=pr.id AND c.start_at<=?)))))")
            access_params = [req.user['id'], db.now_str()]
        sql_where += access
        params += access_params
        total = db.one(conn.execute('SELECT COUNT(*) c FROM posts p ' + sql_where, params))['c']
        is_admin = req.user['role'] == 'admin'
        items = db.rows(conn.execute(
            POST_SELECT.format(name=_visible_name(is_admin), login_id=_visible_login_id(is_admin)) + sql_where
            + ' ORDER BY p.pinned DESC, p.id DESC LIMIT ? OFFSET ?',
            params + [size, (page - 1) * size]))
        likes = liked_set(conn, [r['id'] for r in items], req.user['id'] if req.user else 0)
        stats = {
            'total': db.one(conn.execute('SELECT COUNT(*) c FROM posts p WHERE p.reply_to=0' + access,
                                         access_params))['c'],
            'solutions': db.one(conn.execute(
                "SELECT COUNT(*) c FROM posts p WHERE p.reply_to=0 AND p.kind='solution'" + access,
                access_params))['c'],
            'today': db.one(conn.execute(
                'SELECT COUNT(*) c FROM posts p WHERE p.created_at >= ?' + access,
                [db.now_str(time.time() - 86400)] + access_params))['c'],
        }
        return {'total': total, 'page': page, 'page_size': size, 'stats': stats,
                'items': [post_item(r, r['id'] in likes) for r in items]}


@route('GET', r'/api/posts/(\d+)', auth='user')
def api_post_detail(req):
    pid = int(req.params[0])
    is_admin = req.user['role'] == 'admin'
    select = POST_SELECT.format(name=_visible_name(is_admin), login_id=_visible_login_id(is_admin))
    with db.get_conn() as conn:
        r = db.one(conn.execute(select + 'WHERE p.id=?', (pid,)))
        need(r, '帖子不存在', 404)
        check_discussion_access(conn, r['problem_id'], req.user)
        likes = liked_set(conn, [pid], req.user['id'] if req.user else 0)
        data = post_item(r, pid in likes, full=True)
        replies = db.rows(conn.execute(
            select + 'WHERE p.reply_to=? ORDER BY p.id ASC', (pid,)))
        rlikes = liked_set(conn, [x['id'] for x in replies], req.user['id'] if req.user else 0)
        data['replies'] = [post_item(x, x['id'] in rlikes, full=True) for x in replies]
        if data['problem_id']:
            p = db.one(conn.execute('SELECT id,title,difficulty,visible,contest_only FROM problems WHERE id=?',
                                    (data['problem_id'],)))
            data['problem'] = {'id': p['id'], 'title': p['title'], 'difficulty': p['difficulty']} if p else None
        return data


@route('POST', r'/api/posts', auth='user')
def api_post_create(req):
    b = req.body
    kind = 'solution' if b.get('kind') == 'solution' else 'comment'
    title = (b.get('title') or '').strip()[:80]
    content = (b.get('content') or '').strip()
    need(2 <= len(content) <= 20000, '内容长度需为 2-20000 字')
    try:
        pid = int(b.get('problem_id') or 0)
        reply_to = int(b.get('reply_to') or 0)
    except (TypeError, ValueError):
        raise ApiError('参数不正确')
    with db.get_conn() as conn:
        if reply_to:
            parent = db.one(conn.execute('SELECT * FROM posts WHERE id=?', (reply_to,)))
            need(parent, '要回复的帖子不存在', 404)
            need(not parent['reply_to'], '只能回复主帖')
            pid = parent['problem_id']
            kind, title = 'comment', ''
        if pid:
            check_discussion_access(conn, pid, req.user)
        else:
            need(kind != 'solution', '题解必须挂在具体题目下')
        if kind == 'solution' and not title:
            title = (content.split('\n')[0] or '题解')[:40]
        cur = conn.execute(
            'INSERT INTO posts(problem_id,user_id,kind,title,content,reply_to,pinned,likes,created_at) '
            'VALUES(?,?,?,?,?,?,0,0,?)',
            (pid, req.user['id'], kind, title, content, reply_to, db.now_str()))
        return {'id': cur.lastrowid, 'reply_to': reply_to}


@route('DELETE', r'/api/posts/(\d+)', auth='user')
def api_post_delete(req):
    pid = int(req.params[0])
    with db.get_conn() as conn:
        r = db.one(conn.execute('SELECT * FROM posts WHERE id=?', (pid,)))
        need(r, '帖子不存在', 404)
        check_discussion_access(conn, r['problem_id'], req.user)
        need(r['user_id'] == req.user['id'] or req.user['role'] == 'admin', '只能删除自己发的帖子', 403)
        if r['reply_to'] == 0:
            kids = [x['id'] for x in conn.execute('SELECT id FROM posts WHERE reply_to=?', (pid,))]
            for kid in kids:
                conn.execute('DELETE FROM post_likes WHERE post_id=?', (kid,))
            conn.execute('DELETE FROM posts WHERE reply_to=?', (pid,))
        conn.execute('DELETE FROM post_likes WHERE post_id=?', (pid,))
        conn.execute('DELETE FROM posts WHERE id=?', (pid,))
        return {'ok': True}


@route('POST', r'/api/posts/(\d+)/like', auth='user')
def api_post_like(req):
    pid = int(req.params[0])
    with db.get_conn() as conn:
        post = db.one(conn.execute('SELECT problem_id FROM posts WHERE id=?', (pid,)))
        need(post, '帖子不存在', 404)
        check_discussion_access(conn, post['problem_id'], req.user)
        hit = db.one(conn.execute('SELECT id FROM post_likes WHERE post_id=? AND user_id=?',
                                  (pid, req.user['id'])))
        if hit:
            conn.execute('DELETE FROM post_likes WHERE id=?', (hit['id'],))
            liked = False
        else:
            conn.execute('INSERT INTO post_likes(post_id,user_id,created_at) VALUES(?,?,?)',
                         (pid, req.user['id'], db.now_str()))
            liked = True
        cnt = db.one(conn.execute('SELECT COUNT(*) c FROM post_likes WHERE post_id=?', (pid,)))['c']
        conn.execute('UPDATE posts SET likes=? WHERE id=?', (cnt, pid))
        return {'liked': liked, 'likes': cnt}


@route('POST', r'/api/admin/posts/(\d+)/pin', auth='admin')
def api_admin_post_pin(req):
    pid = int(req.params[0])
    with db.get_conn() as conn:
        r = db.one(conn.execute('SELECT id,pinned FROM posts WHERE id=?', (pid,)))
        need(r, '帖子不存在', 404)
        pin = 0 if r['pinned'] else 1
        conn.execute('UPDATE posts SET pinned=? WHERE id=?', (pin, pid))
        return {'pinned': pin}


# =====================================================================
# 资料
# =====================================================================
@route('GET', r'/api/resources', auth='user')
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
            f"SELECT r.*, {_visible_name(req.user['role'] == 'admin')} AS uploader "
            'FROM resources r LEFT JOIN users u ON u.id=r.uploader_id '
            + sql_where + ' ORDER BY r.id DESC', params))
        cats = [r['category'] for r in conn.execute('SELECT DISTINCT category FROM resources ORDER BY category')]
        return {'items': items, 'categories': cats}


@route('GET', r'/api/resources/(\d+)/download', auth='user')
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
def _point_amount(value, label, *, maximum=2**53 - 1):
    message = f'{label}须为 0 到 {maximum} 之间的整数'
    if isinstance(value, str) and re.fullmatch(r'[0-9]+', value.strip()):
        try:
            value = int(value)
        except ValueError:
            raise ApiError(message) from None
    need(type(value) is int and 0 <= value <= maximum, message)
    return value


@route('GET', r'/api/points/log', auth='user')
def api_points_log(req):
    q = req.query
    page, size = pagination(q, 100)
    uid = int(q['user_id']) if q.get('user_id') else (req.user['id'] if req.user else 0)
    need(uid, '请先登录', 401)
    with db.get_conn() as conn:
        target = db.one(conn.execute('SELECT role FROM users WHERE id=?', (uid,)))
        need(not target or target['role'] != 'admin', '积分明细仅适用于学生账号', 403)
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


@route('GET', r'/api/points/rank', auth='user')
def api_points_rank(req):
    is_admin = req.user['role'] == 'admin'
    with db.get_conn() as conn:
        items = db.rows(conn.execute(
            f"SELECT u.id,{_visible_name(is_admin)} AS display_name,{_visible_login_id(is_admin)} AS username,u.points, "
            "(SELECT COUNT(DISTINCT problem_id) FROM submissions s WHERE s.user_id=u.id AND s.status='AC') solved "
            "FROM users u WHERE u.status='active' AND u.role<>'admin' ORDER BY u.points DESC, u.id ASC LIMIT 50"))
        for i, it in enumerate(items):
            it['rank'] = i + 1
            it['level'] = db.level_of(it['points'])
        return items


# =====================================================================
# 积分商城
# =====================================================================
@route('GET', r'/api/mall', auth='user')
def api_mall(req):
    need(req.user['role'] == 'user', '积分商城仅供学生兑换', 403)
    with db.get_conn() as conn:
        return db.rows(conn.execute('SELECT * FROM mall_items WHERE visible=1 ORDER BY sort ASC, id ASC'))


@route('POST', r'/api/mall/(\d+)/redeem', auth='user')
def api_mall_redeem(req):
    need(req.user['role'] == 'user', '积分商城仅供学生兑换', 403)
    iid = int(req.params[0])
    count = max(1, int(req.body.get('count') or 1))
    note = (req.body.get('note') or '').strip()[:200]
    with db.get_conn() as conn:
        conn.execute('BEGIN IMMEDIATE')
        u = db.one(conn.execute('SELECT id,role,points FROM users WHERE id=?', (req.user['id'],)))
        need(u and u['role'] == 'user', '积分商城仅供学生兑换', 403)
        it = db.one(conn.execute('SELECT * FROM mall_items WHERE id=?', (iid,)))
        need(it and it['visible'], '商品不存在', 404)
        need(it['stock'] != 0, '该商品已兑完')
        need(it['stock'] < 0 or it['stock'] >= count, '库存不足')
        cost = it['cost'] * count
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


@route('GET', r'/api/redemptions', auth='user')
def api_redemptions(req):
    with db.get_conn() as conn:
        if req.user and req.user['role'] == 'admin' and req.query.get('all') == '1':
            items = db.rows(conn.execute(
                f'SELECT r.*, {_visible_name(True)} AS display_name, {_visible_login_id(True)} AS username '
                'FROM redemptions r JOIN users u ON u.id=r.user_id '
                'ORDER BY (r.status=\'pending\') DESC, r.id DESC LIMIT 300'))
        else:
            need(req.user['role'] == 'user', '个人兑换记录仅适用于学生账号', 403)
            items = db.rows(conn.execute(
                f'SELECT r.*, u.display_name, {_visible_login_id(True)} AS username FROM redemptions r JOIN users u ON u.id=r.user_id '
                'WHERE r.user_id=? ORDER BY r.id DESC', (req.user['id'],)))
        return items


@route('POST', r'/api/redemptions/(\d+)/handle', auth='admin')
def api_redeem_handle(req):
    rid = int(req.params[0])
    action = req.body.get('action') or ''
    note = (req.body.get('note') or '').strip()[:200]
    need(action in ('approved', 'rejected', 'delivered'), '无效的操作')
    with db.get_conn() as conn:
        conn.execute('BEGIN IMMEDIATE')
        r = db.one(conn.execute('SELECT * FROM redemptions WHERE id=?', (rid,)))
        need(r, '记录不存在', 404)
        if action == 'rejected' and r['status'] != 'rejected':
            refunded = db.award_points_once(conn, r['user_id'], 'refund', rid, r['cost'],
                                           '兑换被驳回，退回积分：%s' % r['item_name'])
            if refunded:
                conn.execute('UPDATE mall_items SET stock=stock+? WHERE id=? AND stock>=0',
                             (r['count'], r['item_id']))
        conn.execute('UPDATE redemptions SET status=?, admin_note=?, handled_at=? WHERE id=?',
                     (action, note, db.now_str(), rid))
        return {'ok': True}


# =====================================================================
# 管理端
# =====================================================================
@route('GET', r'/api/admin/overview', auth='admin')
def api_admin_overview(req):
    period = req.query.get('period', '24h')
    start = submission_period_start(period)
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
            'classes': db.one(conn.execute('SELECT COUNT(*) c FROM classes'))['c'],
            'posts': db.one(conn.execute('SELECT COUNT(*) c FROM posts WHERE reply_to=0'))['c'],
            'pending_redemptions': db.one(conn.execute(
                "SELECT COUNT(*) c FROM redemptions WHERE status='pending'"))['c'],
        }
        by_status = db.rows(conn.execute(
            'SELECT status, COUNT(*) c FROM submissions WHERE created_at >= ? '
            'GROUP BY status ORDER BY c DESC, status', (start,)))
        adm = db.one(conn.execute("SELECT password FROM users WHERE username='admin'"))
        admin_default = bool(adm) and db.verify_password('admin123', adm['password'])
        return {'stats': s, 'period': period, 'by_status': by_status,
                'admin_default_password': admin_default}


# ---------- 题目
def _admin_case_points(problem, cases, blank_keys):
    stored = jl(problem['case_points'], [])
    count = len(blank_keys) if problem['score_mode'] == 'blanks' else len(cases)
    return {'case_points': [scoring.wire_points(value) for value in scoring.resolve_case_points(stored, count)],
            'case_points_custom': bool(stored)}


@route('GET', r'/api/admin/problems/(\d+)', auth='admin')
def api_admin_problem_get(req):
    pid = int(req.params[0])
    with db.get_conn() as conn:
        p = db.one(conn.execute('SELECT * FROM problems WHERE id=?', (pid,)))
        need(p, '题目不存在', 404)
        p['tags'] = jl(p['tags'], [])
        p['samples'] = jl(p['samples'], [])
        p['blank_keys'] = jl(p['blank_keys'], [])
        p['testcases'] = db.rows(conn.execute(
            'SELECT id,input,output FROM testcases WHERE problem_id=? ORDER BY ordinal,id', (pid,)))
        p.update(_admin_case_points(p, p['testcases'], p['blank_keys']))
        return p


@route('GET', r'/api/admin/problem-tags', auth='admin')
def api_admin_problem_tags(req):
    with db.get_conn() as conn:
        return _problem_tags(conn)


def _tag_fields(body):
    name, category = body.get('name'), body.get('category', '')
    need(isinstance(name, str) and 1 <= len(name.strip()) <= 40, '标签名称须为 1–40 个字符')
    need(isinstance(category, str) and len(category.strip()) <= 40, '分类名称最多 40 个字符')
    category = category.strip()
    return name.strip(), '' if category == '未分类' else category


@route('POST', r'/api/admin/problem-tags', auth='admin')
def api_admin_problem_tag_create(req):
    name, category = _tag_fields(req.body)
    with db.get_conn() as conn:
        cur = conn.execute('INSERT INTO problem_tags(name,category) VALUES(?,?) ON CONFLICT(name) DO NOTHING',
                           (name, category))
        need(cur.rowcount, '标签名称已存在', 409)
        return {'id': cur.lastrowid}


@route('PUT', r'/api/admin/problem-tags/(\d+)', auth='admin')
@route('DELETE', r'/api/admin/problem-tags/(\d+)', auth='admin')
def api_admin_problem_tag_change(req):
    tag_id = int(req.params[0])
    with db.get_conn() as conn:
        conn.execute('BEGIN IMMEDIATE')
        current = db.one(conn.execute('SELECT name FROM problem_tags WHERE id=?', (tag_id,)))
        need(current, '标签不存在', 404)
        old_name = current['name']
        if req.method == 'DELETE':
            conn.execute('DELETE FROM problem_tags WHERE id=?', (tag_id,))
            new_name = None
        else:
            new_name, category = _tag_fields(req.body)
            duplicate = conn.execute('SELECT id FROM problem_tags WHERE name=? AND id<>?', (new_name, tag_id))
            need(not duplicate.fetchone(), '标签名称已存在', 409)
            conn.execute('UPDATE problem_tags SET name=?,category=? WHERE id=?', (new_name, category, tag_id))
        if new_name != old_name:
            problems = db.rows(conn.execute('SELECT id,tags FROM problems p WHERE ' + PROBLEM_TAG_MATCH, (old_name,)))
            for p in problems:
                names = (new_name if tag == old_name else tag for tag in jl(p['tags'], []))
                tags = list(dict.fromkeys(tag for tag in names if isinstance(tag, str)))
                conn.execute('UPDATE problems SET tags=? WHERE id=?', (json.dumps(tags, ensure_ascii=False), p['id']))
        return {'ok': True}


def _problem_payload(body):
    try:
        return problem_import.problem_payload(body)
    except problem_import.ImportProblem as exc:
        raise ApiError(str(exc)) from None


def _verify_problem_tests(metadata, cases):
    if cases and metadata['score_mode'] == 'tests':
        try:
            problem_import.verify_reference(
                metadata['reference_code'], cases, metadata['time_limit'], metadata['memory_limit'],
                samples=jl(metadata['samples'], []), python=judge_interpreter())
        except problem_import.ImportProblem as exc:
            raise ApiError(str(exc)) from None


def _insert_problem(conn, d, tcs, user_id):
    cur = conn.execute(
        'INSERT INTO problems(title,difficulty,tags,description,input_desc,output_desc,samples,hint,'
        'source,time_limit,memory_limit,visible,contest_only,code_template,score_mode,blank_keys,case_points,'
        'reference_code,created_by,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
        (d['title'], d['difficulty'], d['tags'], d['description'], d['input_desc'],
         d['output_desc'], d['samples'], d['hint'], d['source'], d['time_limit'],
         d['memory_limit'], d['visible'], d['contest_only'], d['code_template'],
         d['score_mode'], d['blank_keys'], d['case_points'], d['reference_code'], user_id, db.now_str()))
    pid = cur.lastrowid
    db.register_problem_tags(conn, jl(d['tags'], []))
    conn.executemany('INSERT INTO testcases(problem_id,input,output,ordinal) VALUES(?,?,?,?)',
                     ((pid, t['input'], t['output'], i) for i, t in enumerate(tcs)))
    return pid


@route('POST', r'/api/admin/problems', auth='admin')
def api_admin_problem_create(req):
    d, tcs = _problem_payload(req.body)
    _verify_problem_tests(d, tcs)
    with db.get_conn() as conn:
        return {'id': _insert_problem(conn, d, tcs, req.user['id']),
                **_admin_case_points(d, tcs, jl(d['blank_keys'], []))}


def _problem_edit_snapshot(conn, pid):
    problem = db.one(conn.execute('SELECT * FROM problems WHERE id=?', (pid,)))
    need(problem, '题目不存在', 404)
    cases = db.rows(conn.execute('SELECT input,output FROM testcases WHERE problem_id=? ORDER BY ordinal,id', (pid,)))
    return problem, cases


@route('PUT', r'/api/admin/problems/(\d+)', auth='admin')
def api_admin_problem_update(req):
    pid = int(req.params[0])
    with db.get_conn() as conn:
        conn.execute('BEGIN')
        current, old_cases = _problem_edit_snapshot(conn, pid)
    payload = {**current, 'blank_keys': jl(current['blank_keys'], []), 'case_points': [],
               'samples': jl(current['samples'], []), 'tags': jl(current['tags'], []),
               'testcases': old_cases, **req.body}
    if 'case_points' not in req.body and payload['score_mode'] == current['score_mode']:
        stored = jl(current['case_points'], [])
        items = payload['blank_keys'] if payload['score_mode'] == 'blanks' else payload['testcases']
        if isinstance(stored, list) and isinstance(items, list) and len(stored) == len(items):
            payload['case_points'] = stored
    d, tcs = _problem_payload(payload)
    changed_tests = tcs != old_cases
    changed_reference = d['reference_code'] != current['reference_code']
    changed_limits_or_samples = any(d[key] != current[key] for key in ('time_limit', 'memory_limit', 'samples'))
    if (changed_tests or changed_reference or current['score_mode'] != d['score_mode']
            or (d['reference_code'] and changed_limits_or_samples)):
        _verify_problem_tests(d, tcs)
    with db.get_conn() as conn:
        conn.execute('BEGIN IMMEDIATE')
        need(_problem_edit_snapshot(conn, pid) == (current, old_cases), '验题期间题目已被修改，请刷新后重试', 409)
        conn.execute(
            'UPDATE problems SET title=?,difficulty=?,tags=?,description=?,input_desc=?,output_desc=?,'
            'samples=?,hint=?,source=?,time_limit=?,memory_limit=?,visible=?,contest_only=?,'
            'code_template=?,score_mode=?,blank_keys=?,case_points=?,reference_code=? WHERE id=?',
            (d['title'], d['difficulty'], d['tags'], d['description'], d['input_desc'],
             d['output_desc'], d['samples'], d['hint'], d['source'], d['time_limit'],
             d['memory_limit'], d['visible'], d['contest_only'],
             d['code_template'], d['score_mode'], d['blank_keys'], d['case_points'], d['reference_code'], pid))
        db.register_problem_tags(conn, jl(d['tags'], []))
        if changed_tests:
            conn.execute('DELETE FROM testcases WHERE problem_id=?', (pid,))
            for i, t in enumerate(tcs):
                conn.execute('INSERT INTO testcases(problem_id,input,output,ordinal) VALUES(?,?,?,?)',
                             (pid, t['input'], t['output'], i))
        return {'id': pid, **_admin_case_points(d, tcs, jl(d['blank_keys'], []))}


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
    where, params = [], []
    if kw:
        where.append('(COALESCE(uid, username) LIKE ? OR display_name LIKE ? OR real_name LIKE ?)')
        params += ['%' + kw + '%'] * 3
    class_id = req.query.get('class_id')
    if class_id:
        try:
            cid = int(class_id)
        except ValueError:
            cid = 0
        if cid:
            where.append('id IN (SELECT user_id FROM class_members WHERE class_id=?)')
            params.append(cid)
    sql_where = ('WHERE ' + ' AND '.join(where)) if where else ''
    with db.get_conn() as conn:
        names = class_name_map(conn)
        member_of = {}
        for r in conn.execute('SELECT user_id, class_id FROM class_members'):
            member_of.setdefault(r['user_id'], []).append(names.get(r['class_id'], ''))
        items = db.rows(conn.execute('SELECT * FROM users ' + sql_where +
                                     " ORDER BY (status='pending') DESC, id ASC", params))
        solved_map = {r['user_id']: r['c'] for r in conn.execute(
            "SELECT user_id, COUNT(DISTINCT problem_id) c FROM submissions "
            "WHERE status='AC' GROUP BY user_id")}
        out = []
        for u in items:
            d = dict(public_user(u), solved=solved_map.get(u['id'], 0))
            d['classes'] = [n for n in member_of.get(u['id'], []) if n]
            out.append(d)
        return out


def delete_users(conn, ids, actor_id=None):
    """批量删除用户并清理其关联数据（管理员账号永不被删）。返回实际删除数。"""
    ids = [i for i in ids if i and i != actor_id]
    if not ids:
        return 0
    marks = ','.join('?' * len(ids))
    targets = [r['id'] for r in conn.execute(
        "SELECT id FROM users WHERE id IN (%s) AND role<>'admin'" % marks, ids)]
    if not targets:
        return 0
    marks = ','.join('?' * len(targets))
    conn.execute('DELETE FROM post_likes WHERE user_id IN (%s)' % marks, targets)
    conn.execute('DELETE FROM post_likes WHERE post_id IN '
                 '(SELECT id FROM posts WHERE user_id IN (%s))' % marks, targets)
    conn.execute('DELETE FROM posts WHERE user_id IN (%s)' % marks, targets)
    conn.execute('DELETE FROM class_members WHERE user_id IN (%s)' % marks, targets)
    conn.execute('DELETE FROM contest_users WHERE user_id IN (%s)' % marks, targets)
    conn.execute('DELETE FROM submissions WHERE user_id IN (%s)' % marks, targets)
    conn.execute('DELETE FROM points_log WHERE user_id IN (%s)' % marks, targets)
    conn.execute('DELETE FROM redemptions WHERE user_id IN (%s)' % marks, targets)
    conn.execute('DELETE FROM sessions WHERE user_id IN (%s)' % marks, targets)
    conn.execute('DELETE FROM users WHERE id IN (%s)' % marks, targets)
    return len(targets)


@route('POST', r'/api/admin/users/bulk', auth='admin')
def api_admin_users_bulk(req):
    action = req.body.get('action') or ''
    raw = req.body.get('ids') or []
    need(isinstance(raw, list), 'ids 需为数组')
    ids = []
    for x in raw[:2000]:
        try:
            ids.append(int(x))
        except (TypeError, ValueError):
            continue
    need(ids, '请先选择用户')
    if action == 'delete':
        with db.get_conn() as conn:
            n = delete_users(conn, ids, req.user['id'])
        return {'affected': n, 'message': '已删除 %d 个账号（管理员与当前账号已自动跳过）' % n}
    if action in ('reset_password', 'ban', 'unban', 'approve'):
        with db.get_conn() as conn:
            marks = ','.join('?' * len(ids))
            if action == 'reset_password':
                pw = req.body.get('password') or '123456'
                need(len(pw) >= 6, '密码至少 6 位')
                hashed = db.hash_password(pw)
                cur = conn.execute(
                    "UPDATE users SET password=? WHERE id IN (%s) AND role<>'admin'" % marks, [hashed] + ids)
                conn.execute('DELETE FROM sessions WHERE user_id IN (%s)' % marks, ids)
                return {'affected': cur.rowcount,
                        'message': '已重置 %d 个账号的密码为 %s' % (cur.rowcount, pw)}
            if action == 'ban':
                cur = conn.execute(
                    "UPDATE users SET status='banned' WHERE id IN (%s) AND role<>'admin' AND id<>?" % marks,
                    ids + [req.user['id']])
                conn.execute('DELETE FROM sessions WHERE user_id IN (%s)' % marks, ids)
                return {'affected': cur.rowcount, 'message': '已封禁 %d 个账号' % cur.rowcount}
            if action == 'unban':
                cur = conn.execute(
                    "UPDATE users SET status='active' WHERE id IN (%s) AND role<>'admin'" % marks, ids)
                return {'affected': cur.rowcount, 'message': '已启用 %d 个账号' % cur.rowcount}
            if action == 'approve':
                cur = conn.execute(
                    "UPDATE users SET status='active' WHERE id IN (%s) AND status='pending'" % marks, ids)
                return {'affected': cur.rowcount, 'message': '已通过 %d 个注册申请' % cur.rowcount}
    raise ApiError('未知的批量操作')


@route('POST', r'/api/admin/users/(\d+)', auth='admin')
def api_admin_user_action(req):
    uid = int(req.params[0])
    action = req.body.get('action')
    with db.get_conn() as conn:
        if action in ('set_uid', 'adjust_points'):
            conn.execute('BEGIN IMMEDIATE')
        u = db.one(conn.execute('SELECT * FROM users WHERE id=?', (uid,)))
        need(u, '用户不存在', 404)
        if action == 'approve':
            conn.execute("UPDATE users SET status='active' WHERE id=?", (uid,))
        elif action == 'reject':
            need(u['role'] != 'admin', '不能删除管理员')
            delete_users(conn, [uid])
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
        elif action == 'set_uid':
            new_uid = _student_uid(req.body.get('uid'))
            need(u['role'] == 'user' and u['uid'] in (None, new_uid), '只能为尚未分配 UID 的学生补录')
            existing = _login_user(conn, new_uid)
            need(not existing or existing['id'] == uid, '该 UID 已被占用')
            name = req.body.get('real_name', '')
            need(isinstance(name, str) and len(name.strip()) <= 20, '真实姓名最多 20 字')
            if not u['real_name']:
                need(name.strip(), '请为旧账号补录真实姓名')
                conn.execute('UPDATE users SET uid=?,real_name=?,name_locked=1 WHERE id=?', (new_uid, name.strip(), uid))
            else:
                conn.execute('UPDATE users SET uid=? WHERE id=?', (new_uid, uid))
        elif action == 'reset_password':
            pw = req.body.get('password') or '123456'
            need(len(pw) >= 6, '密码至少 6 位')
            conn.execute('UPDATE users SET password=? WHERE id=?', (db.hash_password(pw), uid))
            conn.execute('DELETE FROM sessions WHERE user_id=?', (uid,))
            return {'message': '密码已重置为：' + pw}
        elif action == 'adjust_points':
            need(u['role'] == 'user', '仅可调整学生账号的积分', 403)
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
IMPORT_FIELDS = ('uid', 'name', 'password', 'nickname')
IMPORT_TEMPLATE_COLS = ('UID', '姓名', '密码', '昵称')
_HEADER_LOOKUP = {
    '密码': 'password', '初始密码': 'password', 'password': 'password',
    '姓名': 'name', '学生姓名': 'name', 'name': 'name',
    'uid': 'uid', '学生uid': 'uid', '学号': 'uid', '学生编号': 'uid',
    '昵称': 'nickname', 'nickname': 'nickname',
}


def _map_header(row):
    mapped = {}
    keys = [re.sub(r'[（(].*?[）)]|[\s*＊]', '', str(text or '')).lower() for text in row]
    for i, key in enumerate(keys):
        if key in _HEADER_LOOKUP:
            mapped.setdefault(_HEADER_LOOKUP[key], i)
    return mapped


def _cell(row, idx):
    if idx is None or idx >= len(row):
        return ''
    return str(row[idx]).replace('\u200b', '').replace('\ufeff', '').strip()


def _template_xlsx():
    guide = [
        ['UID', '必填，用于登录。推荐两位年级 + 两位班级 + 两位学号，例如 070305'],
        ['姓名', '必填，最多 20 字。导入后锁定，学生可以修改自己的昵称'],
        ['密码', '新建账号必填，至少 6 位。UID 和密码列已设为文本，可保留前导零'],
        ['昵称', '选填，最多 20 字。留空时按姓名和 UID 生成 12 位字母数字昵称'],
        ['填写位置', '第一个工作表，一行一个账号'],
        ['重复导入', '按 UID 和姓名核对。已有账号可以留空密码。'],
    ]
    return xlsx.build_xlsx([
        {'name': '学生名单', 'rows': [list(IMPORT_TEMPLATE_COLS)], 'widths': [24, 20, 20, 20],
         'text_columns': [1, 3]},
        {'name': '填写说明', 'rows': guide, 'widths': [18, 66]},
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
    return _import_students(req)


@route('POST', r'/api/admin/classes/import', auth='admin')
def api_admin_classes_import(req):
    name = req.body.get('class_name', '')
    need(isinstance(name, str), '班级名称须为文本')
    name = name.strip()
    need(1 <= len(name) <= 30, '班级名称需为 1-30 字')
    return _import_students(req, class_name=name)


def _student_import_rows(req):
    f = req.files.get('file')
    need(f, '请选择账号表格')
    data = f.get('content') or b''
    suffix = PurePosixPath(f['filename']).suffix.lower()
    need(suffix in ('.xlsx', '.csv'), '请选择 .xlsx 或 .csv 文件')
    need(data and len(data) <= 8 * 1024 * 1024, '表格须有内容且不超过 8 MB')
    need(suffix != '.xlsx' or data.startswith(b'PK'), '请选择有效的 .xlsx 文件')
    try:
        rows = xlsx.read_table(data)
    except Exception:
        raise ApiError('无法读取账号表格，请使用下载的模板') from None
    need(rows, '表格里没有读到内容')

    header = {key: index for index, key in enumerate(IMPORT_FIELDS)}
    first = 0
    for i, row in enumerate(rows):
        if not any(_cell(row, j) for j in range(len(row))):
            continue
        mapped = _map_header(row)
        if len(mapped) > 1:
            need('uid' in mapped and 'name' in mapped, '表头须包含 UID 和姓名')
            header, first = mapped, i + 1
        else:
            first = i
        break
    body_rows = rows[first:]
    need(len(body_rows) <= IMPORT_MAX_ROWS, '单次最多导入 %d 行' % IMPORT_MAX_ROWS)
    return header, first, body_rows


def _imported_nickname(name, uid):
    alphabet = '0123456789abcdefghijklmnopqrstuvwxyz'
    digest = hashlib.sha256(f'{name}\0{uid}'.encode('utf-8')).digest()
    value = int.from_bytes(digest, 'big')
    digits = []
    for _ in range(12):
        value, digit = divmod(value, 36)
        digits.append(alphabet[digit])
    return ''.join(reversed(digits))


def _import_student(conn, fields, *, status, hash_cache):
    uid, name, pwd, nickname = fields
    uid = _student_uid(uid)
    need(1 <= len(name) <= 20, '姓名需为 1-20 字')
    existing = _login_user(conn, uid)
    if existing:
        need(existing['role'] == 'user', '该 UID 对应管理员账号')
        need(existing['real_name'] == name, '该 UID 已存在，姓名不匹配')
        if not existing['uid'] or not existing['name_locked']:
            conn.execute('UPDATE users SET uid=?,name_locked=1 WHERE id=?', (uid, existing['id']))
        return existing['id'], False

    need(len(pwd) >= 6, '新账号的密码必填且至少 6 位')
    need(len(nickname) <= 20, '昵称最多 20 字')
    if pwd not in hash_cache:
        hash_cache[pwd] = db.hash_password(pwd)
    cur = conn.execute(
        "INSERT INTO users(username,uid,password,display_name,real_name,name_locked,role,status,created_at) "
        "VALUES(?,?,?,?,?,1,'user',?,?)",
        (uuid.uuid4().hex, uid, hash_cache[pwd], nickname or _imported_nickname(name, uid), name, status, db.now_str()))
    return cur.lastrowid, True


def _import_students(req, class_name=''):
    header, first, body_rows = _student_import_rows(req)
    status = 'pending' if req.body.get('status') == 'pending' else 'active'
    created = skipped = 0
    joined = already_members = reused = 0
    class_id = None
    issues, hash_cache = [], {}
    with db.get_conn() as conn:
        conn.execute('BEGIN IMMEDIATE')
        if class_name:
            existing_class = db.one(conn.execute('SELECT id FROM classes WHERE name=?', (class_name,)))
            if existing_class:
                class_id = existing_class['id']
        for offset, row in enumerate(body_rows, first + 1):
            fields = tuple(_cell(row, header.get(key)) for key in IMPORT_FIELDS)
            if not any(fields):
                continue
            issue = {'row': offset, 'uid': fields[0], 'name': fields[1]}
            try:
                user_id, is_new = _import_student(conn, fields, status=status, hash_cache=hash_cache)
            except ApiError as exc:
                issues.append(dict(issue, kind='error', reason=exc.message))
                continue
            created += is_new
            if class_name:
                if class_id is None:
                    cur = conn.execute('INSERT INTO classes(name,created_at) VALUES(?,?)', (class_name, db.now_str()))
                    class_id = cur.lastrowid
                cur = conn.execute(
                    'INSERT INTO class_members(class_id,user_id,created_at) VALUES(?,?,?) '
                    'ON CONFLICT(class_id,user_id) DO NOTHING', (class_id, user_id, db.now_str()))
                if cur.rowcount:
                    joined += 1
                    reused += not is_new
                else:
                    already_members += 1
                    skipped += 1
                    issues.append(dict(issue, kind='skip', reason='该学生已在班级中'))
            elif not is_new:
                skipped += 1
                issues.append(dict(issue, kind='skip', reason='该 UID 和姓名对应的账号已存在，已跳过'))
    result = {'created': created, 'updated': 0, 'skipped': skipped, 'total': len(body_rows),
              'issues': issues[:300], 'issue_count': len(issues)}
    if class_name:
        result.update(class_id=class_id, class_name=class_name, joined=joined, reused=reused,
                      already_members=already_members)
    return result


# =====================================================================
# Markdown 题目导入
# =====================================================================
@route('GET', r'/api/admin/problems/template', auth='admin')
@route('GET', r'/api/admin/problems/template\.md', auth='admin')
def api_admin_problem_markdown_template(req):
    template = Path(db.BASE_DIR) / 'templates' / 'problem-template.md'
    return RawResponse(template.read_bytes(), 'text/markdown; charset=utf-8', {
        'Content-Disposition': f'attachment; filename="{template.name}"',
    })


@route('GET', r'/api/admin/problems/(sample-fill\.zip|sample-fill-blanks\.zip|template-fill-tests\.md|template-fill-blanks\.md)', auth='admin')
def api_admin_problem_fill_template(req):
    filename = req.params[0]
    names = {
        'sample-fill.zip': 'count-evens-sample.zip',
        'sample-fill-blanks.zip': 'split-digits-sample.zip',
        'template-fill-tests.md': 'count-evens.md',
        'template-fill-blanks.md': 'split-digits.md',
    }
    sample = Path(db.BASE_DIR) / 'templates' / names[filename]
    content_type = 'text/markdown; charset=utf-8' if sample.suffix == '.md' else 'application/zip'
    return RawResponse(sample.read_bytes(), content_type, {
        'Content-Disposition': f'attachment; filename="{sample.name}"',
    })


@route('POST', r'/api/admin/problems/testcases/preview', auth='admin')
def api_admin_testcases_preview(req):
    file = req.files.get('file')
    need(file, '请选择测试数据压缩包')
    try:
        data, _ = problem_import.archive_grading_data(
            file['content'], PurePosixPath(file['filename']).suffix.lower())
        if data['score_mode'] == 'tests':
            time_limit, memory_limit = problem_import.problem_limits(req.body)
            data['reference_check'] = problem_import.verify_reference(
                data['reference_code'], data['testcases'], time_limit, memory_limit, python=judge_interpreter())
    except problem_import.ImportProblem as exc:
        raise ApiError(str(exc)) from None
    return data


def _markdown_import(req, file):
    archive = req.files.get('archive')
    companion = (archive['filename'], archive['content']) if archive else None
    try:
        prepared, issues, total = problem_import.prepare_problems(
            file['filename'], file['content'], companion=companion,
            mode=req.body.get('import_mode'), expected_kind=req.body.get('problem_kind'),
            python=judge_interpreter())
    except problem_import.ImportProblem as exc:
        raise ApiError(str(exc)) from None

    skipped = test_points = blank_count = 0
    imported = []
    no_case = []
    allow_duplicate = req.body.get('on_duplicate') == 'create'
    with db.get_conn() as conn:
        conn.execute('BEGIN IMMEDIATE')
        for index, metadata, cases in prepared:
            title = metadata['title']
            if not allow_duplicate and conn.execute('SELECT id FROM problems WHERE title=?', (title,)).fetchone():
                skipped += 1
                issues.append({'row': index, 'title': title, 'kind': 'skip', 'reason': '已有同名题目'})
                continue
            pid = _insert_problem(conn, metadata, cases, req.user['id'])
            blanks = len(jl(metadata['blank_keys'], []))
            test_points += len(cases)
            blank_count += blanks
            kind = ('fill_blanks' if metadata['score_mode'] == 'blanks' else
                    'fill_tests' if metadata['code_template'] else 'standard')
            imported.append({'id': pid, 'title': title, 'kind': kind, 'test_points': len(cases), 'blank_count': blanks})
            if not cases and metadata['score_mode'] == 'tests':
                no_case.append(title)
    return {'created': len(imported), 'skipped': skipped, 'failed': total - skipped - len(imported),
            'testcases': test_points + blank_count, 'test_points': test_points, 'blank_count': blank_count,
            'total': total, 'imported': imported, 'issues': issues[:300], 'issue_count': len(issues), 'no_case': no_case}


@route('POST', r'/api/admin/problems/import', auth='admin')
def api_admin_problems_import(req):
    file = req.files.get('file')
    need(file, '请选择 Markdown 题面或 ZIP/RAR 压缩包')
    return _markdown_import(req, file)


# ---------- 作业与竞赛选题
def _recent_ids(uses):
    counts, latest = Counter(), {}
    for item_id, used_at in uses:
        counts[item_id] += 1
        latest[item_id] = max(latest.get(item_id, ''), used_at)
    return sorted(counts, key=lambda item_id: (counts[item_id], latest[item_id], item_id), reverse=True)[:8]


@route('GET', r'/api/admin/activity-options', auth='admin')
def api_admin_activity_options(req):
    with db.get_conn() as conn:
        problems = db.rows(conn.execute('SELECT id,title,difficulty,tags FROM problems ORDER BY id'))
        for p in problems:
            p['tags'] = jl(p['tags'], [])
        classes = db.rows(conn.execute(
            'SELECT c.id,c.name,c.description,COUNT(m.user_id) member_count FROM classes c '
            'LEFT JOIN class_members m ON c.id=m.class_id GROUP BY c.id ORDER BY c.id'))
        problem_uses = conn.execute("""
            WITH recent_assignments AS (
                SELECT id,COALESCE(NULLIF(updated_at,''),created_at) used_at
                FROM assignments ORDER BY used_at DESC,id DESC LIMIT 20
            ), recent_contests AS (
                SELECT id,COALESCE(NULLIF(updated_at,''),created_at) used_at
                FROM contests ORDER BY used_at DESC,id DESC LIMIT 20
            )
            SELECT p.id,a.used_at FROM recent_assignments a
            JOIN assignment_problems ap ON ap.assignment_id=a.id JOIN problems p ON p.id=ap.problem_id
            UNION ALL
            SELECT p.id,c.used_at FROM recent_contests c
            JOIN contest_problems cp ON cp.contest_id=c.id JOIN problems p ON p.id=cp.problem_id
        """)
        valid_classes = {c['id'] for c in classes}
        class_uses = []
        for a in conn.execute(
                "SELECT class_ids,COALESCE(NULLIF(updated_at,''),created_at) used_at "
                "FROM assignments ORDER BY used_at DESC,id DESC LIMIT 20"):
            for cid in {int(x) for x in jl(a['class_ids'], []) if str(x).isdigit()} & valid_classes:
                class_uses.append((cid, a['used_at']))
        return {'problems': problems, 'classes': classes, 'recent_problems': _recent_ids(problem_uses),
                'recent_classes': _recent_ids(class_uses),
                'assignment_default_points': db.reward_setting(conn, 'assignment_default_points')}


def _ordered_problem_ids(conn, values, limit):
    need(isinstance(values, list) and len(values) <= limit, '最多可选择 %d 道题' % limit)
    need(all(type(value) is int or (isinstance(value, str) and re.fullmatch(r'[0-9]+', value))
             for value in values), '题目编号无效')
    try:
        ids = [int(value) for value in values]
    except (TypeError, ValueError, OverflowError):
        raise ApiError('题目编号无效') from None
    need(len(set(ids)) == len(ids), '题目不能重复')
    if ids:
        need(all(0 < pid <= 2**63 - 1 for pid in ids), '题目编号无效')
        marks = ','.join('?' for _ in ids)
        count = conn.execute('SELECT COUNT(*) FROM problems WHERE id IN (%s)' % marks, ids).fetchone()[0]
        need(count == len(ids), '选中的题目已被删除，请重新选择')
    return ids


# ---------- 竞赛
def _contest_datetime(value, label):
    need(isinstance(value, str) and value.strip(), '请填写%s' % label)
    value = value.strip()
    message = '%s必须是有效的日期和时间' % label
    need(re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}[T ][0-9]{2}:[0-9]{2}(:[0-9]{2})?', value),
         message)
    value = value.replace('T', ' ')
    if len(value) == 16:
        value += ':00'
    try:
        datetime.datetime.strptime(value, '%Y-%m-%d %H:%M:%S')
    except ValueError:
        raise ApiError(message) from None
    return value[:16] + ':00'


def _contest_payload(b):
    title = (b.get('title') or '').strip()
    need(1 <= len(title) <= 60, '竞赛标题长度需为 1-60 字')
    start = _contest_datetime(b.get('start_at'), '开始时间')
    end = _contest_datetime(b.get('end_at'), '结束时间')
    need(start < end, '结束时间必须晚于开始时间')
    kind = b.get('kind')
    return {'title': title, 'description': b.get('description') or '',
            'start_at': start, 'end_at': end,
            'kind': kind if kind in ('acm', 'ioi', 'oi') else 'acm',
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
    pids = _ordered_problem_ids(conn, pids, 26)
    conn.execute('DELETE FROM contest_problems WHERE contest_id=?', (cid,))
    for i, pid in enumerate(pids):
        conn.execute('INSERT INTO contest_problems(contest_id,problem_id,alias) VALUES(?,?,?)',
                     (cid, pid, chr(ord('A') + i)))


@route('PUT', r'/api/admin/contests/(\d+)', auth='admin')
def api_admin_contest_update(req):
    cid = int(req.params[0])
    d = _contest_payload(req.body)
    with db.get_conn() as conn:
        need(db.one(conn.execute('SELECT id FROM contests WHERE id=?', (cid,))), '竞赛不存在', 404)
        conn.execute('UPDATE contests SET title=?,description=?,start_at=?,end_at=?,kind=?,password=?,visible=?,updated_at=? '
                     'WHERE id=?', (d['title'], d['description'], d['start_at'], d['end_at'],
                                    d['kind'], d['password'], d['visible'], db.now_str(), cid))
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
def _assign_payload(b, default_reward):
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
    cids = []
    for x in (b.get('class_ids') or [])[:50]:
        try:
            cids.append(int(x))
        except (TypeError, ValueError):
            continue
    return {'title': title, 'description': b.get('description') or '',
            'start_at': start, 'end_at': end,
            'reward': max(0, min(500, int(b.get('reward', default_reward) or 0))),
            'class_ids': json.dumps(cids),
            'visible': 1 if b.get('visible', True) else 0}


@route('POST', r'/api/admin/assignments', auth='admin')
def api_admin_assignment_create(req):
    with db.get_conn() as conn:
        d = _assign_payload(req.body, db.reward_setting(conn, 'assignment_default_points'))
        cur = conn.execute(
            'INSERT INTO assignments(title,description,start_at,end_at,reward,class_ids,visible,created_at) '
            'VALUES(?,?,?,?,?,?,?,?)',
            (d['title'], d['description'], d['start_at'], d['end_at'], d['reward'],
             d['class_ids'], d['visible'], db.now_str()))
        aid = cur.lastrowid
        _save_assignment_problems(conn, aid, req.body.get('problem_ids') or [])
        return {'id': aid}


def _save_assignment_problems(conn, aid, pids):
    pids = _ordered_problem_ids(conn, pids, 50)
    scores = dict(conn.execute('SELECT problem_id,score FROM assignment_problems WHERE assignment_id=?', (aid,)))
    conn.execute('DELETE FROM assignment_problems WHERE assignment_id=?', (aid,))
    conn.executemany('INSERT INTO assignment_problems(assignment_id,problem_id,score) VALUES(?,?,?)',
                     ((aid, pid, scores.get(pid, 100)) for pid in pids))


@route('PUT', r'/api/admin/assignments/(\d+)', auth='admin')
def api_admin_assignment_update(req):
    aid = int(req.params[0])
    with db.get_conn() as conn:
        current = db.one(conn.execute('SELECT reward FROM assignments WHERE id=?', (aid,)))
        need(current, '作业不存在', 404)
        d = _assign_payload(req.body, current['reward'])
        conn.execute('UPDATE assignments SET title=?,description=?,start_at=?,end_at=?,reward=?,class_ids=?,'
                     'visible=?,updated_at=? WHERE id=?',
                     (d['title'], d['description'], d['start_at'], d['end_at'], d['reward'],
                      d['class_ids'], d['visible'], db.now_str(), aid))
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
        a['class_ids'] = [int(x) for x in jl(a.get('class_ids'), []) if str(x).isdigit()]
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
@route('GET', r'/api/admin/mall', auth='admin')
def api_admin_mall_list(req):
    with db.get_conn() as conn:
        return db.rows(conn.execute('SELECT * FROM mall_items ORDER BY sort ASC, id ASC'))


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


# ---------- 代码查重
@route('GET', r'/api/admin/plagiarism', auth='admin')
def api_admin_plagiarism(req):
    q = req.query
    with db.get_conn() as conn:
        cands = db.rows(conn.execute(
            'SELECT p.id, p.title, p.difficulty, COUNT(DISTINCT s.user_id) users, COUNT(s.id) subs '
            'FROM problems p JOIN submissions s ON s.problem_id=p.id '
            "WHERE s.status NOT IN ('PD','JD') GROUP BY p.id HAVING users >= 2 ORDER BY p.id"))
        try:
            default_th = float(db.get_setting(conn, 'plagiarism_threshold', '0.80') or 0.8)
        except ValueError:
            default_th = 0.8
        try:
            threshold = float(q.get('threshold') or default_th)
        except ValueError:
            threshold = default_th
        threshold = max(0.50, min(0.99, threshold))
        try:
            pid = int(q.get('problem_id') or 0)
        except ValueError:
            pid = 0
        if not pid:
            return {'problems': cands, 'pairs': [], 'students': [], 'scanned': 0,
                    'threshold': threshold, 'problem': None}

        p = db.one(conn.execute('SELECT id,title,difficulty FROM problems WHERE id=?', (pid,)))
        need(p, '题目不存在', 404)
        subs = db.rows(conn.execute(
            'SELECT s.id,s.user_id,s.status,s.score,s.score_exact,s.time_used,s.created_at,s.code, '
            f'{_visible_name(True)} AS display_name,{_visible_login_id(True)} AS username '
            'FROM submissions s JOIN users u ON u.id=s.user_id '
            "WHERE s.problem_id=? AND s.status NOT IN ('PD','JD') "
            f"ORDER BY (s.status='AC') DESC,length({_SUBMISSION_SCORE_TEXT}) DESC, {_SUBMISSION_SCORE_TEXT} DESC,s.id DESC", (pid,)))
        chosen, seen = [], set()
        for s in subs:
            if s['user_id'] in seen:
                continue
            seen.add(s['user_id'])
            chosen.append(s)
        truncated = len(chosen) > 60
        chosen = chosen[:60]

    from collections import Counter
    items = []
    for s in chosen:
        toks = plagiarism.normalize(s['code'])[:4000]
        items.append({'s': s, 'tokens': toks, 'bag': Counter(toks),
                      'sig': plagiarism.signature(toks)})
    pairs = []
    for i in range(len(items)):
        a = items[i]
        for j in range(i + 1, len(items)):
            b = items[j]
            la, lb = len(a['tokens']), len(b['tokens'])
            if not la or not lb:
                continue
            inter = sum((a['bag'] & b['bag']).values())
            if 2.0 * inter / (la + lb) < threshold:
                continue  # 词频上界都够不着，不必细算
            sim = plagiarism.similarity(a['tokens'], b['tokens'], floor=threshold)
            if sim < threshold:
                continue
            pairs.append({
                'similarity': sim,
                'identical': a['sig'] == b['sig'],
                'a': _plag_side(a['s']), 'b': _plag_side(b['s']),
            })
        if len(pairs) >= 400:
            break
    pairs.sort(key=lambda x: -x['similarity'])

    best = {}
    for pr in pairs:
        for key in ('a', 'b'):
            side = pr[key]
            uid = side['user_id']
            cur = best.get(uid)
            if cur is None or pr['similarity'] > cur['max_similarity']:
                best[uid] = {'user': {'id': uid, 'display_name': side['display_name'],
                                      'username': side['username']},
                             'max_similarity': pr['similarity'],
                             'partner': pr['b' if key == 'a' else 'a']['display_name'],
                             'count': 0}
    for pr in pairs:
        for key in ('a', 'b'):
            uid = pr[key]['user_id']
            if uid in best:
                best[uid]['count'] += 1
    students = sorted(best.values(), key=lambda x: -x['max_similarity'])
    return {'problems': cands, 'pairs': pairs[:300], 'students': students,
            'scanned': len(chosen), 'threshold': round(threshold, 2),
            'problem': p, 'truncated': truncated,
            'note': '相似度按「归一化代码记号」计算：改变量名、改常量、改注释都会被识别。'
                    '短代码（十几行以内）天然容易相似，请结合代码长度与逻辑判断。'}


def _plag_side(s):
    return {'submission_id': s['id'], 'user_id': s['user_id'],
            'display_name': s['display_name'], 'username': s['username'],
            'status': s['status'], 'score': scoring.wire_points(scoring.submission_points(s)), 'created_at': s['created_at'],
            'code_len': len(s['code'] or ''), 'code_lines': (s['code'] or '').count('\n') + 1}


# ---------- 成绩导出（Excel）
def _xlsx_response(data, filename):
    import urllib.parse as up
    disp = "attachment; filename*=UTF-8''%s" % up.quote(filename)
    return RawResponse(data, 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                       {'Content-Disposition': disp})


def _classes_of_users(conn):
    names = class_name_map(conn)
    out = {}
    for r in conn.execute('SELECT user_id,class_id FROM class_members'):
        out.setdefault(r['user_id'], []).append(names.get(r['class_id'], ''))
    return {k: '、'.join([x for x in v if x]) for k, v in out.items()}


def _best_of_user(conn, user_ids, pids):
    """按用户和题目取成绩，AC 优先，再按实际分值选择。"""
    best = {}
    if not user_ids or not pids:
        return best
    um = ','.join('?' * len(user_ids))
    pm = ','.join('?' * len(pids))
    for r in conn.execute(
            'SELECT user_id,problem_id,status,score,score_exact,max_score,created_at FROM submissions '
            'WHERE user_id IN (%s) AND problem_id IN (%s) ORDER BY id' % (um, pm),
            list(user_ids) + list(pids)):
        key = (r['user_id'], r['problem_id'])
        cur = best.get(key)
        earned = scoring.submission_points(r)
        accepted = r['status'] == 'AC'
        at = r['created_at']
        if cur and accepted and cur['status'] == 'AC':
            at = min(at, cur['at'])
            cur['at'] = at
        if cur is None or (accepted, earned) > (cur['status'] == 'AC', cur['score']):
            best[key] = {'status': r['status'], 'score': earned, 'at': at,
                         'max_score': scoring.parse_points(r['max_score'])}
    return best


@route('GET', r'/api/admin/export/grades', auth='admin')
def api_admin_export_grades(req):
    scope = req.query.get('scope') or 'overall'
    with db.get_conn() as conn:
        cmap = _classes_of_users(conn)
        if scope == 'assignment':
            try:
                aid = int(req.query.get('id') or 0)
            except ValueError:
                raise ApiError('作业 ID 不正确')
            a = db.one(conn.execute('SELECT * FROM assignments WHERE id=?', (aid,)))
            need(a, '作业不存在', 404)
            probs = db.rows(conn.execute(
                'SELECT p.id,p.title,p.score_mode,p.blank_keys,p.case_points FROM assignment_problems ap '
                'JOIN problems p ON p.id=ap.problem_id WHERE ap.assignment_id=? ORDER BY ap.id', (aid,)))
            cids = [int(x) for x in jl(a.get('class_ids'), []) if str(x).isdigit()]
            sql = (f"SELECT id,{_visible_login_id(True)} AS username,{_visible_name(True)} AS display_name FROM users u "
                   "WHERE status='active' AND role='user'")
            params = []
            if cids:
                sql += ' AND id IN (SELECT user_id FROM class_members WHERE class_id IN (%s))' % ','.join('?' * len(cids))
                params = cids
            users = db.rows(conn.execute(sql + ' ORDER BY username', params))
            maximums = {p['id']: _problem_max_points(conn, p) for p in probs}
            best = _best_of_user(conn, [u['id'] for u in users], list(maximums))
            header = ['登录标识', '姓名', '班级'] + ['%d. %s' % (i + 1, p['title'][:24]) for i, p in enumerate(probs)] \
                     + ['完成题数', '总分', '满分', '完成度', '状态', '最后通过']
            rows = [header]
            for u in users:
                solved, total, full, last = 0, 0, 0, ''
                attempted = False
                cells = []
                for p in probs:
                    b = best.get((u['id'], p['id']))
                    if not b:
                        cells.append('')
                        full += maximums[p['id']]
                        continue
                    attempted = True
                    total += b['score']
                    full += b['max_score']
                    cells.append(scoring.sheet_points(b['score']))
                    if b['status'] == 'AC':
                        solved += 1
                        last = max(last, b['at'] or '')
                complete = bool(probs) and solved == len(probs)
                percent = (total * 100 + full // 2) // full if full else (100 if complete else 0)
                rows.append([u['username'], u['display_name'], cmap.get(u['id'], '')] + cells +
                            [solved, scoring.sheet_points(total), scoring.sheet_points(full), f'{percent}%',
                             ('已完成' if complete else ('进行中' if attempted else '未开始')),
                             last])
            title = '作业成绩_%s' % _safe_filename(a['title'])
            return _xlsx_response(xlsx.build_xlsx([
                {'name': '成绩单', 'rows': rows,
                 'widths': [16, 12, 16] + [14] * len(probs) + [10, 8, 8, 9, 10, 20]},
                {'name': '说明', 'rows': [
                    ['项目', '说明'],
                    ['导出范围', '作业「%s」' % a['title']],
                    ['下发对象', '全体学生' if not cids else '、'.join(
                        [r['name'] for r in conn.execute(
                            'SELECT name FROM classes WHERE id IN (%s)' % ','.join('?' * len(cids)), cids)])],
                    ['成绩口径', '每题优先取通过的最高实际得分，否则取最高得分。已评测题按该成绩的满分统计，无提交时按当前题目满分。'],
                    ['题目分数', '空白表示没有提交。是否完成根据评测判定，而非得分。'],
                    ['导出时间', db.now_str()],
                ], 'widths': [14, 80], 'note_rows': [2, 3, 4, 5, 6]},
            ]), title + '.xlsx')

        if scope == 'contest':
            try:
                cid = int(req.query.get('id') or 0)
            except ValueError:
                raise ApiError('竞赛 ID 不正确')
            c = db.one(conn.execute('SELECT * FROM contests WHERE id=?', (cid,)))
            need(c, '竞赛不存在', 404)
            data = compute_standings(conn, c, is_admin=True)
            probs = db.rows(conn.execute(
                'SELECT alias, problem_id, p.title FROM contest_problems cp JOIN problems p ON p.id=cp.problem_id '
                'WHERE cp.contest_id=? ORDER BY cp.id', (cid,)))
            aliases = [p['alias'] for p in probs]
            is_acm = c['kind'] == 'acm'
            rows = [['排名', '登录标识', '姓名', '班级', '通过题数' if is_acm else '总分',
                     '罚时(分钟)' if is_acm else 'AC 题数'] + aliases]
            for r in data:
                cells = []
                for a in aliases:
                    cell = (r.get('problems') or {}).get(a) or {}
                    value = cell.get('status')
                    if is_acm:
                        cells.append({'AC': '✓', 'WA': '✗'}.get(value, ''))
                    elif value not in (None, ''):
                        cells.append(scoring.sheet_points(scoring.parse_points(value)))
                    else:
                        cells.append('')
                score = r['solved'] if is_acm else scoring.sheet_points(scoring.parse_points(r['score']))
                rows.append([r['rank'], r['user']['username'], r['user']['display_name'],
                             cmap.get(r['user']['id'], ''), score, r['penalty'] if is_acm else r['solved']] + cells)
            title = '竞赛成绩_%s' % _safe_filename(c['title'])
            widths = [7, 16, 12, 16, 10 if is_acm else 20, 12] + [7 if is_acm else 20] * len(aliases)
            return _xlsx_response(xlsx.build_xlsx([
                {'name': '排名', 'rows': rows, 'widths': widths},
                {'name': '说明', 'rows': [
                    ['项目', '说明'],
                    ['竞赛', c['title']],
                    ['赛制', _CONTEST_RULES.get(c['kind'], _CONTEST_RULES['ioi'])],
                    ['时间', '%s → %s' % (c['start_at'], c['end_at'])],
                    ['导出时间', db.now_str()],
                ], 'widths': [12, 80], 'note_rows': [2, 3, 4, 5]},
            ]), title + '.xlsx')

        # 全站总成绩
        users = db.rows(conn.execute(
            f"SELECT id,{_visible_login_id(True)} AS username,{_visible_name(True)} AS display_name,points,created_at,last_login FROM users u "
            "WHERE status='active' AND role='user' ORDER BY points DESC, id ASC"))
        stats = {}
        for r in conn.execute(
                'SELECT user_id, COUNT(*) total, '
                "SUM(CASE WHEN status='AC' THEN 1 ELSE 0 END) ac, "
                "COUNT(DISTINCT CASE WHEN status='AC' THEN problem_id END) solved "
                'FROM submissions GROUP BY user_id'):
            stats[r['user_id']] = dict(r)
        rows = [['排名', '登录标识', '姓名', '班级', '通过题数', '提交次数', '通过率', '积分', '等级', '注册时间', '最后登录']]
        for i, u in enumerate(users):
            st = stats.get(u['id']) or {}
            total = st.get('total') or 0
            ac = st.get('ac') or 0
            rows.append([i + 1, u['username'], u['display_name'], cmap.get(u['id'], ''),
                         st.get('solved') or 0, total,
                         ('%d%%' % round(ac * 100.0 / total)) if total else '—',
                         u['points'], db.level_of(u['points']), u['created_at'], u['last_login'] or ''])
        return _xlsx_response(xlsx.build_xlsx([
            {'name': '总成绩', 'rows': rows, 'widths': [7, 16, 12, 18, 10, 10, 9, 8, 12, 20, 20]},
        ]), '全站成绩_%s.xlsx' % db.now_str()[:10])


def _safe_filename(name):
    return re.sub(r'[\\/:*?"<>|\s]+', '_', (name or 'x'))[:40]


# ---------- 公告 & 设置
@route('GET', r'/api/admin/announcements', auth='admin')
def api_admin_ann_list(req):
    with db.get_conn() as conn:
        return db.rows(conn.execute(
            'SELECT id,title,content,pinned,show_on_home,created_at FROM announcements ORDER BY pinned DESC, id DESC'))


@route('POST', r'/api/admin/announcements', auth='admin')
def api_admin_ann_create(req):
    title = (req.body.get('title') or '').strip()
    need(title, '请填写公告标题')
    show_on_home = req.body.get('show_on_home', True)
    need(isinstance(show_on_home, bool), '请选择是否在首页显示')
    with db.get_conn() as conn:
        conn.execute('INSERT INTO announcements(title,content,pinned,show_on_home,created_at) VALUES(?,?,?,?,?)',
                     (title, req.body.get('content') or '', int(bool(req.body.get('pinned'))),
                      int(show_on_home), db.now_str()))
        return {'ok': True}


@route('PUT', r'/api/admin/announcements/(\d+)/visibility', auth='admin')
def api_admin_ann_visibility(req):
    show_on_home = req.body.get('show_on_home')
    need(isinstance(show_on_home, bool), '请选择是否在首页显示')
    with db.get_conn() as conn:
        updated = conn.execute('UPDATE announcements SET show_on_home=? WHERE id=?',
                               (int(show_on_home), int(req.params[0])))
        need(updated.rowcount, '公告不存在', 404)
        return {'ok': True}


@route('DELETE', r'/api/admin/announcements/(\d+)', auth='admin')
def api_admin_ann_delete(req):
    with db.get_conn() as conn:
        conn.execute('DELETE FROM announcements WHERE id=?', (int(req.params[0]),))
        return {'ok': True}


@route('GET', r'/api/admin/security/login', auth='admin')
def api_admin_login_security(req):
    """登录保护现状：阈值 + 最近 24 小时失败最多的 IP / 账号 + 最近流水。"""
    with db.get_conn() as conn:
        rules = _login_rules(conn)
        since = time.time() - 86400
        by_ip = db.rows(conn.execute(
            'SELECT ip, COUNT(*) fails, MAX(created_at) last FROM login_attempts '
            'WHERE success=0 AND created_at>=? AND ip<>\'\' GROUP BY ip '
            'ORDER BY fails DESC, last DESC LIMIT 20', (since,)))
        by_user = db.rows(conn.execute(
            'SELECT username, COUNT(*) fails, MAX(created_at) last FROM login_attempts '
            'WHERE success=0 AND created_at>=? AND username<>\'\' GROUP BY username '
            'ORDER BY fails DESC, last DESC LIMIT 20', (since,)))
        recent = db.rows(conn.execute(
            'SELECT ip, username, success, created_at FROM login_attempts '
            'ORDER BY id DESC LIMIT 50'))
        for row in by_ip:
            row['last'] = db.now_str(row['last'])
            row['locked'] = rules['on'] and row['fails'] >= rules['ip_limit'] and \
                time.time() - _login_last_ts(conn, 'ip', row['ip']) < rules['lock']
        for row in by_user:
            row['last'] = db.now_str(row['last'])
            row['locked'] = rules['on'] and row['fails'] >= rules['user_limit'] and \
                time.time() - _login_last_ts(conn, 'username', row['username']) < rules['lock']
        for row in recent:
            row['created_at'] = db.now_str(row['created_at'])
            row['success'] = bool(row['success'])
        return {'rules': rules, 'by_ip': by_ip, 'by_user': by_user, 'recent': recent}


def _login_last_ts(conn, field, value):
    row = db.one(conn.execute(
        'SELECT MAX(created_at) t FROM login_attempts WHERE %s=? AND success=0' % field, (value,)))
    return row['t'] or 0


@route('POST', r'/api/admin/security/unlock', auth='admin')
def api_admin_login_unlock(req):
    """手动解除锁定：传 ip 或 username，清掉对应的失败记录。"""
    b = req.body or {}
    ip = (b.get('ip') or '').strip()
    username = (b.get('username') or '').strip()
    need(ip or username, '请指定要解锁的 IP 或账号')
    with db.get_conn() as conn:
        n = 0
        if ip:
            n += conn.execute('DELETE FROM login_attempts WHERE ip=? AND success=0', (ip,)).rowcount
        if username:
            n += conn.execute('DELETE FROM login_attempts WHERE username=? AND success=0',
                              (username,)).rowcount
        return {'cleared': n}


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
               'difficulty_points', 'contest_ac_points', 'assignment_default_points',
               'footer_text', 'judge_workers', 'judge_python',
               'plagiarism_threshold', 'login_guard', 'login_ip_limit',
               'login_user_limit', 'login_lock_seconds'}
    body = dict(req.body or {})
    # 评测解释器：留空表示跟随服务解释器；填了就必须是个真实存在的文件
    py = (body.get('judge_python') or '').strip()
    if py and not os.path.isfile(py):
        raise ApiError('评测解释器路径不存在：%s' % py)
    if 'contest_ac_points' in body:
        body['contest_ac_points'] = _point_amount(body['contest_ac_points'], '竞赛通过奖励')
    if 'assignment_default_points' in body:
        body['assignment_default_points'] = _point_amount(body['assignment_default_points'], '作业默认完成奖励', maximum=500)
    with db.get_conn() as conn:
        if 'difficulty_points' in body:
            values = body['difficulty_points']
            if isinstance(values, str):
                values = jl(values, None)
            need(isinstance(values, dict) and values.keys() <= db.DIFF_POINTS.keys(), '难度积分配置不合法')
            changes = {d: _point_amount(value, f'{d}首通过积分') for d, value in values.items()}
            conn.execute('BEGIN IMMEDIATE')
            saved = jl(db.get_setting(conn, 'difficulty_points'), db.DIFF_POINTS)
            points = {**db.DIFF_POINTS, **saved} if isinstance(saved, dict) else dict(db.DIFF_POINTS)
            points.update(changes)
            body['difficulty_points'] = json.dumps(points, ensure_ascii=False)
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
