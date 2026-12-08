# -*- coding: utf-8 -*-
"""星火 OJ — Python 评测机

设计要点：
1. 每个提交在独立临时目录里、用独立子进程运行，主进程不执行用户代码；
2. 逐测试点限制内存，超时结束评测子进程；
3. 输出比对做行尾空白 / 末尾空行规范化，避免「看起来一样却 WA」；
4. 解释器就是运行服务本身的那个 Python，所以本机 pip 装过的库（numpy、pandas…）都能直接 import。
"""
import os
import re
import signal
import sys
import time
import shutil
import tempfile
import subprocess
import traceback
from contextlib import nullcontext

from . import code_template, judge_limits, scoring

MAX_OUTPUT = 32 * 1024 * 1024  # 32MB 输出上限
NO_WINDOW = 0x08000000 if os.name == 'nt' else 0
RUNNER_PATH = os.path.abspath(judge_limits.__file__)

# 跑学生代码用的解释器。空 = 用启动服务的那一个；
# 可以在后台「站点设置」里指定成别的环境（比如库更全的 Anaconda）。
JUDGE_PYTHON = ''


def interpreter():
    """返回实际用于执行学生代码的解释器路径。"""
    p = (JUDGE_PYTHON or os.environ.get('OJ_JUDGE_PYTHON', '') or '').strip()
    if p and os.path.isfile(p):
        return p
    return sys.executable


def set_interpreter(path):
    global JUDGE_PYTHON
    JUDGE_PYTHON = (path or '').strip()



def normalize(text: str) -> str:
    """把输出规范化为可比较的形式：统一换行、去掉每行行尾空白、去掉末尾空行。"""
    if text is None:
        text = ''
    text = text.replace('\r\n', '\n').replace('\r', '\n')
    lines = [ln.rstrip(' \t') for ln in text.split('\n')]
    while lines and lines[-1] == '':
        lines.pop()
    return '\n'.join(lines)


def syntax_check(code: str):
    """只编译不执行，能抓到缩进/拼写这类语法错误。"""
    try:
        compile(code, 'main.py', 'exec')
        return None
    except SyntaxError as e:
        msg = '语法错误：第 %s 行\n  %s\n  %s^' % (e.lineno, (e.text or '').rstrip(),
                                                  ' ' * max(0, (e.offset or 1) - 1))
        return msg
    except (ValueError, MemoryError, RecursionError) as e:
        return '无法解析代码：%s' % e


def _run_one(cwd, stdin_data: bytes, time_limit_ms: int, memory_limit_mb: int, python: str = None):
    """运行一次，返回 (stdout, stderr, elapsed_ms, timed_out, returncode)"""
    memory_bytes = memory_limit_mb * 1024 * 1024
    cmd = [python or interpreter(), '-X', 'utf8', '-B', '-S', RUNNER_PATH, str(memory_bytes)]
    env = os.environ.copy()
    env['PYTHONIOENCODING'] = 'utf-8'
    env['PYTHONUNBUFFERED'] = '1'
    # 多个 OpenBLAS 工作线程的启动内存可能超过教学题的默认限额。
    env.setdefault('OPENBLAS_NUM_THREADS', '1')
    env.pop('PYTHONSTARTUP', None)

    limit_s = max(0.3, time_limit_ms / 1000.0)
    # 给解释器启动预留一点余量，是否超时再按实测耗时判断
    kill_after = limit_s + 0.8
    start = time.perf_counter()
    timed_out = False
    on_windows = os.name == 'nt'
    job_context = judge_limits.WindowsMemoryJob(memory_bytes) if on_windows else nullcontext()
    with job_context as job, subprocess.Popen(
            cmd, cwd=cwd, env=env, creationflags=NO_WINDOW, start_new_session=not on_windows,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as proc:
        try:
            if job is not None:
                job.add_process(proc.pid)
                stdin_data = judge_limits.READY + stdin_data
            out, err = proc.communicate(stdin_data, timeout=kill_after)
        except subprocess.TimeoutExpired:
            timed_out = True
            if job is not None:
                job.close()
            else:
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            out, err = proc.communicate()
        except BaseException:
            proc.kill()
            raise
        rc = proc.returncode
    elapsed = (time.perf_counter() - start) * 1000.0

    if elapsed > limit_s * 1000.0:
        timed_out = True
    return out or b'', err or b'', int(elapsed), timed_out, rc


def _case_result(index, status, elapsed, message, points):
    return {'case': index, 'status': status, 'time': elapsed, 'message': message,
            'score': scoring.wire_points(points) if status == 'AC' else 0,
            'max_score': scoring.wire_points(points)}


def grade_blanks(answers, keys, *, case_points=None):
    if not keys or len(answers) != len(keys) or any(not isinstance(answer, str) for answer in answers):
        return 'SE', 0, 0, [], '填空答案包与题目模板不匹配'
    weights = scoring.resolve_case_points(case_points, len(keys))
    violations = {i for i, answer in enumerate(answers, 1) if code_template.has_blank_semicolon(answer)}
    if violations:
        detail = [_case_result(i, 'VOID', 0, '填空含有分号' if i in violations else '未评测', points)
                  for i, points in enumerate(weights, 1)]
        return 'VOID', 0, 0, detail, code_template.blank_semicolon_message(sorted(violations))
    detail = []
    score, all_passed = 0, True
    for i, (answer, accepted, points) in enumerate(zip(answers, keys, weights), 1):
        answer = answer.strip()
        correct = answer in accepted
        if not correct:
            key = code_template.blank_answer_key(answer)
            correct = key is not None and any(code_template.blank_answer_key(candidate) == key for candidate in accepted)
        if correct:
            score += points
        else:
            all_passed = False
        detail.append(_case_result(i, 'AC' if correct else 'WA', 0, '' if correct else '答案不匹配', points))
    if all_passed:
        return 'AC', score, 0, detail, ''
    return 'WA', score, 0, detail, '存在未通过的填空'


def judge(code: str, testcases, time_limit: int = 1000, memory_limit: int = 256, python: str = None,
          *, stop_on_failure: bool = False, case_points=None):
    """返回 (status, score, time_used, detail_list, message)"""
    detail = []
    err = syntax_check(code)
    if err:
        return 'CE', 0, 0, [], err
    weights = scoring.resolve_case_points(case_points, len(testcases))

    workdir = tempfile.mkdtemp(prefix='ojrun_')
    try:
        with open(os.path.join(workdir, 'main.py'), 'w', encoding='utf-8', newline='\n') as f:
            f.write(code)

        score = 0
        max_time = 0
        final_status = 'AC'

        for idx, (tc, points) in enumerate(zip(testcases, weights), 1):
            tin = tc.get('input') or ''
            tout = tc.get('output') or ''
            try:
                out, errb, elapsed, timed_out, rc = _run_one(
                    workdir, tin.encode('utf-8', 'replace'), time_limit or 1000, memory_limit, python)
            except Exception as e:  # 极端情况：进程起不来
                detail.append(_case_result(idx, 'SE', 0, '评测系统错误：%s' % e, points))
                final_status = 'SE'
                break

            max_time = max(max_time, elapsed)
            if rc == judge_limits.SETUP_ERROR and errb.startswith(judge_limits.SETUP_MARKER):
                detail.append(_case_result(idx, 'SE', elapsed,
                                           '无法为评测进程设置内存限制：%s' % _short_err(errb.decode('utf-8', 'replace')), points))
                final_status = 'SE'
                break
            out_text = out.decode('utf-8', 'replace')
            err_text = errb.decode('utf-8', 'replace').strip()

            if len(out) > MAX_OUTPUT:
                st, msg = 'OLE', '输出超过 %d MB' % (MAX_OUTPUT // 1024 // 1024)
            elif timed_out:
                st, msg = 'TLE', '超过时间限制 %d ms' % time_limit
            elif rc == judge_limits.MEMORY_ERROR and errb.endswith(judge_limits.MEMORY_MARKER + b'\n'):
                st, msg = 'MLE', '超过内存限制 %d MB' % memory_limit
            elif rc != 0:
                st, msg = 'RE', _short_err(err_text) or ('进程异常退出，返回码 %s' % rc)
            elif normalize(out_text) != normalize(tout):
                st, msg = 'WA', _diff_hint(tout, out_text)
            else:
                st, msg = 'AC', ''

            if st == 'AC':
                score += points
            elif final_status == 'AC':
                final_status = st

            detail.append(_case_result(idx, st, int(elapsed), msg, points))
            if stop_on_failure and st != 'AC':
                break

        return final_status, score, max_time, detail, ('' if final_status == 'AC' else _summary(final_status))
    except Exception:
        traceback.print_exc()
        return 'SE', 0, 0, detail, '评测系统错误，请联系管理员'
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


def _short_err(text: str, limit: int = 600) -> str:
    if not text:
        return ''
    lines = [ln for ln in text.split('\n') if ln.strip()]
    tail = lines[-3:] if len(lines) > 3 else lines
    msg = '\n'.join(tail)
    return msg[-limit:]


def _diff_hint(expected: str, got: str) -> str:
    exp = normalize(expected).split('\n')
    act = normalize(got).split('\n')
    for i in range(max(len(exp), len(act))):
        e = exp[i] if i < len(exp) else '<无>'
        a = act[i] if i < len(act) else '<无>'
        if e != a:
            return '第 %d 行不一致：期望 %r，实际 %r' % (i + 1, _clip(e), _clip(a))
    return '输出与标准答案不一致'


def _clip(s: str, n: int = 60) -> str:
    s = s if len(s) <= n else s[:n] + '…'
    return s


def _summary(status: str) -> str:
    return {
        'WA': '存在输出与标准答案不一致的测试点',
        'TLE': '程序运行超时，请检查算法复杂度',
        'MLE': '程序超出内存限制，请检查空间复杂度',
        'RE': '程序运行时抛出异常',
        'OLE': '输出内容过大',
        'SE': '评测系统错误',
    }.get(status, '')
