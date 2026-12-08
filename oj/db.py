# -*- coding: utf-8 -*-
"""星火 OJ — 数据库层（纯标准库 SQLite）"""
import os
import json
import time
import sqlite3
import hashlib
import secrets
import datetime
import contextlib

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, 'data')
UPLOAD_DIR = os.path.join(DATA_DIR, 'uploads')
DB_PATH = os.path.join(DATA_DIR, 'oj.db')
RUN_DIR = os.path.join(DATA_DIR, 'run')
BACKUP_DIR = os.path.join(DATA_DIR, 'backup')

DIFF_POINTS = {
    '水题': 5,
    '简单': 8,
    '常规': 12,
    '难': 25,
    '爆炸': 60,
}
DIFFICULTIES = list(DIFF_POINTS)
# 合档时，排在前面的旧难度优先提供首杀积分设置。
LEGACY_DIFFICULTIES = {
    '入门': '水题', '普及-': '简单', '普及/提高-': '常规', '普及+/提高': '常规',
    '提高+/省选-': '难', 'NOI/NOI+': '爆炸', '省选/NOI-': '爆炸',
}


def normalize_difficulty(value):
    return LEGACY_DIFFICULTIES.get(value, value) if isinstance(value, str) else value

STATUS_TEXT = {
    'PD': '等待评测',
    'JD': '评测中',
    'AC': '通过',
    'WA': '答案错误',
    'VOID': '违规（VOID）',
    'TLE': '超出时间限制',
    'MLE': '超出内存限制',
    'RE': '运行错误',
    'CE': '语法错误',
    'OLE': '输出超限',
    'SE': '系统错误',
}

DEFAULT_TAG_GROUPS = {
    '基础编程': ('模拟', '字符串', '枚举', '思维'),
    '算法技巧': ('排序', '贪心', '二分', '前缀和', '差分', '双指针', '搜索', '分治'),
    '递推与动态规划': ('递推', '递归', '动态规划'),
    '数据结构': ('栈', '队列', '并查集', '哈希', '树'),
    '图论': ('图论', '最短路'),
    '数学': ('数学', '数论', '高精度'),
}
ALL_TAGS = [tag for tags in DEFAULT_TAG_GROUPS.values() for tag in tags]


def now_str(ts=None):
    ts = time.time() if ts is None else ts
    return datetime.datetime.fromtimestamp(ts).strftime('%Y-%m-%d %H:%M:%S')


def ensure_dirs():
    for d in (DATA_DIR, UPLOAD_DIR, RUN_DIR):
        os.makedirs(d, exist_ok=True)


def connect():
    conn = sqlite3.connect(DB_PATH, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys = ON')
    conn.execute('PRAGMA busy_timeout = 15000')
    return conn


@contextlib.contextmanager
def get_conn():
    conn = connect()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def rows(cur):
    return [dict(r) for r in cur.fetchall()]


def one(cur):
    r = cur.fetchone()
    return dict(r) if r else None


# ---------------------------------------------------------------- 密码
def hash_password(password: str, salt: str = None) -> str:
    salt = salt or secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt.encode('utf-8'), 120000)
    return 'pbkdf2_sha256$%s$%s' % (salt, dk.hex())


def verify_password(password: str, stored: str) -> bool:
    try:
        algo, salt, digest = stored.split('$')
        if algo != 'pbkdf2_sha256':
            return False
        dk = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt.encode('utf-8'), 120000)
        return secrets.compare_digest(dk.hex(), digest)
    except Exception:
        return False


# ---------------------------------------------------------------- 建表
SCHEMA = '''
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL,
    display_name TEXT NOT NULL,
    real_name TEXT NOT NULL DEFAULT '',
    name_locked INTEGER NOT NULL DEFAULT 0,
    uid TEXT,
    email TEXT DEFAULT '',
    role TEXT NOT NULL DEFAULT 'user',
    status TEXT NOT NULL DEFAULT 'pending',
    points INTEGER NOT NULL DEFAULT 0,
    bio TEXT DEFAULT '',
    created_at TEXT NOT NULL,
    last_login TEXT
);

CREATE TABLE IF NOT EXISTS sessions (
    token TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    expires_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS problems (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    difficulty TEXT NOT NULL DEFAULT '水题',
    tags TEXT NOT NULL DEFAULT '[]',
    description TEXT NOT NULL DEFAULT '',
    input_desc TEXT NOT NULL DEFAULT '',
    output_desc TEXT NOT NULL DEFAULT '',
    samples TEXT NOT NULL DEFAULT '[]',
    hint TEXT NOT NULL DEFAULT '',
    source TEXT DEFAULT '',
    time_limit INTEGER NOT NULL DEFAULT 1000,
    memory_limit INTEGER NOT NULL DEFAULT 256,
    visible INTEGER NOT NULL DEFAULT 1,
    contest_only INTEGER NOT NULL DEFAULT 0,
    code_template TEXT NOT NULL DEFAULT '',
    score_mode TEXT NOT NULL DEFAULT 'tests',
    blank_keys TEXT NOT NULL DEFAULT '[]',
    case_points TEXT NOT NULL DEFAULT '[]',
    reference_code TEXT NOT NULL DEFAULT '',
    created_by INTEGER,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS problem_tags (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    category TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS testcases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    problem_id INTEGER NOT NULL,
    input TEXT NOT NULL DEFAULT '',
    output TEXT NOT NULL DEFAULT '',
    ordinal INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_tc_problem ON testcases(problem_id);

CREATE TABLE IF NOT EXISTS submissions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    problem_id INTEGER NOT NULL,
    contest_id INTEGER,
    assignment_id INTEGER,
    lang TEXT NOT NULL DEFAULT 'python3',
    code TEXT NOT NULL,
    blank_response TEXT NOT NULL DEFAULT '',
    template_version TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'PD',
    score INTEGER NOT NULL DEFAULT 0,
    score_exact TEXT NOT NULL DEFAULT '',
    max_score TEXT NOT NULL DEFAULT '100',
    time_used INTEGER DEFAULT 0,
    detail TEXT DEFAULT '[]',
    message TEXT DEFAULT '',
    created_at TEXT NOT NULL,
    judged_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_sub_user ON submissions(user_id);
CREATE INDEX IF NOT EXISTS idx_sub_problem ON submissions(problem_id);
CREATE INDEX IF NOT EXISTS idx_sub_contest ON submissions(contest_id);
CREATE INDEX IF NOT EXISTS idx_sub_assignment ON submissions(assignment_id);
CREATE INDEX IF NOT EXISTS idx_sub_created_at ON submissions(created_at);

CREATE TABLE IF NOT EXISTS contests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT DEFAULT '',
    start_at TEXT NOT NULL,
    end_at TEXT NOT NULL,
    kind TEXT NOT NULL DEFAULT 'acm',
    password TEXT DEFAULT '',
    visible INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS contest_problems (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    contest_id INTEGER NOT NULL,
    problem_id INTEGER NOT NULL,
    alias TEXT NOT NULL DEFAULT 'A',
    UNIQUE(contest_id, problem_id)
);

CREATE TABLE IF NOT EXISTS contest_users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    contest_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    UNIQUE(contest_id, user_id)
);

CREATE TABLE IF NOT EXISTS assignments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT DEFAULT '',
    start_at TEXT NOT NULL,
    end_at TEXT NOT NULL,
    reward INTEGER NOT NULL DEFAULT 15,
    visible INTEGER NOT NULL DEFAULT 1,
    class_ids TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS classes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    description TEXT DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS class_members (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    class_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    UNIQUE(class_id, user_id)
);
CREATE INDEX IF NOT EXISTS idx_cm_class ON class_members(class_id);
CREATE INDEX IF NOT EXISTS idx_cm_user ON class_members(user_id);

CREATE TABLE IF NOT EXISTS posts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    problem_id INTEGER NOT NULL DEFAULT 0,
    user_id INTEGER NOT NULL,
    kind TEXT NOT NULL DEFAULT 'comment',
    title TEXT DEFAULT '',
    content TEXT NOT NULL DEFAULT '',
    reply_to INTEGER NOT NULL DEFAULT 0,
    pinned INTEGER NOT NULL DEFAULT 0,
    likes INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_post_problem ON posts(problem_id);
CREATE INDEX IF NOT EXISTS idx_post_user ON posts(user_id);
CREATE INDEX IF NOT EXISTS idx_post_reply ON posts(reply_to);

CREATE TABLE IF NOT EXISTS post_likes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    post_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    UNIQUE(post_id, user_id)
);

CREATE TABLE IF NOT EXISTS assignment_problems (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    assignment_id INTEGER NOT NULL,
    problem_id INTEGER NOT NULL,
    score INTEGER NOT NULL DEFAULT 100,
    UNIQUE(assignment_id, problem_id)
);

CREATE TABLE IF NOT EXISTS resources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT DEFAULT '',
    category TEXT DEFAULT '学习资料',
    kind TEXT NOT NULL DEFAULT 'file',
    filename TEXT DEFAULT '',
    orig_name TEXT DEFAULT '',
    url TEXT DEFAULT '',
    size INTEGER DEFAULT 0,
    downloads INTEGER DEFAULT 0,
    uploader_id INTEGER,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS points_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    delta INTEGER NOT NULL,
    balance INTEGER NOT NULL,
    reason TEXT NOT NULL,
    ref_type TEXT DEFAULT '',
    ref_id INTEGER DEFAULT 0,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_plog_user ON points_log(user_id);

CREATE TABLE IF NOT EXISTS mall_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    description TEXT DEFAULT '',
    icon TEXT DEFAULT '🎁',
    cover TEXT DEFAULT '',
    category TEXT DEFAULT '实物',
    cost INTEGER NOT NULL DEFAULT 10,
    stock INTEGER NOT NULL DEFAULT -1,
    visible INTEGER NOT NULL DEFAULT 1,
    sort INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS redemptions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    item_id INTEGER NOT NULL,
    item_name TEXT NOT NULL,
    cost INTEGER NOT NULL,
    count INTEGER NOT NULL DEFAULT 1,
    note TEXT DEFAULT '',
    status TEXT NOT NULL DEFAULT 'pending',
    admin_note TEXT DEFAULT '',
    created_at TEXT NOT NULL,
    handled_at TEXT
);

CREATE TABLE IF NOT EXISTS announcements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    content TEXT DEFAULT '',
    pinned INTEGER NOT NULL DEFAULT 0,
    show_on_home INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

-- 登录尝试流水：用于限流与事后排查（只保留最近 24 小时）
CREATE TABLE IF NOT EXISTS login_attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ip TEXT NOT NULL DEFAULT '',
    username TEXT NOT NULL DEFAULT '',
    success INTEGER NOT NULL DEFAULT 0,
    created_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_login_ip ON login_attempts(ip, created_at);
CREATE INDEX IF NOT EXISTS idx_login_user ON login_attempts(username, created_at);
'''

DEFAULT_SETTINGS = {
    'site_name': '星火 OJ',
    'site_subtitle': '局域网 Python 程序设计评测平台',
    'registration_open': '1',
    'auto_approve': '0',
    'difficulty_points': json.dumps(DIFF_POINTS, ensure_ascii=False),
    'contest_ac_points': '5',
    'assignment_default_points': '15',
    'judge_workers': '2',
    'judge_python': '',
    'plagiarism_threshold': '0.80',
    'footer_text': '开发人员：Donkey、_serendipity',
    # 登录保护：同一 IP / 同一账号在 lock_seconds 内失败达到上限就暂时拒绝登录
    'login_guard': '1',
    'login_ip_limit': '10',
    'login_user_limit': '5',
    'login_lock_seconds': '600',
}

# 老库升级：后来新增的列在这里补齐（CREATE TABLE IF NOT EXISTS 不会改已有表）
MIGRATIONS = [
    ('assignments', 'class_ids', "ALTER TABLE assignments ADD COLUMN class_ids TEXT NOT NULL DEFAULT '[]'"),
    ('problems', 'code_template', "ALTER TABLE problems ADD COLUMN code_template TEXT NOT NULL DEFAULT ''"),
    ('problems', 'score_mode', "ALTER TABLE problems ADD COLUMN score_mode TEXT NOT NULL DEFAULT 'tests'"),
    ('problems', 'blank_keys', "ALTER TABLE problems ADD COLUMN blank_keys TEXT NOT NULL DEFAULT '[]'"),
    ('problems', 'case_points', "ALTER TABLE problems ADD COLUMN case_points TEXT NOT NULL DEFAULT '[]'"),
    ('problems', 'reference_code', "ALTER TABLE problems ADD COLUMN reference_code TEXT NOT NULL DEFAULT ''"),
    ('submissions', 'blank_response', "ALTER TABLE submissions ADD COLUMN blank_response TEXT NOT NULL DEFAULT ''"),
    ('submissions', 'template_version', "ALTER TABLE submissions ADD COLUMN template_version TEXT NOT NULL DEFAULT ''"),
    ('submissions', 'score_exact', "ALTER TABLE submissions ADD COLUMN score_exact TEXT NOT NULL DEFAULT ''"),
    ('submissions', 'max_score', "ALTER TABLE submissions ADD COLUMN max_score TEXT NOT NULL DEFAULT '100'"),
    ('users', 'name_locked', "ALTER TABLE users ADD COLUMN name_locked INTEGER NOT NULL DEFAULT 0"),
    ('users', 'real_name', "ALTER TABLE users ADD COLUMN real_name TEXT NOT NULL DEFAULT ''"),
    ('users', 'uid', 'ALTER TABLE users ADD COLUMN uid TEXT'),
    ('assignments', 'updated_at', "ALTER TABLE assignments ADD COLUMN updated_at TEXT NOT NULL DEFAULT ''"),
    ('contests', 'updated_at', "ALTER TABLE contests ADD COLUMN updated_at TEXT NOT NULL DEFAULT ''"),
    ('announcements', 'show_on_home', 'ALTER TABLE announcements ADD COLUMN show_on_home INTEGER NOT NULL DEFAULT 1'),
]

DEMO_IOI_TITLE = '周末提高赛：筛法与递推'


def ensure_contest_times(conn):
    # 只修复旧种子数据中仍保有原始时间的演示赛。
    conn.execute(
        "UPDATE contests SET end_at = datetime(start_at, '+2 hours') "
        "WHERE title = ? AND kind = 'ioi' AND start_at = datetime(created_at, '+2 days') "
        "AND end_at = datetime(created_at, '+26 hours') AND end_at < start_at",
        (DEMO_IOI_TITLE,))
    for name, operation in (('insert', 'INSERT'), ('update', 'UPDATE OF start_at, end_at')):
        conn.execute(f"""
            CREATE TRIGGER IF NOT EXISTS contests_time_{name}
            BEFORE {operation} ON contests
            WHEN NEW.start_at IS NOT datetime(NEW.start_at, '+0 seconds')
              OR NEW.end_at IS NOT datetime(NEW.end_at, '+0 seconds')
              OR NEW.start_at < '0001-01-01 00:00:00'
              OR NEW.start_at >= NEW.end_at
            BEGIN
                SELECT RAISE(ABORT, '竞赛时间无效或结束时间不晚于开始时间');
            END
        """)


def migrate(conn):
    legacy_users = 'uid' not in {r['name'] for r in conn.execute('PRAGMA table_info(users)')}
    for table, column, sql in MIGRATIONS:
        try:
            cols = {r['name'] for r in conn.execute('PRAGMA table_info(%s)' % table)}
        except sqlite3.Error:
            continue
        if column not in cols:
            conn.execute(sql)
    ensure_contest_times(conn)
    conn.execute('CREATE UNIQUE INDEX IF NOT EXISTS idx_users_uid ON users(uid) WHERE uid IS NOT NULL')
    conn.execute('DROP TRIGGER IF EXISTS users_locked_name')
    conn.execute('DROP TRIGGER IF EXISTS users_locked_real_name')
    if legacy_users:
        conn.execute("UPDATE users SET real_name=display_name WHERE name_locked=1 AND real_name='' AND display_name<>''")
        # 旧版将导入的姓名复制为昵称。改用账号名，学生之后可设置自己的昵称。
        conn.execute('UPDATE users SET display_name=username WHERE name_locked=1 AND display_name=real_name')
    conn.execute("""
        CREATE TRIGGER IF NOT EXISTS users_imported_name_locked
        BEFORE UPDATE OF real_name,name_locked ON users
        WHEN OLD.name_locked=1 AND (NEW.real_name IS NOT OLD.real_name OR NEW.name_locked<>1)
        BEGIN
            SELECT RAISE(ABORT, '导入的姓名不可修改');
        END
    """)
    conn.execute("UPDATE settings SET value=? WHERE key='footer_text' AND value=?",
                 (DEFAULT_SETTINGS['footer_text'], '开发人员：Donkey _serendipity'))
    conn.executemany('UPDATE problems SET difficulty=? WHERE difficulty=?',
                     ((current, old) for old, current in LEGACY_DIFFICULTIES.items()))
    old_points = get_setting(conn, 'difficulty_points')
    if old_points:
        try:
            points = json.loads(old_points)
        except ValueError:
            points = None
        if isinstance(points, dict):
            migrated = {}
            for old, current in LEGACY_DIFFICULTIES.items():
                if old in points:
                    migrated.setdefault(current, points[old])
            migrated = {d: points.get(d, migrated.get(d, DIFF_POINTS[d])) for d in DIFFICULTIES}
            if migrated != points:
                set_setting(conn, 'difficulty_points', json.dumps(migrated, ensure_ascii=False))
    if not get_setting(conn, 'problem_tags_initialized'):
        conn.executemany('INSERT OR IGNORE INTO problem_tags(name,category) VALUES(?,?)',
                         ((tag, category) for category, tags in DEFAULT_TAG_GROUPS.items() for tag in tags))
        conn.execute("""
            INSERT OR IGNORE INTO problem_tags(name)
            SELECT DISTINCT tag.value FROM problems p, json_each(
                CASE WHEN json_valid(p.tags) THEN p.tags ELSE '[]' END
            ) AS tag WHERE tag.type='text' AND trim(tag.value)<>''
        """)
        set_setting(conn, 'problem_tags_initialized', '1')


def register_problem_tags(conn, tags):
    conn.executemany('INSERT OR IGNORE INTO problem_tags(name) VALUES(?)', ((tag,) for tag in tags))


def backup_db(keep=7, min_interval_hours=24):
    """把数据库快照备份到 data/backup/，返回备份文件路径（跳过时返回 None）。

    - 距上一份备份不足 min_interval_hours 小时就跳过，避免每次调试都产出一堆文件；
    - 用 sqlite3 的 backup API 而不是直接复制文件：WAL 模式下也能拿到一致快照；
    - 只保留最近 keep 份，旧的自动删掉。
    """
    if not os.path.isfile(DB_PATH):
        return None
    try:
        os.makedirs(BACKUP_DIR, exist_ok=True)
        files = sorted(
            (os.path.join(BACKUP_DIR, n) for n in os.listdir(BACKUP_DIR)
             if n.startswith('oj-') and n.endswith('.db')),
            key=os.path.getmtime)
        if files and time.time() - os.path.getmtime(files[-1]) < min_interval_hours * 3600:
            return None
        dst = os.path.join(BACKUP_DIR, 'oj-%s.db'
                           % datetime.datetime.now().strftime('%Y%m%d-%H%M%S'))
        src = sqlite3.connect(DB_PATH)
        try:
            out = sqlite3.connect(dst)
            try:
                with out:
                    src.backup(out)
            finally:
                out.close()
        finally:
            src.close()
        for f in files[:max(0, len(files) - keep + 1)]:
            try:
                os.remove(f)
            except OSError:
                pass
        return dst
    except Exception as e:          # 备份失败不能挡住服务启动
        print('  [警告] 数据库自动备份失败：%s' % e, flush=True)
        return None


def check_db():
    """自检报告：文件大小、完整性、外键、关键表行数、几条一致性检查。"""
    if not os.path.isfile(DB_PATH):
        return {'exists': False}
    conn = connect()
    try:
        integrity = conn.execute('PRAGMA integrity_check').fetchone()[0]
        fk_issues = conn.execute('PRAGMA foreign_key_check').fetchall()
        counts = {}
        for t in ('users', 'problems', 'testcases', 'submissions', 'contests',
                  'assignments', 'resources', 'posts', 'points_log', 'redemptions'):
            counts[t] = conn.execute('SELECT COUNT(*) FROM %s' % t).fetchone()[0]
        checks = {
            '无测试点的题目': conn.execute(
                'SELECT COUNT(*) FROM problems p WHERE NOT EXISTS '
                '(SELECT 1 FROM testcases t WHERE t.problem_id=p.id)').fetchone()[0],
            '孤儿测试点': conn.execute(
                'SELECT COUNT(*) FROM testcases t LEFT JOIN problems p ON p.id=t.problem_id '
                'WHERE p.id IS NULL').fetchone()[0],
            '重复用户名': conn.execute(
                'SELECT COUNT(*) FROM (SELECT username FROM users GROUP BY username '
                'HAVING COUNT(*)>1)').fetchone()[0],
            '管理员数量': conn.execute(
                "SELECT COUNT(*) FROM users WHERE role='admin'").fetchone()[0],
            '待审核账号': conn.execute(
                "SELECT COUNT(*) FROM users WHERE status='pending'").fetchone()[0],
            '积分流水与余额不一致的用户': conn.execute(
                'SELECT COUNT(*) FROM users u WHERE u.points <> COALESCE('
                '(SELECT p.balance FROM points_log p WHERE p.user_id=u.id '
                'ORDER BY p.id DESC LIMIT 1), 0)').fetchone()[0],
        }
        size = os.path.getsize(DB_PATH)
        backups = sorted(n for n in os.listdir(BACKUP_DIR)) if os.path.isdir(BACKUP_DIR) else []
        return {
            'exists': True, 'path': DB_PATH, 'size': size, 'integrity': integrity,
            'fk_issues': len(fk_issues), 'counts': counts, 'checks': checks,
            'backups': backups[-5:], 'backup_count': len(backups),
        }
    finally:
        conn.close()


def init_db():
    ensure_dirs()
    backup_db()
    with get_conn() as conn:
        conn.execute('PRAGMA journal_mode = WAL')
        conn.executescript(SCHEMA)
        migrate(conn)
        conn.execute('DELETE FROM sessions WHERE expires_at < ?', (time.time(),))
        for k, v in DEFAULT_SETTINGS.items():
            conn.execute('INSERT OR IGNORE INTO settings(key, value) VALUES(?,?)', (k, v))
    seed()


def get_setting(conn, key, default=''):
    r = one(conn.execute('SELECT value FROM settings WHERE key=?', (key,)))
    return r['value'] if r else default


def set_setting(conn, key, value):
    conn.execute('INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value',
                 (key, str(value)))


def all_settings(conn):
    return {r['key']: r['value'] for r in conn.execute('SELECT key,value FROM settings')}


# ---------------------------------------------------------------- 积分
def reward_setting(conn, key):
    return int(get_setting(conn, key, DEFAULT_SETTINGS[key]))


LEVELS = [(0, 'Lv.0 新生'), (60, 'Lv.1 学徒'), (150, 'Lv.2 熟手'), (300, 'Lv.3 能手'),
          (600, 'Lv.4 高手'), (1000, 'Lv.5 大神'), (2000, 'Lv.6 传奇')]


def level_of(points):
    name = LEVELS[0][1]
    for th, nm in LEVELS:
        if points >= th:
            name = nm
    return name


def award_points_once(conn, user_id, ref_type, ref_id, delta, reason):
    """同一 (ref_type, ref_id) 只发一次，用于首杀/作业/参赛奖励防重复。"""
    exist = one(conn.execute(
        'SELECT id FROM points_log WHERE user_id=? AND ref_type=? AND ref_id=? LIMIT 1',
        (user_id, ref_type, ref_id)))
    if exist:
        return False
    return award_points(conn, user_id, delta, reason, ref_type, ref_id)


def award_points(conn, user_id, delta, reason, ref_type='', ref_id=0):
    if not delta:
        return False
    # 兑换退款只结清原交易，学生后来被提升为管理员也要退回原扣款。
    cur = conn.execute("UPDATE users SET points = MAX(0, points + ?) WHERE id=? AND (role='user' OR ?='refund')",
                       (delta, user_id, ref_type))
    if cur.rowcount == 0:
        return False
    bal = one(conn.execute('SELECT points FROM users WHERE id=?', (user_id,)))['points']
    conn.execute(
        'INSERT INTO points_log(user_id, delta, balance, reason, ref_type, ref_id, created_at) '
        'VALUES(?,?,?,?,?,?,?)',
        (user_id, delta, bal, reason, ref_type, ref_id, now_str()))
    return True


# ---------------------------------------------------------------- 种子数据
SEED_PROBLEMS = [
    {
        'title': 'A + B Problem',
        'difficulty': '水题',
        'tags': ['模拟', '数学'],
        'description': '输入两个整数 $a$ 和 $b$，输出它们的和。\n\n这是最经典的入门题，用来熟悉平台的提交与评测流程。注意：**只输出结果，不要输出任何多余的文字。**',
        'input_desc': '一行两个整数 $a, b$，用空格隔开。\n\n$|a|, |b| \\le 10^9$',
        'output_desc': '一个整数，表示 $a + b$。',
        'samples': [{'input': '1 2', 'output': '3'}, {'input': '-5 8', 'output': '3'}],
        'hint': 'Python 中可以直接 `a, b = map(int, input().split())`。',
        'source': '经典入门',
        'time_limit': 1000,
        'testcases': [('1 2', '3'), ('100 -50', '50'), ('1000000 2000000', '3000000'),
                      ('-1000000000 1000000000', '0')],
    },
    {
        'title': '回文串判定',
        'difficulty': '简单',
        'tags': ['字符串', '双指针'],
        'description': '给定一个由小写字母组成的字符串 $s$，判断它是否为回文串。\n\n回文串指正着读和倒着读完全相同的字符串，例如 `level`、`noon`、`a`。',
        'input_desc': '一行一个字符串 $s$，长度不超过 $10^5$，只含小写字母。',
        'output_desc': '如果是回文串输出 `YES`，否则输出 `NO`（大写）。',
        'samples': [{'input': 'level', 'output': 'YES'}, {'input': 'abcba', 'output': 'YES'},
                    {'input': 'hello', 'output': 'NO'}],
        'hint': 'Python 里 `s == s[::-1]` 即可，切片反转是 O(n) 的。',
        'source': '字符串基础',
        'time_limit': 1000,
        'testcases': [('level', 'YES'), ('abcba', 'YES'), ('hello', 'NO'), ('a', 'YES'),
                      ('abccba', 'YES'), ('abcd', 'NO')],
    },
    {
        'title': '统计素数个数',
        'difficulty': '常规',
        'tags': ['数学', '数论', '枚举'],
        'description': '给定正整数 $n$，统计不超过 $n$ 的素数有多少个。\n\n例如 $n = 10$，不超过 10 的素数有 $2, 3, 5, 7$，共 4 个。\n\n提示：朴素枚举会超时，请使用**埃拉托斯特尼筛法**。',
        'input_desc': '一行一个正整数 $n$（$1 \\le n \\le 10^7$）。',
        'output_desc': '一个整数，表示不超过 $n$ 的素数个数。',
        'samples': [{'input': '10', 'output': '4'}, {'input': '100', 'output': '25'}],
        'hint': '筛法：初始化布尔数组全为 True，从 2 开始，若 i 是素数则把 i 的倍数全部标记为合数。',
        'source': '数论基础',
        'time_limit': 2000,
        'testcases': [('10', '4'), ('100', '25'), ('2', '1'), ('1', '0'), ('1000', '168'),
                      ('1000000', '78498')],
    },
    {
        'title': '斐波那契数列（取模）',
        'difficulty': '常规',
        'tags': ['递推', '数学'],
        'description': '斐波那契数列定义为：$F_1 = 1, F_2 = 1, F_n = F_{n-1} + F_{n-2}\\ (n \\ge 3)$。\n\n给定 $n$，求 $F_n \\bmod (10^9 + 7)$。',
        'input_desc': '一行一个正整数 $n$（$1 \\le n \\le 10^6$）。',
        'output_desc': '一个整数，表示 $F_n \\bmod (10^9+7)$。',
        'samples': [{'input': '1', 'output': '1'}, {'input': '10', 'output': '55'}],
        'hint': '边递推边取模，避免大整数变慢；用两个变量滚动即可，空间 O(1)。',
        'source': '递推入门',
        'time_limit': 2000,
        'testcases': [('1', '1'), ('2', '1'), ('10', '55'), ('20', '6765'), ('45', '134903163')],
    },
    {
        'title': '单词计数',
        'difficulty': '水题',
        'tags': ['字符串', '模拟'],
        'description': '给定一行英文文本，统计其中有多少个单词。单词之间用一个或多个空格分隔，行首行尾可能有空格。',
        'input_desc': '一行文本，长度不超过 $10^5$，只含英文字母和空格。',
        'output_desc': '一个整数，表示单词个数。',
        'samples': [{'input': 'hello world', 'output': '2'},
                    {'input': '  I   love   python  ', 'output': '3'}],
        'hint': '`s.split()` 不带参数时会自动按任意空白切分并忽略首尾空白。',
        'source': '字符串基础',
        'time_limit': 1000,
        'testcases': [('hello world', '2'), ('  I   love   python  ', '3'), ('a', '1'),
                      ('one two three four five', '5')],
    },
]

SEED_MALL = [
    ('精美笔记本', 'A5 方格本，OJ 学习笔记专用', '📓', '实物', 50, 10),
    ('定制马克杯', '印有星火 OJ logo 的陶瓷杯', '🍵', '实物', 80, 6),
    ('OJ 纪念贴纸', '一套 8 张，Python 主题', '🏷️', '实物', 20, 30),
    ('免作业卡', '可抵消一次课后作业（找老师登记）', '🎫', '权益', 300, 3),
    ('机房优先机位', '下周实训课优先选择靠窗机位', '💺', '权益', 150, 5),
    ('机械键盘（体验周）', '借用一周 87 键机械键盘', '⌨️', '权益', 800, 1),
    ('一对一代码 Review', '老师 30 分钟逐行点评你的代码', '🧑‍🏫', '权益', 500, 4),
]


def seed():
    with get_conn() as conn:
        # 管理员
        if not one(conn.execute("SELECT id FROM users WHERE role='admin' LIMIT 1")):
            conn.execute(
                'INSERT INTO users(username, password, display_name, role, status, points, created_at, bio) '
                'VALUES(?,?,?,?,?,?,?,?)',
                ('admin', hash_password('admin123'), '平台管理员', 'admin', 'active', 0,
                 now_str(), '负责题库、竞赛与作业的管理。'))
        if one(conn.execute('SELECT id FROM problems LIMIT 1')):
            return
        admin_id = one(conn.execute("SELECT id FROM users WHERE role='admin' LIMIT 1"))['id']

        for p in SEED_PROBLEMS:
            cur = conn.execute(
                'INSERT INTO problems(title, difficulty, tags, description, input_desc, output_desc, '
                'samples, hint, source, time_limit, memory_limit, visible, contest_only, created_by, created_at) '
                'VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                (p['title'], p['difficulty'], json.dumps(p['tags'], ensure_ascii=False),
                 p['description'], p['input_desc'], p['output_desc'],
                 json.dumps(p['samples'], ensure_ascii=False), p['hint'], p['source'],
                 p['time_limit'], 256, 1, 0, admin_id, now_str()))
            pid = cur.lastrowid
            for i, (tin, tout) in enumerate(p['testcases']):
                conn.execute('INSERT INTO testcases(problem_id, input, output, ordinal) VALUES(?,?,?,?)',
                             (pid, tin, tout, i))

        now = time.time()
        # 竞赛：一个正在进行、一个未开始
        cur = conn.execute(
            'INSERT INTO contests(title, description, start_at, end_at, kind, password, visible, created_at) '
            'VALUES(?,?,?,?,?,?,?,?)',
            ('新生入门赛 #1', '面向刚接触 Python 的同学，5 道题、2 小时，ACM 赛制（错误提交罚时 20 分钟）。'
             '\n\n允许查阅资料，禁止互相讨论。', now_str(now - 3600 * 2), now_str(now + 3600 * 22),
             'acm', '', 1, now_str()))
        cid = cur.lastrowid
        for alias, pid in zip(['A', 'B', 'C', 'D'], [1, 2, 4, 3]):
            conn.execute('INSERT INTO contest_problems(contest_id, problem_id, alias) VALUES(?,?,?)',
                         (cid, pid, alias))

        cur = conn.execute(
            'INSERT INTO contests(title, description, start_at, end_at, kind, password, visible, created_at) '
            'VALUES(?,?,?,?,?,?,?,?)',
            (DEMO_IOI_TITLE, 'IOI 赛制，按测试点得分，赛后 30 分钟开放题解。',
             now_str(now + 3600 * 48), now_str(now + 3600 * 50), 'ioi', 'spark', 1, now_str()))
        cid2 = cur.lastrowid
        for alias, pid in zip(['A', 'B', 'C'], [3, 4, 5]):
            conn.execute('INSERT INTO contest_problems(contest_id, problem_id, alias) VALUES(?,?,?)',
                         (cid2, pid, alias))

        # 作业
        cur = conn.execute(
            'INSERT INTO assignments(title, description, start_at, end_at, reward, visible, created_at) '
            'VALUES(?,?,?,?,?,?,?)',
            ('第 1 周练习：输入输出与循环', '请在周日 23:59 前完成。每题通过（AC）即可获得积分，逾期提交不再计分。',
             now_str(now - 3600 * 24), now_str(now + 3600 * 24 * 7), 15, 1, now_str()))
        aid = cur.lastrowid
        for pid, sc in [(1, 100), (5, 100), (4, 120)]:
            conn.execute('INSERT INTO assignment_problems(assignment_id, problem_id, score) VALUES(?,?,?)',
                         (aid, pid, sc))

        # 资料
        conn.execute('INSERT INTO resources(title, description, category, kind, url, downloads, uploader_id, created_at) '
                     'VALUES(?,?,?,?,?,?,?,?)',
                     ('Python 官方教程（中文）', '从零开始的 Python 语法教程，遇到语法问题先查这里。',
                      '学习资料', 'link', 'https://docs.python.org/zh-cn/3/tutorial/', 0, admin_id, now_str()))
        conn.execute('INSERT INTO resources(title, description, category, kind, url, downloads, uploader_id, created_at) '
                     'VALUES(?,?,?,?,?,?,?,?)',
                     ('算法竞赛入门经典 · 知识点索引', '常见算法与数据结构分类索引，配合题库标签练习。',
                      '学习资料', 'link', 'https://oi-wiki.org/', 0, admin_id, now_str()))

        # 商城
        for name, desc, icon, cat, cost, stock in SEED_MALL:
            conn.execute('INSERT INTO mall_items(name, description, icon, category, cost, stock, visible, sort, created_at) '
                         'VALUES(?,?,?,?,?,?,?,?,?)',
                         (name, desc, icon, cat, cost, stock, 1, 0, now_str()))

        # 公告
        conn.execute('INSERT INTO announcements(title, content, pinned, created_at) VALUES(?,?,?,?)',
                     ('欢迎来到星火 OJ', '平台已部署在本机，局域网内的同学用浏览器访问即可。\n\n'
                      '- 新账号需要**管理员审核**后才能登录\n'
                      '- 目前仅支持 **Python 3**，环境里已安装的第三方库（numpy / pandas 等）都可以直接 import\n'
                      '- 通过题目、完成作业都能获得积分，积分可以在「积分商城」兑换奖品', 1, now_str()))
        conn.execute('INSERT INTO announcements(title, content, pinned, created_at) VALUES(?,?,?,?)',
                     ('新生入门赛 #1 正在进行', '比赛时长 2 小时，ACM 赛制。进入「竞赛」页面即可参加，'
                      '赛中提交不计入题目首杀积分。', 0, now_str()))


# ---------------------------------------------------------------- 命令行工具
def _print_check(report):
    if not report.get('exists'):
        print('数据库还不存在：%s' % DB_PATH)
        return
    print('数据库文件：%s' % report['path'])
    print('文件大小  ：%.1f KB' % (report['size'] / 1024))
    print('完整性    ：%s' % report['integrity'])
    print('外键异常  ：%d 条' % report['fk_issues'])
    print('\n关键表行数：')
    for k, v in report['counts'].items():
        print('  %-14s %d' % (k, v))
    print('\n一致性检查：')
    for k, v in report['checks'].items():
        print('  %-28s %s' % (k, v))
    if report['backups']:
        print('\n最近的自动备份（共 %d 份）：' % report['backup_count'])
        for n in report['backups']:
            print('  data/backup/' + n)
    else:
        print('\n还没有自动备份，下次启动服务时会生成第一份。')


def main():
    import sys
    if '--backup' in sys.argv:
        p = backup_db(min_interval_hours=0)
        print('已备份到：%s' % p if p else '备份未生成（请检查 data 目录权限）')
    elif '--vacuum' in sys.argv:
        conn = connect()
        conn.isolation_level = None          # VACUUM 不能在事务里执行
        before = os.path.getsize(DB_PATH)
        conn.execute('VACUUM')
        conn.close()
        after = os.path.getsize(DB_PATH)
        print('整理完成：%.1f KB → %.1f KB' % (before / 1024, after / 1024))
    elif '--init' in sys.argv:
        init_db()
        print('初始化完成：%s' % DB_PATH)
        _print_check(check_db())
    else:
        _print_check(check_db())


if __name__ == '__main__':
    main()
