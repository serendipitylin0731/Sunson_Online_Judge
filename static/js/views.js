/* ============================================================
   星火 OJ — 页面视图（一）：首页 / 题库 / 题目 / 评测 / 竞赛 / 作业 / 登录
   ============================================================ */
(function () {
  'use strict';
  const A = App, V = window.V;
  const view = () => document.getElementById('view');

  function emptyBox(txt, sub, ico) {
    return `<div class="empty"><div class="ico">${ico || '📭'}</div><b>${A.esc(txt)}</b>
      ${sub ? `<p>${A.esc(sub)}</p>` : ''}</div>`;
  }

  function pager(total, page, size, fn, direct = false) {
    const pages = Math.max(1, Math.ceil(total / size));
    if (pages <= 1) return `<div class="pager"><span class="info">共 ${total} 条</span></div>`;
    let btns = '';
    const start = Math.max(1, page - 2), end = Math.min(pages, start + 4);
    for (let i = start; i <= end; i++) btns += `<button class="${i === page ? 'on' : ''}" onclick="${fn}(${i})">${i}</button>`;
    return `<div class="pager">
      ${direct ? `<button type="button" ${page <= 1 ? 'disabled' : ''} onclick="${fn}(1)">首页</button>` : ''}
      <button ${page <= 1 ? 'disabled' : ''} onclick="${fn}(${page - 1})">上一页</button>
      ${btns}
      <button ${page >= pages ? 'disabled' : ''} onclick="${fn}(${page + 1})">下一页</button>
      ${direct ? `<button type="button" ${page >= pages ? 'disabled' : ''} onclick="${fn}(${pages})">尾页</button>` : ''}
      <span class="info">共 ${total} 条${direct ? ` · ${pages} 页` : ''}</span>
      ${direct ? `<form class="pager-jump" onsubmit="event.preventDefault(); ${fn}(this.elements.page.valueAsNumber)">
        <input class="input input-sm" name="page" type="number" inputmode="numeric" min="1" max="${pages}" step="1"
          value="${page}" aria-label="目标页码" required>
        <button type="submit">跳转</button>
      </form>` : ''}</div>`;
  }

  // ============================================================ 首页
  V.home = async function () {
    A.setCrumb([{ t: '首页' }]);
    const settings = A.meta.settings;
    view().innerHTML = `<section class="hero" aria-labelledby="homeTitle">
      <div class="hero-inner"><div>
        <div class="hero-eyebrow"><i></i>${A.esc(settings.site_name)} · ${A.esc(settings.site_subtitle || 'Python 在线评测')}</div>
        <h1 id="homeTitle">开始今天的<span class="accent">代码练习</span></h1>
        <div class="actions">
          ${A.user ? `
            <a class="btn btn-primary btn-lg" href="#/problems">${A.icon('list', 16)} 去题库刷题</a>
            <a class="btn btn-lg" href="#/contests">${A.icon('trophy', 16)} 查看竞赛</a>`
            : `<a class="btn btn-primary btn-lg" href="#/login">登录</a>
              ${settings.registration_open ? '<a class="btn btn-lg" href="#/register">注册新账号</a>' : ''}`}
        </div>
      </div></div>
    </section>`;
    if (!A.user) return;
    const { running, upcoming } = await A.get('/api/home');
    if (A.route !== '/' || !A.user) return;
    function activities(title, items, soon) {
      return `<section class="card">
        <div class="card-head"><h3>${title}</h3></div>
        <div class="card-body home-list">
          ${items.map((item) => `<a class="home-activity list-item" href="#/${item.kind}/${item.id}">
            <span class="badge ${item.kind === 'contest' ? 'warn' : 'info'}">${item.kind === 'contest' ? '竞赛' : '作业'}</span>
            <span><b>${A.esc(item.title)}</b>
              <span class="small muted">${soon ? '开始于 ' + A.fmtDate(item.start_at) : '截止于 ' + A.fmtDate(item.end_at)}</span>
            </span>
          </a>`).join('') || `<p class="muted home-empty">${soon ? '未来 24 小时内暂无活动' : '暂无进行中的作业或已报名的竞赛'}</p>`}
        </div>
      </section>`;
    }
    const announcements = A.meta.announcements || [];
    view().insertAdjacentHTML('beforeend', `<div class="home-layout">
      <div class="home-main">
        ${activities('正在进行', running, false)}
        ${activities('即将开始 · 24 小时内', upcoming, true)}
      </div>
      <aside class="card home-notices" aria-label="公告">
        <div class="card-head"><h3>公告</h3></div>
        <div class="card-body">
          ${announcements.map((notice) => `<article class="home-notice">
            <b>${A.esc(notice.title)}</b>
            <div class="md">${A.md(notice.content)}</div>
            <span class="small muted">${A.ago(notice.created_at)}</span>
          </article>`).join('') || '<p class="muted">暂无公告</p>'}
        </div>
      </aside>
    </div>`);
  };

  // ============================================================ 题库
  V.pState = { keyword: '', difficulty: '', tag: '', page: 1 };
  let problemListRequest = 0;

  function statusDot(s) {
    if (s === 'AC') return '<span class="st-cell ac">✓</span>';
    if (s) return '<span class="st-cell wa">✗</span>';
    return '<span class="st-cell zero">·</span>';
  }

  V.problems = async function () {
    A.setCrumb([{ t: '题库' }]);
    const st = V.pState;
    const isAdmin = A.isAdmin();
    if (st.tag && !A.meta.tags.includes(st.tag)) {
      st.tag = '';
      st.page = 1;
    }
    view().innerHTML = `
      <div class="page-head">
        <div><h1>题库</h1><p>共收录 ${(A.meta && A.meta.stats.problems) || 0} 道公开题目，支持按难度和标签筛选</p></div>
        <div class="right module-management-controls">
          <button class="btn" onclick="V.randomProblem()">🎲 随机一题</button>
          ${isAdmin ? `
            <button type="button" class="btn" onclick="V.manageProblemTags()">管理标签</button>
            <button type="button" class="btn" onclick="V.importProblems()">导入题目</button>
            <button type="button" class="btn btn-primary" onclick="V.adminNewProblem()">+ 新建题目</button>` : ''}
        </div>
      </div>

      <div class="card" style="margin-bottom:16px">
        <div class="card-body" style="padding:14px 16px">
          <div class="filter-bar">
            <div class="search-box filter-search">
              ${A.icon('search', 15)}
              <input class="input" id="kw" placeholder="搜索题号或标题…" value="${A.esc(st.keyword)}"
                oninput="V.pDebounce()" onkeydown="if(event.key==='Enter')V.pFilter()">
            </div>
            <select class="select filter-select" id="df" aria-label="难度筛选" onchange="V.pFilter()">
              <option value="">全部难度</option>
              ${A.diffOptions(st.difficulty)}
            </select>
            <select class="select filter-select" id="pTagFilter" aria-label="标签筛选" onchange="V.pFilter()">
              <option value="">全部标签</option>
              ${A.tagOptions(st.tag)}
            </select>
            <button class="btn btn-ghost btn-sm" onclick="V.pReset()">清空筛选</button>
          </div>
        </div>
      </div>

      <div class="card"><div id="plist"></div></div>`;
    await V.loadProblems();
  };

  V.pDebounce = function () {
    clearTimeout(V._pt);
    V._pt = setTimeout(() => V.pFilter(), 320);
  };
  V.pFilter = function () {
    clearTimeout(V._pt);
    const kw = document.getElementById('kw');
    if (!kw) return;
    V.pState.keyword = kw.value.trim();
    V.pState.difficulty = document.getElementById('df').value;
    V.pState.tag = document.getElementById('pTagFilter').value;
    V.pState.page = 1;
    V.loadProblems();
  };
  V.pReset = function () {
    clearTimeout(V._pt);
    V.pState = { keyword: '', difficulty: '', tag: '', page: 1 };
    V.problems();
  };
  V.pPage = function (p) {
    if (!Number.isSafeInteger(p) || p < 1 || p === V.pState.page) return;
    V.pState.page = p;
    V.loadProblems();
  };
  V.randomProblem = async function () {
    // 从「当前筛选下的全部题目」里随机，而不是只从本页 20 条里抽
    const st = V.pState;
    const qs = new URLSearchParams({ page: 1, page_size: 500 });
    if (st.keyword) qs.set('keyword', st.keyword);
    if (st.difficulty) qs.set('difficulty', st.difficulty);
    if (st.tag) qs.set('tag', st.tag);
    try {
      const d = await A.get('/api/problems?' + qs.toString());
      if (!d.items.length) return A.toast('当前筛选下没有题目', 'err');
      const p = d.items[Math.floor(Math.random() * d.items.length)];
      A.go('#/problem/' + p.id);
    } catch (e) {
      A.toast('随机取题失败，请重试', 'err');
    }
  };

  V.loadProblems = async function () {
    const st = V.pState;
    const box = document.getElementById('plist');
    if (!box) return;
    const request = ++problemListRequest;
    box.innerHTML = '<div style="padding:40px;text-align:center;color:var(--muted)">加载中…</div>';
    const qs = new URLSearchParams({ page: st.page, page_size: 20 });
    if (st.keyword) qs.set('keyword', st.keyword);
    if (st.difficulty) qs.set('difficulty', st.difficulty);
    if (st.tag) qs.set('tag', st.tag);
    let d;
    try {
      d = await A.get('/api/problems?' + qs.toString());
      if (request !== problemListRequest || !box.isConnected) return;
      const lastPage = Math.max(1, Math.ceil(d.total / d.page_size));
      if (d.page > lastPage) {
        st.page = lastPage;
        return V.loadProblems();
      }
    } catch (e) {
      if (request === problemListRequest && box.isConnected) {
        box.innerHTML = emptyBox('题目加载失败', e.message);
      }
      return;
    }
    V._plist = d.items;
    if (!d.items.length) {
      box.innerHTML = emptyBox('没有匹配的题目', '换个关键词或难度试试', '🔍');
      return;
    }
    const isAdmin = A.isAdmin();
    box.innerHTML = `
      <div class="table-wrap">
        <table class="tbl">
          <thead><tr>
            <th style="width:52px" class="center">状态</th>
            <th style="width:64px">题号</th>
            <th>题目</th>
            <th style="width:140px">难度</th>
            <th style="width:230px">标签</th>
            <th class="num" style="width:110px">通过 / 提交</th>
            <th class="num" style="width:80px">通过率</th>
            ${isAdmin ? '<th class="num">操作</th>' : ''}
          </tr></thead>
          <tbody>
            ${d.items.map((p) => {
              const rate = p.submit_count ? Math.round(p.ac_count / p.submit_count * 100) : 0;
              return `<tr class="row-link" onclick="App.go('#/problem/${p.id}')">
                <td class="center">${statusDot(p.my_status)}</td>
                <td class="muted mono small">P${p.id}</td>
                <td>
                  <span class="cell-title">${A.esc(p.title)}</span>
                  ${p.has_code_template ? '<span class="badge info" style="margin-left:6px">代码填空</span>' : ''}
                  ${p.contest_only ? '<span class="badge" style="margin-left:6px">比赛题</span>' : ''}
                  ${!p.visible ? '<span class="badge warn" style="margin-left:6px">隐藏</span>' : ''}
                </td>
                <td>${A.diffBadge(p.difficulty)}</td>
                <td><div class="tag-list">${p.tags.map((t) => `<span class="tag">${A.esc(t)}</span>`).join('')}</div></td>
                <td class="num small"><b>${p.ac_count}</b><span class="muted"> / ${p.submit_count}</span></td>
                <td class="num small muted">${rate}%</td>
                ${isAdmin ? `<td class="num" onclick="event.stopPropagation()">
                  <div class="flex module-management-controls">
                    <button type="button" class="btn btn-sm" onclick="V.adminEditProblem(${p.id})">编辑</button>
                    <button type="button" class="btn btn-sm btn-ghost" style="color:var(--red)" onclick="V.adminDelProblem(${p.id})">删除</button>
                  </div>
                </td>` : ''}
              </tr>`;
            }).join('')}
          </tbody>
        </table>
      </div>
      ${pager(d.total, d.page, d.page_size, 'V.pPage', true)}`;
  };

  // ============================================================ 题目详情
  let sampleRun = null;

  function activityReturnLink(kind, id) {
    const label = kind === 'contest' ? '返回竞赛' : '返回作业';
    return `<a class="btn btn-sm btn-ghost activity-return-link" href="#/${kind}/${id}">
      <span aria-hidden="true">${A.icon('back', 15)}</span>${label}</a>`;
  }

  V.problem = async function (id) {
    const ctx = A.query;
    const p = await A.get('/api/problems/' + id);
    const assignment = ctx.assignment ? await A.get('/api/assignments/' + ctx.assignment).catch(() => null) : null;
    if (A.route !== '/problem/' + id || A.query !== ctx) return;
    sampleRun = null;
    A.setCrumb([{ t: '题库', href: '#/problems' }, { t: 'P' + p.id }]);
    const contestId = /^[0-9]+$/.test(ctx.contest || '') ? ctx.contest : '';
    view().innerHTML = `
      ${assignment || contestId ? `<nav class="activity-returns" aria-label="活动导航">
        ${assignment ? activityReturnLink('assignment', assignment.id) : ''}
        ${contestId ? activityReturnLink('contest', contestId) : ''}
        ${assignment ? `<span class="small muted activity-return-note" title="${A.esc(assignment.title)}">
          ${A.esc(assignment.title)} · 截止 ${A.fmtDate(assignment.end_at)}</span>` : ''}
      </nav>` : ''}
      <div class="problem-workspace" id="problemWorkspace">
        <section class="card problem-statement">
          <div class="card-head problem-head">
            <div>
              <h2><span class="small muted mono">P${p.id}</span> ${A.esc(p.title)}</h2>
              <div class="flex problem-badges">
                ${A.diffBadge(p.difficulty)}
                <span class="badge problem-points">满分 ${A.esc(p.max_score ?? 100)} 分</span>
                ${p.editor ? '<span class="badge info">代码填空 / 局部实现</span>' : ''}
              </div>
            </div>
            ${A.isAdmin() ? `<div class="right"><button class="btn btn-sm" onclick="V.adminEditProblem(${p.id})">编辑题目</button></div>` : ''}
          </div>
          <div class="tabs" id="problemTabs">
            <button class="tab" data-tab="desc" onclick="V.switchTab('desc')">题目描述</button>
            <button class="tab" data-tab="mine" onclick="V.switchTab('mine')">我的评测</button>
            <button class="tab" data-tab="posts" onclick="V.switchTab('posts')">题解讨论
              ${p.discussion_unlocked ? '' : '<span class="small muted">通过解锁</span>'}</button>
          </div>
          <div class="card-body" id="pTab"></div>
        </section>
        <section class="card problem-code-panel" id="problemCodePanel">
          <div class="card-head problem-editor-head">
            <h3>代码编辑</h3>
            ${p.editor
              ? '<button type="button" class="btn btn-sm right" id="resetTemplate">恢复起始代码</button>'
              : '<button type="button" class="btn btn-sm right" onclick="V.clearCode()">清空</button>'}
          </div>
          <div class="card-body" id="problemEditor"></div>
        </section>
      </div>`;
    V._problem = p;
    V._assignment = assignment;
    V.switchTab(['mine', 'posts'].includes(ctx.tab) ? ctx.tab : 'desc');
    V.switchTab('submit');
  };

  function editorSubmitActions(problem) {
    return `<div class="flex editor-submit-actions">
      <div class="small muted editor-limits">
        <span>时间限制 ${problem.time_limit} ms</span><span>内存限制 ${problem.memory_limit} MB</span>
      </div>
      <div class="right flex editor-submit-controls">
        <span class="small muted editor-submit-shortcut">Ctrl + Enter 提交</span>
        <button type="button" class="btn btn-primary" id="submitBtn" onclick="V.doSubmit()">提交评测</button>
      </div>
    </div>`;
  }

  function editorPayload(problem) {
    if (problem.editor) {
      return {
        template_version: problem.editor.version,
        answers: Array.from(document.querySelectorAll('#problemEditor [data-region]'), (field) => field.value),
      };
    }
    const code = document.querySelector('#problemEditor .editor-area')?.value || '';
    if (code.trim()) return { code };
    A.toast('代码不能为空', 'err');
    return null;
  }

  function sampleRunPending(status) {
    return status === 'PD' || status === 'JD';
  }

  function paintSampleRun() {
    const button = document.getElementById('runSampleTests');
    if (!button) return;
    const status = sampleRun?.status;
    button.disabled = sampleRunPending(status);
    document.getElementById('sampleRunMessage').textContent = sampleRun?.error || '';
    document.querySelectorAll('[data-sample-status]').forEach((node) => {
      const entry = sampleRun?.cases?.find((item) => item.case === Number(node.dataset.sampleStatus));
      const verdict = entry?.status || status;
      node.innerHTML = verdict ? A.statusBadge(verdict) : '<span class="badge">未运行</span>';
      node.title = entry?.message || '';
      const message = node.closest('.problem-sample-meta').nextElementSibling;
      message.textContent = entry?.message || '';
      message.hidden = !message.textContent;
    });
  }

  V.runSampleTests = async function () {
    const problem = V._problem;
    const query = A.query;
    if (!problem?.samples?.length || sampleRunPending(sampleRun?.status)) return;
    const body = editorPayload(problem);
    if (!body) return;
    const run = { status: 'PD', cases: [], error: '' };
    sampleRun = run;
    paintSampleRun();
    const current = () => sampleRun === run && A.route === `/problem/${problem.id}` && A.query === query;
    const path = `/api/problems/${problem.id}/sample-runs`;
    try {
      let result = await A.post(path, body);
      const resultPath = `${path}/${encodeURIComponent(result.id)}`;
      while (current()) {
        run.status = result.status;
        run.cases = result.cases || [];
        run.error = !run.cases.length && result.message ? result.message : '';
        paintSampleRun();
        if (!sampleRunPending(run.status)) return;
        await new Promise((resolve) => setTimeout(resolve, 650));
        if (!current()) return;
        result = await A.get(resultPath);
      }
    } catch (e) {
      if (!current()) return;
      run.status = '';
      run.error = e.message;
      paintSampleRun();
    }
  };

  V.switchTab = function (t) {
    const p = V._problem;
    if (!p) return;
    if (t !== 'submit') {
      document.querySelectorAll('#problemTabs [data-tab]').forEach((el) => {
        el.classList.toggle('on', el.dataset.tab === t);
      });
    }
    const box = document.getElementById(t === 'submit' ? 'problemEditor' : 'pTab');
    if (!box) return;
    box.scrollTop = 0;
    if (t === 'posts') {
      if (p.discussion_unlocked) V.problemPosts(box, p);
      else box.innerHTML = emptyBox('通过本题后解锁题解和讨论');
      return;
    }

    if (t === 'desc') {
      box.innerHTML = `<div class="md">
        <h3 style="font-size:15px;margin-top:0">题目描述</h3>
        ${A.md(p.description)}
        <h3 style="font-size:15px">输入格式</h3>
        ${A.md(p.input_desc)}
        <h3 style="font-size:15px">输出格式</h3>
        ${A.md(p.output_desc)}
        <div class="flex problem-sample-heading">
          <h3>样例</h3>
          ${p.samples?.length ? '<button type="button" class="btn btn-primary btn-sm" id="runSampleTests" onclick="V.runSampleTests()">运行样例测评</button>' : ''}
        </div>
        ${p.samples?.length ? '<div class="small problem-sample-error" id="sampleRunMessage" role="status"></div>' : ''}
        ${(p.samples || []).map((s, i) => `
          <div class="flex problem-sample-meta">
            <strong class="small">样例 ${i + 1}</strong>
            <span data-sample-status="${i + 1}" role="status"></span>
          </div>
          <div class="small muted problem-sample-message" hidden></div>
          <div class="problem-sample">
            <div><div class="small muted" style="margin-bottom:5px">输入 #${i + 1}</div>
              <pre class="code" id="si${i}" style="min-height:46px">${A.esc(s.input)}</pre></div>
            <div><div class="small muted" style="margin-bottom:5px">输出 #${i + 1}</div>
              <pre class="code" id="so${i}" style="min-height:46px">${A.esc(s.output)}</pre></div>
          </div>`).join('') || '<p class="muted">暂无样例</p>'}
        ${p.hint ? `<h3 style="font-size:15px">提示</h3>${A.md(p.hint)}` : ''}
      </div>`;
      paintSampleRun();
    }

    if (t === 'submit') {
      if (!A.user) {
        box.innerHTML = `<div class="empty"><div class="ico">🔒</div><b>登录后才能提交代码</b>
          <p>还没有账号？注册后等管理员审核通过即可。</p>
          <div style="margin-top:14px"><a class="btn btn-primary" href="#/login?next=${encodeURIComponent(location.hash)}">去登录</a></div></div>`;
        return;
      }
      if (p.editor) {
        renderTemplateEditor(box, p);
        return;
      }
      const draft = localStorage.getItem('oj_draft_' + p.id) || '';
      box.innerHTML = `
        <div class="editor">
          <div class="editor-body">
            <div class="editor-gutter"></div>
            <div class="code-layer"><pre class="code-highlight" aria-hidden="true"></pre>
            <textarea class="editor-area" wrap="off" aria-label="Python 代码" spellcheck="false" placeholder="# 在这里写代码"></textarea></div>
          </div>
        </div>
        ${editorSubmitActions(p)}`;
      const ta = V.mountEditor(box, draft);
      ta.addEventListener('input', () => localStorage.setItem('oj_draft_' + p.id, ta.value));
    }

    if (t === 'mine') {
      box.innerHTML = '<div id="mySubs" style="padding:20px;text-align:center;color:var(--muted)">加载中…</div>';
      if (!A.user) {
        box.innerHTML = emptyBox('登录后可以查看自己的评测记录', '', '🔒');
        return;
      }
      A.get(`/api/submissions?problem_id=${p.id}&mine=1&page_size=30`).then((d) => {
        const el = document.getElementById('mySubs');
        if (!el) return;
        if (!d.items.length) { el.innerHTML = emptyBox('你还没有提交过这道题', '', '📝'); return; }
        el.innerHTML = `<div class="table-wrap"><table class="tbl">
          <thead><tr><th>#</th><th>状态</th><th class="num">得分</th><th class="num">耗时</th><th>提交时间</th></tr></thead>
          <tbody>${d.items.map((s) => `<tr class="row-link" onclick="App.go('#/submission/${s.id}')">
            <td class="mono small muted">${s.id}</td><td>${A.statusBadge(s.status)}</td>
            <td class="num">${s.score}</td><td class="num">${A.timeBadge(s.time_used)}</td>
            <td class="small muted">${A.fmtDate(s.created_at)}</td></tr>`).join('')}</tbody></table></div>`;
      });
    }
  };

  const PY_WORDS = new Set('and as assert async await break case class continue def del elif else except False finally for from global if import in is lambda match None nonlocal not or pass raise return True try while with yield'.split(' '));
  const PY_NAMES = new Set('bool dict enumerate float input int len list map max min print range reversed set sorted str sum tuple zip'.split(' '));

  function highlightPython(source) {
    const tokens = /#[^\n]*|"""[\s\S]*?(?:"""|$)|'''[\s\S]*?(?:'''|$)|"(?:\\.|[^"\\\n])*"?|'(?:\\.|[^'\\\n])*'?|\b\d+(?:\.\d+)?(?:[eE][+-]?\d+)?\b|\b[A-Za-z_]\w*\b/g;
    let html = '', at = 0;
    for (const match of source.matchAll(tokens)) {
      const token = match[0];
      const kind = token[0] === '#' ? 'comment' : token[0] === '"' || token[0] === "'" ? 'string' :
        /^[0-9]/.test(token) ? 'number' : PY_WORDS.has(token) ? 'keyword' : PY_NAMES.has(token) ? 'builtin' : '';
      html += A.esc(source.slice(at, match.index));
      html += kind ? `<span class="py-${kind}">${A.esc(token)}</span>` : A.esc(token);
      at = match.index + token.length;
    }
    return html + A.esc(source.slice(at));
  }

  function mountHighlight(field) {
    const ink = field.parentElement.querySelector('.code-highlight');
    function scroll() {
      ink.scrollTop = field.scrollTop;
      ink.scrollLeft = field.scrollLeft;
    }
    function paint() {
      ink.innerHTML = highlightPython(field.value) + '\n';
      scroll();
    }
    field.addEventListener('scroll', scroll);
    field.addEventListener('input', paint);
    paint();
  }

  V.mountEditor = function (root, initial) {
    const ta = root.querySelector('.editor-area');
    const gut = root.querySelector('.editor-gutter');
    ta.value = initial || '';
    mountHighlight(ta);
    const sync = () => {
      const n = ta.value.split('\n').length;
      gut.innerHTML = Array.from({ length: n }, (_, i) => i + 1).join('<br>');
      gut.scrollTop = ta.scrollTop;
    };
    ta.addEventListener('input', sync);
    ta.addEventListener('scroll', () => { gut.scrollTop = ta.scrollTop; });
    ta.addEventListener('keydown', (e) => {
      if (e.key === 'Tab') {
        e.preventDefault();
        const s = ta.selectionStart, en = ta.selectionEnd;
        ta.value = ta.value.slice(0, s) + '    ' + ta.value.slice(en);
        ta.selectionStart = ta.selectionEnd = s + 4;
        ta.dispatchEvent(new Event('input'));
      }
      if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') { e.preventDefault(); V.doSubmit(); }
    });
    sync();
    return ta;
  };

  function templateDraftKey(p) {
    return `oj_regions_${A.user.id}_${p.id}`;
  }

  function renderTemplateEditor(box, p) {
    const key = templateDraftKey(p);
    let draft;
    try { draft = JSON.parse(localStorage.getItem(key)); }
    catch { draft = null; }
    const saved = draft?.version === p.editor.version && Array.isArray(draft.answers) ? draft.answers : [];
    const regions = p.editor.parts.filter((part) => part.kind !== 'locked');
    const html = [];
    let line = '', index = 0;
    function flushLine() {
      html.push(`<div class="template-code-line">${line || '&#160;'}</div>`);
      line = '';
    }
    for (const part of p.editor.parts) {
      if (part.kind === 'locked') {
        part.text.split('\n').forEach((text, i) => {
          if (i) flushLine();
          line += highlightPython(text);
        });
        continue;
      }
      const i = index++;
      const text = A.esc(typeof saved[i] === 'string' ? saved[i] : part.text || '');
      if (part.kind === 'blank') {
        line += `<span class="template-blank-wrap" data-answer="${text}"><input class="input template-blank"
          data-region type="text" size="1" spellcheck="false" aria-label="第 ${i + 1} 处填空"
          placeholder="填空 ${i + 1}" value="${text}"></span>`;
      } else {
        if (line) flushLine();
        const indent = Math.min(part.indent.replace(/\t/g, '    ').length, 12);
        html.push(`<div class="template-block" style="--template-indent:${indent}ch">
          <label class="small muted" for="region-${i}">自由编辑区 ${i + 1}</label>
          <div class="code-layer code-layer-block"><pre class="code-highlight" aria-hidden="true"></pre>
          <textarea class="textarea mono" wrap="off" id="region-${i}" data-region rows="5" spellcheck="false">
${text}</textarea></div>
        </div>`);
      }
    }
    if (line) flushLine();
    box.innerHTML = `
      <div class="editor">
        <div class="template-code">${html.join('')}</div>
      </div>
      ${editorSubmitActions(p)}`;
    const fields = Array.from(box.querySelectorAll('[data-region]'));
    function save() {
      const answers = fields.map((field) => field.value);
      try { localStorage.setItem(key, JSON.stringify({ version: p.editor.version, answers })); }
      catch { /* 不影响当前提交 */ }
    }
    document.getElementById('resetTemplate').onclick = () => {
      for (const [i, field] of fields.entries()) {
        field.value = regions[i].text || '';
        field.dispatchEvent(new Event('input'));
      }
      save();
      fields[0]?.focus();
    };
    for (const field of fields) {
      field.addEventListener('input', () => {
        if (field.classList.contains('template-blank')) field.parentElement.dataset.answer = field.value;
        save();
      });
      if (field.tagName === 'TEXTAREA') mountHighlight(field);
      field.addEventListener('keydown', (event) => {
        if ((event.ctrlKey || event.metaKey) && event.key === 'Enter') {
          event.preventDefault();
          V.doSubmit();
        } else if (field.tagName === 'TEXTAREA' && event.key === 'Tab' && !event.shiftKey) {
          event.preventDefault();
          field.setRangeText('    ', field.selectionStart, field.selectionEnd, 'end');
          field.dispatchEvent(new Event('input'));
        } else if (field.tagName === 'TEXTAREA' && event.key === 'Enter' && !event.isComposing) {
          const text = field.value.slice(0, field.selectionStart).split('\n').pop();
          const indent = text.match(/^[ \t]*/)[0] + (text.trimEnd().endsWith(':') ? '    ' : '');
          event.preventDefault();
          field.setRangeText('\n' + indent, field.selectionStart, field.selectionEnd, 'end');
          field.dispatchEvent(new Event('input'));
        }
      });
    }
    const blanks = fields.filter((field) => field.classList.contains('template-blank'));
    blanks.forEach((field, i) => {
      field.addEventListener('keydown', (event) => {
        if (event.key !== 'ArrowUp' && event.key !== 'ArrowDown') return;
        if (event.isComposing || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
        const next = blanks[i + (event.key === 'ArrowUp' ? -1 : 1)];
        if (!next) return;
        event.preventDefault();
        next.focus();
      });
    });
  }

  V.clearCode = function () {
    const ta = document.querySelector('.editor-area');
    if (!ta) return;
    ta.value = '';
    ta.dispatchEvent(new Event('input'));
    ta.focus();
  };

  V.doSubmit = async function () {
    const p = V._problem;
    if (!p) return;
    const btn = document.getElementById('submitBtn');
    if (!btn || btn.disabled) return;
    const code = editorPayload(p);
    if (!code) return;
    const body = { problem_id: p.id, ...code };
    const draftKey = p.editor ? templateDraftKey(p) : 'oj_draft_' + p.id;
    btn.disabled = true;
    btn.textContent = '提交中…';
    try {
      if (A.query.contest) body.contest_id = +A.query.contest;
      if (A.query.assignment) body.assignment_id = +A.query.assignment;
      const r = await A.post('/api/submissions', body);
      if (r.status === 'VOID') A.toast('提交判定为违规（VOID）', 'err');
      else A.toast('已提交，正在评测…');
      try { localStorage.removeItem(draftKey); }
      catch { /* 已完成提交 */ }
      A.go('#/submission/' + r.id);
    } catch (e) {
      A.toast(e.message, 'err');
      if (btn) { btn.disabled = false; btn.textContent = '提交评测'; }
    }
  };

  // ============================================================ 评测列表
  V.sState = { scopeKey: '', mine: 0, status: '', keyword: '', page: 1 };
  let submissionsRequest = 0;

  function submissionScopeParams(query) {
    const scope = new URLSearchParams();
    for (const key of ['assignment_id', 'contest_id', 'period']) {
      if (query[key]) scope.set(key, query[key]);
    }
    return scope;
  }

  V.submissions = async function () {
    const scopeKey = submissionScopeParams(A.query).toString();
    if (V.sState.scopeKey !== scopeKey) V.sState = { scopeKey, mine: 0, status: '', keyword: '', page: 1 };
    A.setCrumb([{ t: '评测记录' }]);
    const st = V.sState;
    view().innerHTML = `
      <nav id="sBack" class="activity-returns" aria-label="活动导航" hidden></nav>
      <div class="page-head">
        <div><h1 id="sTitle">评测记录</h1><p id="sSummary"></p></div>
        <div class="right">
          ${A.user ? `<div class="tabs pill" id="submissionTabs" style="margin:0">
            ${[['全部', 0], ['我的', 1]].map(([label, value]) => `<button class="tab ${st.mine === value ? 'on' : ''}"
              aria-pressed="${st.mine === value}" data-mine="${value}" onclick="V.sSet('mine',${value})">${label}</button>`).join('')}
          </div>` : ''}
        </div>
      </div>
      <div class="card" style="margin-bottom:14px"><div class="card-body" style="padding:12px 16px">
        <div class="filter-bar">
          <select class="select filter-select" aria-label="评测状态筛选" onchange="V.sSet('status',this.value)">
            <option value="">全部状态</option>
            ${Object.entries({ AC: '通过', WA: '答案错误', VOID: '违规（VOID）', TLE: '超时', MLE: '超出内存限制', RE: '运行错误', CE: '语法错误', OLE: '输出超限', SE: '系统错误', PD: '等待评测', JD: '评测中' }).map(([k, label]) =>
              `<option value="${k}" ${st.status === k ? 'selected' : ''}>${label}</option>`).join('')}
          </select>
          ${A.isAdmin() ? `<div class="search-box filter-search">${A.icon('search', 15)}
            <input class="input" placeholder="搜索姓名 / 昵称 / UID" value="${A.esc(st.keyword)}"
              onkeydown="if(event.key==='Enter')V.sSet('keyword',this.value)"></div>` : ''}
          <button class="btn btn-ghost btn-sm" onclick="location.reload()">刷新</button>
        </div>
      </div></div>
      <div class="card"><div id="slist"></div></div>`;
    await V.loadSubs();
  };

  V.sSet = function (k, v) {
    V.sState[k] = v;
    V.sState.page = 1;
    if (k === 'mine') {
      A.preserveTabScroll();
      document.querySelectorAll('#submissionTabs [data-mine]').forEach((tab) => {
        const active = Number(tab.dataset.mine) === v;
        tab.classList.toggle('on', active);
        tab.setAttribute('aria-pressed', String(active));
      });
    }
    return V.loadSubs();
  };
  V.sPage = function (p) { V.sState.page = p; V.loadSubs(); };

  V.loadSubs = async function () {
    const st = V.sState;
    const box = document.getElementById('slist');
    if (!box) return;
    const request = ++submissionsRequest;
    box.setAttribute('aria-busy', 'true');
    if (!box.hasChildNodes()) box.innerHTML = '<div style="padding:40px;text-align:center;color:var(--muted)">加载中…</div>';
    const qs = new URLSearchParams(st.scopeKey);
    qs.set('page', st.page);
    qs.set('page_size', 25);
    if (st.mine) qs.set('mine', 1);
    if (st.status) qs.set('status', st.status);
    if (st.keyword) qs.set('keyword', st.keyword);
    let d;
    try {
      d = await A.get('/api/submissions?' + qs.toString());
    } catch (e) {
      if (box.isConnected && request === submissionsRequest) {
        box.setAttribute('aria-busy', 'false');
        box.innerHTML = emptyBox('评测记录加载失败', e.message);
      }
      return;
    }
    if (!box.isConnected || request !== submissionsRequest) return;
    box.setAttribute('aria-busy', 'false');
    const scope = d.scope;
    const range = A.submissionPeriods[qs.get('period')];
    const name = scope ? `${scope.title} · 评测记录` : range ? '最近提交' : '评测记录';
    const description = scope ? `${scope.kind === 'contest' ? '竞赛' : '作业'}评测记录`
      : range ? '平台提交记录' : '平台全部提交记录';
    document.getElementById('sTitle').textContent = name;
    document.getElementById('sSummary').textContent = range ? `${description} · 最近 ${range}` : description;
    if (scope) {
      const href = `#/${scope.kind}/${scope.id}`;
      const back = document.getElementById('sBack');
      if (back.hidden) {
        back.innerHTML = activityReturnLink(scope.kind, scope.id);
        back.hidden = false;
      }
      A.setCrumb([{ t: scope.title, href }, { t: '评测记录' }]);
    } else if (range && A.isAdmin()) {
      A.setCrumb([{ t: '概览', href: `#/admin?tab=overview&period=${encodeURIComponent(qs.get('period'))}` }, { t: '最近提交' }]);
    }
    if (!d.items.length) { box.innerHTML = emptyBox('暂无记录', '', '📭'); return; }
    box.innerHTML = `
      <div class="table-wrap"><table class="tbl">
        <thead><tr><th style="width:70px">#</th><th style="width:130px">状态</th><th>题目</th><th>用户</th>
          <th class="num" style="width:70px">得分</th><th class="num" style="width:90px">耗时</th><th class="num" style="width:140px">提交时间</th></tr></thead>
        <tbody>${d.items.map((s) => {
          const href = A.esc(`#/submission/${s.id}${st.scopeKey ? '?' + st.scopeKey : ''}`);
          return `<tr class="row-link" onclick="App.go('${href}')">
          <td class="mono small"><a href="${href}" onclick="event.stopPropagation()">${s.id}</a></td>
          <td>${A.statusBadge(s.status)}</td>
          <td><span class="cell-title">${A.esc(s.problem_title)}</span>
            ${s.contest_id ? `<span class="badge" style="margin-left:6px">比赛</span>` : ''}
            ${s.assignment_id ? `<span class="badge primary" style="margin-left:6px">作业</span>` : ''}</td>
          <td class="small">${A.esc(s.display_name)}</td>
          <td class="num small">${s.score}</td>
          <td class="num">${A.timeBadge(s.time_used)}</td>
          <td class="num small muted">${A.fmtDate(s.created_at)}</td>
        </tr>`;
        }).join('')}</tbody></table></div>
      ${pager(d.total, d.page, d.page_size, 'V.sPage')}`;
  };

  // ============================================================ 评测详情
  V.submission = async function (id) {
    const query = A.query;
    const route = `/submission/${id}`;
    const s = await A.get('/api/submissions/' + id);
    if (A.route !== route || A.query !== query) return;
    const scope = submissionScopeParams(query).toString();
    A.setCrumb([{ t: '评测记录', href: '#/submissions' + (scope ? '?' + scope : '') }, { t: '#' + s.id }]);
    const isVoid = s.status === 'VOID';
    const cls = { AC: 'v-ac', WA: 'v-wa', VOID: 'v-wa', TLE: 'v-tle', MLE: 'v-tle', RE: 'v-re' }[s.status] || 'v-ce';
    const big = { AC: '🎉', WA: '❌', VOID: '⚠️', TLE: '⏱️', MLE: '⚠️', RE: '💥', CE: '🧩', PD: '⌛', JD: '⌛', SE: '🛠️' }[s.status] || '❔';
    const label = (A.statusBadge(s.status).match(/>([^<]+)</) || [0, s.status])[1];
    const unit = s.score_mode === 'blanks' || isVoid ? '填空' : '测试点';
    const passed = (s.detail || []).filter((x) => x.status === 'AC').length;

    view().innerHTML = `
      <div class="verdict ${cls}" style="margin-bottom:16px">
        <div class="big">${big}</div>
        <div class="verdict-main">
          <h2>${A.esc(label)}</h2>
          <div class="sub">提交 #${s.id} · ${A.esc(s.problem_title)} · ${A.esc(s.user.display_name)} · ${A.fmtDate(s.created_at)}</div>
        </div>
        <div class="verdict-score">
          <div style="font-size:22px;font-weight:700;letter-spacing:-.02em">${A.esc(s.score)}<span style="font-size:13px;color:var(--muted)"> / ${A.esc(s.max_score ?? 100)}</span></div>
          ${isVoid ? '' : `<div class="small muted">${passed} / ${s.detail_count} ${unit}通过 · ${s.time_used} ms</div>`}
        </div>
      </div>

      <div class="split">
        <div style="display:flex;flex-direction:column;gap:16px">
          ${s.message ? `<div class="card"><div class="card-head"><h3>评测信息</h3></div>
            <div class="card-body"><pre class="code" style="border:0;background:var(--bg-soft);padding:0">${A.esc(s.message)}</pre></div></div>` : ''}
          <div class="card">
            <div class="card-head"><h3>${unit}结果</h3>
              <div class="right"><span class="small muted">${s.detail_count} 个${unit}</span></div></div>
            <div class="card-body" style="padding:8px 18px 14px">
              ${(s.detail || []).length ? s.detail.map((c) => `
                <div class="case-row">
                  <span class="no">${unit} ${c.case}</span>
                  ${A.statusBadge(c.status)}
                  ${c.max_score != null ? `<span class="small case-points">${A.esc(c.score)} / ${A.esc(c.max_score)} 分</span>` : ''}
                  <span class="mono small muted">${c.time} ms</span>
                  <span class="msg" title="${A.esc(c.message || '')}">${A.esc(c.message || '')}</span>
                </div>`).join('') : `<div class="empty" style="padding:26px"><div class="ico">${s.status === 'PD' || s.status === 'JD' ? '⌛' : '📭'}</div>
                <b>${s.status === 'PD' || s.status === 'JD' ? '正在排队评测…' : '没有评测明细'}</b>
                <p>${s.status === 'PD' || s.status === 'JD' ? '页面会在 2 秒后自动刷新' : ''}</p></div>`}
            </div>
          </div>

          <div class="card">
            <div class="card-head"><h3>源代码</h3>
              <div class="right">
                ${s.code ? `<button class="btn btn-sm btn-ghost" onclick="App.copySel('#codeBlock')">复制</button>` : ''}
                ${A.isAdmin() && !isVoid ? `<button class="btn btn-sm" onclick="V.rejudge(${s.id})">重新评测</button>` : ''}
              </div>
            </div>
            <div class="card-body" style="padding:0">
              ${s.code ? `<pre class="code" id="codeBlock" style="border:0;border-radius:0 0 14px 14px">${highlightPython(s.code)}</pre>`
                : `<div class="empty" style="padding:34px"><div class="ico">🔒</div><b>代码不可见</b><p>${A.esc(s.code_hidden || '')}</p></div>`}
            </div>
          </div>
        </div>

        <div class="sticky" style="display:flex;flex-direction:column;gap:16px">
          <div class="card"><div class="card-head"><h3>详情</h3></div>
            <div class="card-body" style="padding:10px 16px 14px">
              <div class="kv"><span>题目</span>${s.difficulty !== null ? `<a href="#/problem/${s.problem_id}">${A.esc(s.problem_title)}</a>` : `<b>${A.esc(s.problem_title)}</b>`}</div>
              <div class="kv"><span>难度</span>${s.difficulty !== null ? A.diffBadge(s.difficulty) : '—'}</div>
              <div class="kv"><span>提交者</span><b>${A.esc(s.user.display_name)}</b></div>
              <div class="kv"><span>语言</span><b>Python 3</b></div>
              <div class="kv"><span>最长耗时</span><b>${s.time_used} ms</b></div>
              ${s.contest_title ? `<div class="kv"><span>竞赛</span><a href="#/contest/${s.contest_id}">${A.esc(s.contest_title)}</a></div>` : ''}
              ${s.assignment_id ? `<div class="kv"><span>作业</span><a href="#/assignment/${s.assignment_id}">查看作业</a></div>` : ''}
              <div class="kv"><span>提交于</span><b class="small">${A.fmtDate(s.created_at)}</b></div>
              <div class="kv"><span>评测于</span><b class="small">${A.fmtDate(s.judged_at)}</b></div>
            </div>
          </div>
        </div>
      </div>`;

    if (s.status === 'PD' || s.status === 'JD') {
      setTimeout(() => { if (A.route === route && A.query === query) V.submission(id); }, 1800);
    }
  };

  V.rejudge = async function (id) {
    if (!(await A.confirm('重新评测会清空当前结果并重新运行全部测试点，确定吗？'))) return;
    await A.post('/api/submissions/' + id + '/rejudge');
    A.toast('已加入评测队列');
    setTimeout(() => { if (A.route === `/submission/${id}`) V.submission(id); }, 900);
  };

  function activitySubmissionLink(kind, id, buttonStyle = 'btn-sm') {
    return `<a class="btn ${buttonStyle}" href="#/submissions?${kind}_id=${id}">评测记录</a>`;
  }

  // ============================================================ 竞赛
  const CSTAT = { upcoming: ['未开始', 'info'], running: ['进行中', 'ok'], ended: ['已结束', ''] };
  const contestKinds = {
    acm: { name: 'ACM 赛制', ranking: '按通过题数，罚时少者优先' },
    ioi: { name: 'IOI 赛制', ranking: '每题取最高分，按总分排名' },
    oi: { name: 'OI 赛制', ranking: '每题取最后一次有效评测得分，按总分排名' },
  };

  V.contests = async function () {
    A.setCrumb([{ t: '竞赛' }]);
    const query = A.query;
    const list = await A.get('/api/contests');
    if (A.route !== '/contests' || A.query !== query) return;
    const isAdmin = A.isAdmin();
    view().innerHTML = `
      <div class="page-head">
        <div><h1>竞赛</h1><p>限时比赛，赛后自动生成排名。${isAdmin ? '' : '比赛中提交不计入题目首杀积分。'}</p></div>
        <div class="right">${isAdmin ? '<button class="btn btn-primary" onclick="V.adminNewContest()">+ 创建竞赛</button>' : ''}</div>
      </div>
      ${list.length ? `<div class="grid grid-2">${list.map((c) => {
        const [txt, cls] = CSTAT[c.status] || ['', ''];
        return `<div class="card card-hover" style="cursor:pointer" onclick="App.go('#/contest/${c.id}')">
          <div class="card-body">
            <div class="flex" style="margin-bottom:8px">
              <span class="badge ${cls}">${txt}</span>
              <span class="badge">${contestKinds[c.kind]?.name || ''}</span>
              ${isAdmin && !c.visible ? '<span class="badge warn">隐藏</span>' : ''}
              ${c.need_password ? '<span class="badge warn">🔑 需密码</span>' : ''}
              <span class="right small muted">${c.problem_count} 题 · ${c.participants} 人</span>
            </div>
            <h3 style="font-size:16px;margin-bottom:6px">${A.esc(c.title)}</h3>
            <p class="small muted" style="margin:0 0 10px;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden">
              ${A.esc((c.description || '').replace(/[#*`>]/g, '').slice(0, 110))}</p>
            <div class="flex small muted">
              ${A.icon('clock', 14)}
              <span>${A.fmtDate(c.start_at)} → ${A.fmtDate(c.end_at)}</span>
              ${c.status === 'running' ? `<span class="right countdown" style="color:var(--amber)" data-cd="${c.end_at}">${A.hms(c.end_at)}</span>` : ''}
            </div>
            ${isAdmin || (c.visible && c.status !== 'upcoming') ? `<div class="flex module-card-actions" onclick="event.stopPropagation()">
              ${activitySubmissionLink('contest', c.id)}
              ${isAdmin ? `
              <button type="button" class="btn btn-sm" onclick="V.adminEditContest(${c.id})">编辑</button>
              <a class="btn btn-sm" href="/api/admin/export/grades?scope=contest&amp;id=${c.id}">导出排名</a>
              <button type="button" class="btn btn-sm btn-ghost" style="color:var(--red)" onclick="V.adDelContest(${c.id})">删除</button>` : ''}
            </div>` : ''}
          </div>
        </div>`;
      }).join('')}</div>` : `<div class="card"><div class="card-body">${emptyBox('暂无竞赛', '等管理员发布比赛吧', '🏁')}</div></div>`}`;
  };

  V.contest = async function (id) {
    const route = A.route;
    const query = A.query;
    const c = await A.get('/api/contests/' + id);
    if (A.route !== route || A.query !== query) return;
    A.setCrumb([{ t: '竞赛', href: '#/contests' }, { t: c.title }]);
    const [txt, cls] = CSTAT[c.status] || ['', ''];
    const tab = V.cTab || 'problems';
    const isAdmin = A.isAdmin();
    const canViewSubmissions = isAdmin || (c.visible && c.started);

    view().innerHTML = `
      <div class="card activity-detail">
        <div class="card-body">
          ${activityTimer(c, 'contest')}
          <div class="flex activity-detail-meta">
            <span class="badge ${cls}" data-activity-status>${txt}</span>
            <span class="badge">${contestKinds[c.kind]?.name || ''}</span>
            <span class="badge">${c.problem_count} 道题</span>
            <span class="badge">${c.participants} 人参赛</span>
            ${c.joined ? '<span class="badge primary">已报名</span>' : ''}
          </div>
          <h1>${A.esc(c.title)}</h1>
          <div class="activity-detail-footer">
            <div class="activity-detail-date small">${A.icon('clock', 14)}
              <span>${A.fmtDate(c.start_at)} → ${A.fmtDate(c.end_at)}</span></div>
            <div class="activity-detail-actions">
              <button type="button" class="btn btn-primary" onclick="V.joinContest(${c.id})" ${c.joined ? 'disabled' : ''}>
                ${c.joined ? '✓ 已报名' : '报名参赛'}</button>
              ${canViewSubmissions ? `<div class="flex">
                ${activitySubmissionLink('contest', c.id, '')}
                ${isAdmin ? `<button type="button" class="btn" onclick="V.adminEditContest(${c.id})">编辑竞赛</button>` : ''}
              </div>` : ''}
            </div>
          </div>
          ${c.description ? `<section class="activity-detail-description"><h2>竞赛说明</h2>
            <div class="md">${A.md(c.description)}</div></section>` : ''}
        </div>
      </div>

      <div class="tabs" id="contestTabs">
        <button class="tab ${tab === 'problems' ? 'on' : ''}" onclick="V.cSwitch('problems')">题目列表</button>
        <button class="tab ${tab === 'standings' ? 'on' : ''}" onclick="V.cSwitch('standings')">实时排名</button>
      </div>
      <div id="cBody"></div>`;

    V._contest = c;
    V.updateActivityTimers();
    V.cSwitch(tab);
  };

  V.cSwitch = function (t) {
    A.preserveTabScroll();
    V.cTab = t;
    document.querySelectorAll('#contestTabs .tab').forEach((el, i) => el.classList.toggle('on', ['problems', 'standings'][i] === t));
    const box = document.getElementById('cBody');
    const c = V._contest;
    if (!box || !c) return;
    const isAcm = c.kind === 'acm';

    if (t === 'problems') {
      if (!c.started) {
        box.innerHTML = `<div class="card"><div class="card-body">${emptyBox('比赛尚未开始', '开始后题目才会公开（' + A.fmtDate(c.start_at) + '）', '⏳')}</div></div>`;
        return;
      }
      box.innerHTML = `<div class="card"><div class="table-wrap"><table class="tbl">
        <thead><tr><th style="width:70px">题号</th><th>题目</th><th style="width:130px">难度</th>
          ${isAcm ? '' : '<th class="num">满分</th><th class="num">我的得分</th>'}
          <th style="width:120px">我的状态</th><th class="num" style="width:90px"></th></tr></thead>
        <tbody>${c.problems.map((p) => `<tr class="row-link" onclick="App.go('#/problem/${p.problem_id}?contest=${c.id}')">
          <td><b class="mono">${p.alias}</b></td>
          <td class="cell-title">${A.esc(p.title)}</td>
          <td>${A.diffBadge(p.difficulty)}</td>
          ${isAcm ? '' : `<td class="num">${A.esc(p.max_score ?? '—')}</td>
            <td class="num">${p.my && !['PD', 'JD', 'VOID'].includes(p.my.status) ? A.esc(p.my.score) : '—'}</td>`}
          <td>${p.my ? A.statusBadge(p.my.status) : '<span class="badge">未提交</span>'}</td>
          <td class="num"><span class="btn btn-sm btn-primary" style="pointer-events:none">去做题</span></td>
        </tr>`).join('') || `<tr><td colspan="${isAcm ? 5 : 7}">${emptyBox('这场比赛还没有题目')}</td></tr>`}</tbody></table></div></div>`;
    }

    if (t === 'standings') {
      const sb = c.standings || [];
      const aliases = c.problems.map((p) => p.alias);
      box.innerHTML = `
        <div class="card">
          <div class="card-head"><h3>排名（${contestKinds[c.kind]?.ranking || '按总分'}）</h3>
            <div class="right small muted">共 ${sb.length} 人</div></div>
          ${sb.length ? `<div class="table-wrap"><table class="tbl">
            <thead><tr><th style="width:64px">名次</th><th>选手</th>
              <th class="center" style="width:80px">${isAcm ? '通过' : '总分'}</th>
              <th class="num" style="width:90px">${isAcm ? '罚时' : 'AC'}</th>
              ${aliases.map((a) => `<th class="center" style="width:52px">${a}</th>`).join('')}
            </tr></thead>
            <tbody>${sb.map((r) => `<tr>
              <td><span class="medal ${r.rank <= 3 ? 'm' + r.rank : ''}">${r.rank}</span></td>
              <td class="cell-title">${A.esc(r.user.display_name)}</td>
              <td class="center"><b>${isAcm ? r.solved : A.esc(r.score)}</b></td>
              <td class="num small muted">${isAcm ? r.penalty : r.solved}</td>
              ${aliases.map((a) => {
                const cell = r.problems[a] || {};
                if (isAcm) {
                  const st = cell.status;
                  return `<td class="center">${st === 'AC' ? '<span class="st-cell ac">✓</span>' : st === 'WA' ? '<span class="st-cell wa">✗</span>' : '<span class="st-cell zero">·</span>'}</td>`;
                }
                const style = cell.accepted ? 'ac' : cell.verdict ? 'wa' : 'zero';
                return `<td class="center"><span class="st-cell contest-score ${style}">${cell.verdict ? A.esc(cell.status) : '·'}</span></td>`;
              }).join('')}
            </tr>`).join('')}</tbody></table></div>`
            : `<div class="card-body">${emptyBox('还没有人提交', '', '🏅')}</div>`}
        </div>`;
    }
  };

  V.joinContest = async function (id) {
    if (!A.requireLogin()) return;
    const route = A.route;
    const c = V._contest;
    let password = '';
    if (c && c.need_password) {
      password = await A.prompt({ title: '输入比赛密码', label: '比赛密码', placeholder: '由管理员提供' });
      if (password === null) return;
    }
    try {
      await A.post('/api/contests/' + id + '/register', { password });
      A.toast('报名成功，加油！');
      if (A.route === route) await V.contest(id);
    } catch (e) { A.toast(e.message, 'err'); }
  };

  // ============================================================ 作业
  const ASTAT = { upcoming: ['未开始', 'info'], running: ['进行中', 'ok'], ended: ['已截止', 'err'] };

  function assignmentCompletion(a) {
    return `<strong class="assignment-completion" title="已完成题数">${a.solved}<span class="muted">/${a.problem_count}</span></strong>`;
  }

  function activityTimer(activity, kind) {
    const start = activity.start_ts != null ? activity.start_ts * 1000 : new Date(String(activity.start_at).replace(' ', 'T')).getTime();
    const end = activity.end_ts != null ? activity.end_ts * 1000 : new Date(String(activity.end_at).replace(' ', 'T')).getTime();
    const name = kind === 'contest' ? '竞赛' : '作业';
    return `<div class="activity-timer" data-activity-timer="${kind}" data-start="${start}" data-end="${end}">
      <div class="flex small activity-time-label"><span data-activity-time-label>剩余时间</span><span class="right" data-activity-time></span></div>
      <div class="progress" role="progressbar" aria-label="${name}剩余时间"><i></i></div>
    </div>`;
  }

  V.updateActivityTimers = function () {
    const now = Date.now();
    document.querySelectorAll('[data-activity-timer]').forEach((timer) => {
      const start = Number(timer.dataset.start);
      const end = Number(timer.dataset.end);
      const valid = Number.isFinite(start) && Number.isFinite(end) && start < end;
      const bar = timer.querySelector('.progress');
      const time = timer.querySelector('[data-activity-time]');
      bar.hidden = !valid;
      if (!valid) {
        time.textContent = '—';
        return;
      }
      const state = now < start ? 'upcoming' : now < end ? 'running' : 'ended';
      const pct = Math.max(0, Math.min(100, (end - now) / (end - start) * 100));
      const timeLabel = state === 'upcoming' ? '距开始' : '剩余时间';
      bar.firstElementChild.style.width = pct.toFixed(2) + '%';
      bar.setAttribute('aria-valuenow', Math.round(pct));
      timer.querySelector('[data-activity-time-label]').textContent = timeLabel;
      time.textContent = A.hms(state === 'upcoming' ? start : end);
      bar.setAttribute('aria-valuetext', `${timeLabel} ${time.textContent}`);
      const badge = timer.closest('.card').querySelector('[data-activity-status]');
      const [label, style] = (timer.dataset.activityTimer === 'contest' ? CSTAT : ASTAT)[state];
      badge.textContent = label;
      badge.className = 'badge ' + style;
    });
  };

  V.assignments = async function () {
    A.setCrumb([{ t: '作业' }]);
    const query = A.query;
    const list = await A.get('/api/assignments');
    if (A.route !== '/assignments' || A.query !== query) return;
    const isAdmin = A.isAdmin();
    view().innerHTML = `
      <div class="page-head">
        <div><h1>作业</h1><p>${isAdmin ? '查看作业及完成情况' : '老师布置的练习，截止前完成全部题目可获得额外积分'}</p></div>
        <div class="right">${isAdmin ? '<button class="btn btn-primary" onclick="V.adminNewAssignment()">+ 布置作业</button>' : ''}</div>
      </div>
      ${list.length ? `<div class="grid grid-2">${list.map((a) => {
        const [txt, cls] = ASTAT[a.status] || ['', ''];
        return `<div class="card card-hover" style="cursor:pointer" onclick="App.go('#/assignment/${a.id}')">
          <div class="card-body">
            <div class="flex assignment-card-meta">
              ${assignmentCompletion(a)}
              <span class="badge ${cls}" data-activity-status>${txt}</span>
              ${isAdmin && !a.visible ? '<span class="badge warn">隐藏</span>' : ''}
              <span class="badge" style="background:var(--amber-soft);color:var(--amber)">${isAdmin ? '学生奖励 ' : ''}+${a.reward} 积分</span>
              ${a.class_ids?.length || a.class_names?.length
                ? `<span class="badge info assignment-audience" title="${A.esc(a.audience)}">${A.esc(a.class_names?.[0] || a.audience)}${a.class_names?.length > 1 ? ' 等 ' + a.class_names.length + ' 个班' : ''}</span>`
                : '<span class="badge">全体</span>'}
            </div>
            <h3 style="font-size:16px;margin-bottom:6px">${A.esc(a.title)}</h3>
            <p class="small muted" style="margin:0 0 12px">截止 ${A.fmtDate(a.end_at)}</p>
            ${activityTimer(a, 'assignment')}
            <div class="flex module-card-actions" onclick="event.stopPropagation()">
              ${activitySubmissionLink('assignment', a.id)}
              ${isAdmin ? `
              <button type="button" class="btn btn-sm" onclick="V.adminEditAssignment(${a.id})">编辑</button>
              <a class="btn btn-sm" href="/api/admin/export/grades?scope=assignment&amp;id=${a.id}">导出成绩</a>
              <button type="button" class="btn btn-sm btn-ghost" style="color:var(--red)" onclick="V.adDelAssignment(${a.id})">删除</button>` : ''}
            </div>
          </div>
        </div>`;
      }).join('')}</div>` : `<div class="card"><div class="card-body">${emptyBox('暂无作业', '老师还没布置作业', '📚')}</div></div>`}`;
    V.updateActivityTimers();
  };

  V.assignment = async function (id) {
    const route = A.route;
    const query = A.query;
    const a = await A.get('/api/assignments/' + id);
    if (A.route !== route || A.query !== query) return;
    A.setCrumb([{ t: '作业', href: '#/assignments' }, { t: a.title }]);
    const [txt, cls] = ASTAT[a.status] || ['', ''];
    const isAdmin = A.isAdmin();

    view().innerHTML = `
      <div class="card activity-detail">
        <div class="card-body">
          ${activityTimer(a, 'assignment')}
          <div class="flex activity-detail-meta">
            ${assignmentCompletion(a)}
            <span class="badge ${cls}" data-activity-status>${txt}</span>
            ${isAdmin ? '' : `<span class="badge" style="background:var(--amber-soft);color:var(--amber)">完成后 +${a.reward} 积分</span>`}
            ${(a.class_names && a.class_names.length)
              ? `<span class="badge info assignment-audience">下发：${A.esc(a.audience)}</span>`
              : '<span class="badge">全体学生</span>'}
          </div>
          <h1>${A.esc(a.title)}</h1>
          <div class="activity-detail-footer">
            <div class="activity-detail-date small">${A.icon('clock', 14)} <span>截止 ${A.fmtDate(a.end_at)}</span></div>
            <div class="activity-detail-actions">
              ${activitySubmissionLink('assignment', a.id, 'btn-primary')}
              ${isAdmin ? `<button type="button" class="btn" onclick="V.adminEditAssignment(${a.id})">编辑作业</button>` : ''}
            </div>
          </div>
          ${a.description ? `<section class="activity-detail-description"><h2>作业说明</h2>
            <div class="md">${A.md(a.description)}</div></section>` : ''}
        </div>
      </div>

      <div class="card" style="margin-bottom:16px">
        <div class="card-head"><h3>题目列表</h3></div>
        <div class="table-wrap"><table class="tbl">
          <thead><tr><th style="width:56px">#</th><th>题目</th><th style="width:130px">难度</th>
            <th style="width:110px">状态</th><th class="num" style="width:100px"></th></tr></thead>
          <tbody>${a.problems.map((p, i) => `<tr>
            <td class="muted">${i + 1}</td>
            <td class="cell-title">${A.esc(p.title)}</td>
            <td>${A.diffBadge(p.difficulty)}</td>
            <td>${p.my ? A.statusBadge(p.my.status) : '<span class="badge">未提交</span>'}</td>
            <td class="num"><a class="btn btn-sm btn-primary" href="#/problem/${p.problem_id}?assignment=${a.id}">去做题</a></td>
          </tr>`).join('')}</tbody></table></div>
      </div>

      ${a.progress ? `<div class="card">
        <div class="card-head"><h3>完成情况</h3>
          <div class="right small muted">${a.progress.length} 名学生</div></div>
        <div class="table-wrap"><table class="tbl">
          <thead><tr>${isAdmin ? '<th>UID</th>' : ''}<th>昵称</th>${isAdmin ? '<th>姓名</th>' : ''}
            <th class="center" style="width:100px">完成</th>
            ${a.problems.map((p, i) => `<th class="center" style="width:54px">${i + 1}</th>`).join('')}</tr></thead>
          <tbody>${a.progress.map((r) => `<tr>
            ${isAdmin ? `<td class="mono">${A.esc(r.user.uid || '—')}</td>` : ''}
            <td class="cell-title">${A.esc(r.user.display_name)}</td>
            ${isAdmin ? `<td>${A.esc(r.user.real_name || '—')}</td>` : ''}
            <td class="center"><b>${r.solved}</b><span class="muted">/${r.total}</span></td>
            ${a.problems.map((p) => `<td class="center">${r.cells[p.problem_id] ? '<span class="st-cell ac">✓</span>' : '<span class="st-cell zero">·</span>'}</td>`).join('')}
          </tr>`).join('')}</tbody></table></div>
      </div>` : ''}`;
    V.updateActivityTimers();
  };

  // ============================================================ 登录 / 注册
  V.login = async function () {
    A.setCrumb([{ t: '登录' }]);
    const next = A.query.next?.startsWith('#/') ? A.query.next : '#/';
    view().innerHTML = `
      <div class="auth-wrap"><div class="auth-card">
        <div class="auth-logo">
          <span class="brand-mark">✦</span>
          <h1>${A.esc((A.meta && A.meta.settings.site_name) || '星火 OJ')}</h1>
          <p>登录后即可提交代码、参赛和做作业</p>
        </div>
        <div class="card"><div class="card-body" style="padding:22px">
          <div class="field"><label class="label" for="lgUser">登录账号</label>
            <input class="input" id="lgUser" autocomplete="username" placeholder="请输入 UID 或账号"></div>
          <div class="field"><label class="label" for="lgPass">密码</label>
            <input class="input" id="lgPass" type="password" autocomplete="current-password" placeholder="请输入密码"></div>
          <button class="btn btn-primary btn-block btn-lg" onclick="V.doLogin()">登录</button>
          <div class="flex small muted" style="justify-content:space-between;margin-top:14px">
            <span>还没有账号？<a href="#/register">立即注册</a></span>
            <a href="#/" class="muted">返回首页</a>
          </div>
        </div></div>
      </div></div>`;
    const el = document.getElementById('lgUser');
    if (el) el.focus();
    ['lgUser', 'lgPass'].forEach((id) => {
      const n = document.getElementById(id);
      if (n) n.addEventListener('keydown', (e) => { if (e.key === 'Enter') V.doLogin(); });
    });
    V._loginNext = next;
  };

  V.doLogin = async function () {
    const uid = document.getElementById('lgUser').value.trim();
    const p = document.getElementById('lgPass').value;
    if (!uid || !p) return A.toast('请输入账号和密码', 'err');
    try {
      const r = await A.post('/api/auth/login', { uid, password: p });
      A.setUser(r.user);
      A.toast('欢迎回来，' + r.user.display_name);
      A.go(V._loginNext || '#/', true);
      location.reload();
    } catch (e) { A.toast(e.message, 'err'); }
  };

  V.register = async function () {
    A.setCrumb([{ t: '注册' }]);
    const s = A.meta ? A.meta.settings : {};
    if (!s.registration_open) {
      view().innerHTML = `<div class="auth-wrap"><div class="auth-card"><div class="card"><div class="card-body">
        ${emptyBox('当前未开放注册', '请联系管理员开通账号', '🔒')}
        <div style="text-align:center"><a class="btn" href="#/login">返回登录</a></div>
      </div></div></div></div>`;
      return;
    }
    view().innerHTML = `
      <div class="auth-wrap"><div class="auth-card">
        <div class="auth-logo">
          <span class="brand-mark">✦</span>
          <h1>申请账号</h1>
          <p>${s.auto_approve ? '注册后可直接登录' : '提交申请后需要管理员审核通过才能登录'}</p>
        </div>
        <div class="card"><div class="card-body" style="padding:22px">
          <div class="field"><label class="label" for="rgUser">UID <span class="req">*</span></label>
            <input class="input" id="rgUser" maxlength="64" autocomplete="username" placeholder="请输入教师分配的 UID">
            <div class="hint">登录用，注册后不可修改</div></div>
          <div class="field"><label class="label" for="rgRealName">真实姓名 <span class="req">*</span></label>
            <input class="input" id="rgRealName" maxlength="20" autocomplete="name" placeholder="请输入真实姓名"></div>
          <div class="field"><label class="label" for="rgName">昵称</label>
            <input class="input" id="rgName" maxlength="20" placeholder="选填，留空时自动生成"></div>
          <div class="form-grid">
            <div class="field"><label class="label">密码 <span class="req">*</span></label>
              <input class="input" id="rgPass" type="password" placeholder="至少 6 位"></div>
            <div class="field"><label class="label">确认密码 <span class="req">*</span></label>
              <input class="input" id="rgPass2" type="password" placeholder="再输一次"></div>
          </div>
          <div class="field"><label class="label">邮箱</label>
            <input class="input" id="rgMail" placeholder="选填，方便老师联系你"></div>
          <button class="btn btn-primary btn-block btn-lg" onclick="V.doRegister()">提交注册申请</button>
          <div class="small muted" style="text-align:center;margin-top:14px">已有账号？<a href="#/login">直接登录</a></div>
        </div></div>
      </div></div>`;
  };

  V.doRegister = async function () {
    const uid = document.getElementById('rgUser').value.trim();
    const real_name = document.getElementById('rgRealName').value.trim();
    const display_name = document.getElementById('rgName').value.trim();
    const password = document.getElementById('rgPass').value;
    const password2 = document.getElementById('rgPass2').value;
    const email = document.getElementById('rgMail').value.trim();
    if (!uid || !real_name) return A.toast('请填写 UID 和真实姓名', 'err');
    if (password !== password2) return A.toast('两次输入的密码不一致', 'err');
    try {
      const r = await A.post('/api/auth/register', { uid, real_name, password, display_name, email });
      A.toast(r.message);
      V._regDone = true;
      setTimeout(() => A.go('#/login'), 1200);
    } catch (e) { A.toast(e.message, 'err'); }
  };
})();
