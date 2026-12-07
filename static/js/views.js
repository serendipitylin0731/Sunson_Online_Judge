/* ============================================================
   星火 OJ — 页面视图（一）：首页 / 题库 / 题目 / 评测 / 竞赛 / 作业 / 登录
   ============================================================ */
(function () {
  'use strict';
  const A = App, V = window.V;
  const view = () => document.getElementById('view');

  function statCard(ico, value, label) {
    return `<div class="stat"><div class="ico">${A.icon(ico, 19)}</div>
      <div><b>${value}</b><span>${label}</span></div></div>`;
  }
  function emptyBox(txt, sub, ico) {
    return `<div class="empty"><div class="ico">${ico || '📭'}</div><b>${A.esc(txt)}</b>
      ${sub ? `<p>${A.esc(sub)}</p>` : ''}</div>`;
  }
  function pager(total, page, size, fn) {
    const pages = Math.max(1, Math.ceil(total / size));
    if (pages <= 1) return `<div class="pager"><span class="info">共 ${total} 条</span></div>`;
    let btns = '';
    const start = Math.max(1, page - 2), end = Math.min(pages, start + 4);
    for (let i = start; i <= end; i++) btns += `<button class="${i === page ? 'on' : ''}" onclick="${fn}(${i})">${i}</button>`;
    return `<div class="pager">
      <button ${page <= 1 ? 'disabled' : ''} onclick="${fn}(${page - 1})">上一页</button>
      ${btns}
      <button ${page >= pages ? 'disabled' : ''} onclick="${fn}(${page + 1})">下一页</button>
      <span class="info">共 ${total} 条</span></div>`;
  }

  // ============================================================ 首页
  V.home = async function () {
    A.setCrumb([{ t: '首页' }]);
    const meta = A.meta || await A.get('/api/meta');
    const st = meta.stats;
    const [contests, rank, recent] = await Promise.all([
      A.get('/api/contests').catch(() => []),
      A.get('/api/points/rank').catch(() => []),
      A.get('/api/submissions?page_size=7').catch(() => ({ items: [] })),
    ]);
    const running = contests.filter((c) => c.status === 'running');
    const upcoming = contests.filter((c) => c.status === 'upcoming');
    const hot = running.concat(upcoming).slice(0, 3);

    view().innerHTML = `
    <div class="hero">
      <div class="hero-inner">
        <div style="flex:1;min-width:280px">
          <div class="hero-eyebrow"><i></i>${A.esc(meta.settings.site_name)} · ${A.esc(meta.settings.site_subtitle || 'Python 在线评测')}</div>
          <h1>开始今天的<span class="accent">代码练习</span></h1>
          <p>本平台部署在本地，支持本机已安装的全部第三方库；做完题拿积分，积分可以换奖品。</p>
          <div class="actions">
            <a class="btn btn-primary btn-lg" href="#/problems">${A.icon('list', 16)} 去题库刷题</a>
            <a class="btn btn-lg" href="#/contests">${A.icon('trophy', 16)} 查看竞赛</a>
            ${A.user ? '' : '<a class="btn btn-lg btn-ghost" href="#/register">注册新账号</a>'}
          </div>
        </div>
        <div class="hero-stats">
          <div class="hero-stat"><b>${st.problems}</b><span>题目</span></div>
          <div class="hero-stat"><b>${st.users}</b><span>用户</span></div>
          <div class="hero-stat"><b>${st.submissions}</b><span>提交</span></div>
          <div class="hero-stat"><b>${st.accepted}</b><span>通过</span></div>
        </div>
      </div>
    </div>

    <div class="grid grid-4" style="margin-bottom:18px">
      ${statCard('fire', running.length, '进行中的竞赛')}
      ${statCard('clip', contests.length ? contests.filter(c=>c.status!=='ended').length : 0, '待参与赛事')}
      ${statCard('coin', A.user ? A.user.points : '—', '我的积分')}
      ${statCard('chart', (rank[0] ? rank[0].display_name : '—'), '积分榜第一名')}
    </div>

    <div class="split">
      <div style="display:flex;flex-direction:column;gap:18px">
        <div class="card">
          <div class="card-head"><h3>📌 公告</h3><div class="right"><span class="small muted">${meta.announcements.length} 条</span></div></div>
          <div class="card-body" style="padding-top:8px">
            ${meta.announcements.length ? meta.announcements.map((a) => `
              <div class="list-item">
                <div class="ico">${a.pinned ? '📢' : '📄'}</div>
                <div style="min-width:0">
                  <div class="ann-title">${A.esc(a.title)} ${a.pinned ? '<span class="badge primary">置顶</span>' : ''}</div>
                  <div class="ann-body md">${A.md(a.content)}</div>
                  <div class="small muted" style="margin-top:4px">${A.ago(a.created_at)}</div>
                </div>
              </div>`).join('') : emptyBox('暂无公告')}
          </div>
        </div>

        <div class="card">
          <div class="card-head"><h3>⚡ 最新评测</h3><div class="right"><a class="small" href="#/submissions">全部记录 →</a></div></div>
          <div class="table-wrap">
            <table class="tbl">
              <thead><tr><th>状态</th><th>题目</th><th>用户</th><th class="num">耗时</th><th class="num">时间</th></tr></thead>
              <tbody>
                ${(recent.items || []).length ? recent.items.map((s) => `
                  <tr class="row-link" onclick="App.go('#/submission/${s.id}')">
                    <td>${A.statusBadge(s.status)}</td>
                    <td><span class="cell-title">${A.esc(s.problem_title)}</span></td>
                    <td class="small">${A.esc(s.display_name)}</td>
                    <td class="num">${A.timeBadge(s.time_used)}</td>
                    <td class="num small muted">${A.ago(s.created_at)}</td>
                  </tr>`).join('') : `<tr><td colspan="5">${emptyBox('还没有评测记录', '成为第一个提交的人吧', '🚀')}</td></tr>`}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      <div style="display:flex;flex-direction:column;gap:18px">
        <div class="card">
          <div class="card-head"><h3>🏆 赛事</h3><div class="right"><a class="small" href="#/contests">全部 →</a></div></div>
          <div class="card-body" style="padding-top:6px">
            ${hot.length ? hot.map((c) => `
              <a class="list-item" href="#/contest/${c.id}" style="color:inherit">
                <div class="ico" style="${c.status === 'running' ? 'background:#fef3e2;color:#b45309' : ''}">${c.status === 'running' ? '🔥' : '⏰'}</div>
                <div style="min-width:0">
                  <div class="ann-title" style="white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${A.esc(c.title)}</div>
                  <div class="small muted">${c.status === 'running' ? '剩余 ' + A.remain(c.end_at) : '开始于 ' + A.fmtTime(c.start_at)} · ${c.problem_count} 题</div>
                </div>
              </a>`).join('') : emptyBox('暂无赛事', '', '🗓️')}
          </div>
        </div>

        <div class="card">
          <div class="card-head"><h3>🪙 积分榜</h3><div class="right"><a class="small" href="#/points">全部 →</a></div></div>
          <div class="card-body" style="padding-top:6px">
            ${rank.length ? rank.slice(0, 6).map((u) => `
              <div class="list-item" style="align-items:center">
                <span class="medal ${u.rank <= 3 ? 'm' + u.rank : ''}">${u.rank}</span>
                <div style="min-width:0;flex:1">
                  <div class="ann-title" style="font-size:13px">${A.esc(u.display_name)}</div>
                  <div class="small muted">${A.esc(u.level)} · 通过 ${u.solved} 题</div>
                </div>
                <b style="color:#b45309;font-size:13px">${u.points}</b>
              </div>`).join('') : emptyBox('还没有积分记录', '', '🌱')}
          </div>
        </div>
      </div>
    </div>`;
  };

  // ============================================================ 题库
  V.pState = { keyword: '', difficulty: '', tag: '', page: 1 };

  function statusDot(s) {
    if (s === 'AC') return '<span class="st-cell ac">✓</span>';
    if (s) return '<span class="st-cell wa">✗</span>';
    return '<span class="st-cell zero">·</span>';
  }

  V.problems = async function () {
    A.setCrumb([{ t: '题库' }]);
    const st = V.pState;
    const diffs = (A.meta && A.meta.difficulties) || [];
    const tags = (A.meta && A.meta.tags) || [];
    view().innerHTML = `
      <div class="page-head">
        <div><h1>题库</h1><p>共收录 ${(A.meta && A.meta.stats.problems) || 0} 道公开题目，支持按难度和标签筛选</p></div>
        <div class="right">
          <button class="btn" onclick="V.randomProblem()">🎲 随机一题</button>
          ${A.isAdmin() ? '<button class="btn btn-primary" onclick="V.adminNewProblem()">+ 新建题目</button>' : ''}
        </div>
      </div>

      <div class="card" style="margin-bottom:16px">
        <div class="card-body" style="padding:14px 16px">
          <div class="flex" style="gap:10px;flex-wrap:wrap">
            <div class="search-box" style="flex:1;min-width:200px;max-width:320px">
              ${A.icon('search', 15)}
              <input class="input" id="kw" placeholder="搜索题号或标题…" value="${A.esc(st.keyword)}"
                oninput="V.pDebounce()" onkeydown="if(event.key==='Enter')V.pFilter()">
            </div>
            <select class="select" id="df" style="width:150px" onchange="V.pFilter()">
              <option value="">全部难度</option>
              ${diffs.map((d) => `<option ${d === st.difficulty ? 'selected' : ''}>${d}</option>`).join('')}
            </select>
            <button class="btn btn-ghost btn-sm" onclick="V.pReset()">清空筛选</button>
          </div>
          <div class="flex" style="gap:6px;flex-wrap:wrap;margin-top:12px">
            <span class="small muted" style="margin-right:2px">标签</span>
            ${tags.map((t) => `<span class="chip ${st.tag === t ? 'on' : ''}" onclick="V.pTag('${t}')">${t}</span>`).join('')}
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
    const kw = document.getElementById('kw');
    const df = document.getElementById('df');
    V.pState.keyword = kw ? kw.value.trim() : '';
    V.pState.difficulty = df ? df.value : '';
    V.pState.page = 1;
    V.loadProblems();
  };
  V.pTag = function (t) {
    V.pState.tag = V.pState.tag === t ? '' : t;
    V.pState.page = 1;
    V.problems();
  };
  V.pReset = function () {
    V.pState = { keyword: '', difficulty: '', tag: '', page: 1 };
    V.problems();
  };
  V.pPage = function (p) {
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
    box.innerHTML = '<div style="padding:40px;text-align:center;color:#9aa3b5">加载中…</div>';
    const qs = new URLSearchParams({ page: st.page, page_size: 20 });
    if (st.keyword) qs.set('keyword', st.keyword);
    if (st.difficulty) qs.set('difficulty', st.difficulty);
    if (st.tag) qs.set('tag', st.tag);
    const d = await A.get('/api/problems?' + qs.toString());
    V._plist = d.items;
    if (!d.items.length) {
      box.innerHTML = emptyBox('没有匹配的题目', '换个关键词或难度试试', '🔍');
      return;
    }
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
              </tr>`;
            }).join('')}
          </tbody>
        </table>
      </div>
      ${pager(d.total, d.page, d.page_size, 'V.pPage')}`;
  };

  // ============================================================ 题目详情
  V.problem = async function (id) {
    const p = await A.get('/api/problems/' + id);
    const ctx = A.query;
    let assignment = null;
    if (ctx.assignment) {
      assignment = await A.get('/api/assignments/' + ctx.assignment).catch(() => null);
    }
    A.setCrumb([{ t: '题库', href: '#/problems' }, { t: 'P' + p.id }]);
    const rate = p.submit_count ? Math.round(p.ac_count / p.submit_count * 100) : 0;
    const tab = A.query.tab || V.pTab || 'desc';

    view().innerHTML = `
    ${assignment ? `<div class="card" style="margin-bottom:14px;border-color:#ddd6fe;background:#faf8ff">
      <div class="card-body" style="padding:12px 16px;font-size:13px">
        <span class="badge primary">作业</span>
        本题属于作业「${A.esc(assignment.title)}」，截止 ${A.fmtDate(assignment.end_at)}（${A.remain(assignment.end_at)}），
        在此提交会自动计入作业完成度。
      </div></div>` : ''}
    ${ctx.contest ? `<div class="card" style="margin-bottom:14px;border-color:#fde68a;background:#fffdf5">
      <div class="card-body" style="padding:12px 16px;font-size:13px">
        <span class="badge warn">比赛模式</span> 本提交会计入竞赛成绩，比赛结束前无法查看他人代码。
        <a href="#/contest/${ctx.contest}" style="margin-left:6px">返回比赛 →</a>
      </div></div>` : ''}

    <div class="split">
      <div class="card" style="min-width:0">
        <div class="card-head" style="padding-bottom:0;border-bottom:0;flex-wrap:wrap">
          <div style="flex:1;min-width:220px">
            <h2 style="font-size:18px;display:flex;align-items:center;gap:9px;flex-wrap:wrap">
              <span class="muted mono small" style="font-weight:500">P${p.id}</span>${A.esc(p.title)}
            </h2>
            <div class="flex" style="gap:10px;margin-top:7px;flex-wrap:wrap">
              ${A.diffBadge(p.difficulty)}
              ${p.editor ? '<span class="badge info">代码填空 / 局部实现</span>' : ''}
              <span class="small muted">时间 ${p.time_limit}ms · 内存 ${p.memory_limit}MB</span>
              ${p.source ? `<span class="small muted">来源：${A.esc(p.source)}</span>` : ''}
            </div>
          </div>
          <div class="right">
            <button class="btn btn-primary" onclick="V.switchTab('submit')">${A.icon('code', 15)} 提交代码</button>
          </div>
        </div>
        <div class="tabs" style="padding:0 18px;margin:14px 0 0">
          <button class="tab ${tab === 'desc' ? 'on' : ''}" onclick="V.switchTab('desc')">题目描述</button>
          <button class="tab ${tab === 'submit' ? 'on' : ''}" onclick="V.switchTab('submit')">提交代码</button>
          <button class="tab ${tab === 'mine' ? 'on' : ''}" onclick="V.switchTab('mine')">我的评测</button>
          <button class="tab ${tab === 'posts' ? 'on' : ''}" onclick="V.switchTab('posts')">题解讨论
            ${p.post_count ? `<span class="badge primary" style="margin-left:5px">${p.post_count}</span>` : ''}</button>
        </div>
        <div class="card-body" id="pTab" style="padding-top:16px"></div>
      </div>

      <div class="sticky" style="display:flex;flex-direction:column;gap:16px">
        <div class="card">
          <div class="card-head"><h3>题目信息</h3></div>
          <div class="card-body" style="padding:10px 16px 14px">
            <div class="kv"><span>通过人数</span><b>${p.ac_count}</b></div>
            <div class="kv"><span>提交次数</span><b>${p.submit_count}</b></div>
            <div class="kv"><span>通过率</span><b>${rate}%</b></div>
            <div class="kv"><span>测试点</span><b>${p.testcase_count} 个</b></div>
            <div class="divider"></div>
            <div class="small muted" style="margin-bottom:6px">我的状态</div>
            <div>${p.my_best ? A.statusBadge(p.my_best.status) : '<span class="badge">未提交</span>'}
              ${p.my_attempts ? `<span class="small muted" style="margin-left:6px">共 ${p.my_attempts} 次提交</span>` : ''}</div>
            <div class="divider"></div>
            <div class="tag-list">${(p.tags || []).map((t) => `<span class="tag">${A.esc(t)}</span>`).join('') || '<span class="muted small">无标签</span>'}</div>
            ${A.isAdmin() ? `<div class="divider"></div>
              <button class="btn btn-sm btn-block" onclick="V.adminEditProblem(${p.id})">编辑题目 / 数据</button>` : ''}
          </div>
        </div>
        <div class="card">
          <div class="card-body" style="padding:13px 16px">
            <div class="small muted">支持语言</div>
            <div style="margin-top:6px"><span class="badge primary">Python 3</span>
              <span class="small muted" style="display:block;margin-top:6px">可直接 import 本机已安装的第三方库</span></div>
          </div>
        </div>
      </div>
    </div>`;

    V._problem = p;
    V._assignment = assignment;
    V.switchTab(tab);
  };

  V.switchTab = function (t) {
    const p = V._problem;
    if (!p) return;
    V.pTab = t;
    document.querySelectorAll('.tabs .tab').forEach((el, i) => {
      el.classList.toggle('on', ['desc', 'submit', 'mine', 'posts'][i] === t);
    });
    const box = document.getElementById('pTab');
    if (!box) return;

    if (t === 'posts') {
      V.problemPosts(box, p);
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
        <h3 style="font-size:15px">样例</h3>
        ${(p.samples || []).map((s, i) => `
          <div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-bottom:12px">
            <div><div class="small muted" style="margin-bottom:5px">输入 #${i + 1}</div>
              <pre class="code" id="si${i}" style="min-height:46px">${A.esc(s.input)}</pre></div>
            <div><div class="small muted" style="margin-bottom:5px">输出 #${i + 1}</div>
              <pre class="code" id="so${i}" style="min-height:46px">${A.esc(s.output)}</pre></div>
          </div>`).join('') || '<p class="muted">暂无样例</p>'}
        ${p.hint ? `<h3 style="font-size:15px">提示</h3>${A.md(p.hint)}` : ''}
      </div>`;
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
          <div class="editor-bar">
            <span class="lang">Python 3</span>
            <span>main.py</span>
            <div class="right">
              <button class="btn btn-sm btn-ghost" onclick="V.insertTemplate()">插入模板</button>
              <button class="btn btn-sm btn-ghost" onclick="V.clearCode()">清空</button>
              <span class="small">Ctrl + Enter 提交</span>
            </div>
          </div>
          <div class="editor-body">
            <div class="editor-gutter"></div>
            <textarea class="editor-area" spellcheck="false" placeholder="# 在这里写你的 Python 3 代码"></textarea>
          </div>
        </div>
        <div class="flex" style="margin-top:14px">
          <span class="small muted">评测机：Python 3 · 时间限制 ${p.time_limit}ms · ${p.testcase_count} 个测试点</span>
          <div class="right flex">
            <button class="btn" onclick="V.switchTab('desc')">返回题目</button>
            <button class="btn btn-primary" id="submitBtn" onclick="V.doSubmit()">提交评测</button>
          </div>
        </div>`;
      const ta = V.mountEditor(box, draft);
      ta.addEventListener('input', () => localStorage.setItem('oj_draft_' + p.id, ta.value));
    }

    if (t === 'mine') {
      box.innerHTML = '<div id="mySubs" style="padding:20px;text-align:center;color:#9aa3b5">加载中…</div>';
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

  V.mountEditor = function (root, initial) {
    const ta = root.querySelector('.editor-area');
    const gut = root.querySelector('.editor-gutter');
    ta.value = initial || '';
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
        sync();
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
          line += A.esc(text);
        });
        continue;
      }
      const i = index++;
      const text = A.esc(typeof saved[i] === 'string' ? saved[i] : part.text || '');
      if (part.kind === 'blank') {
        line += `<input class="input template-blank" data-region type="text" spellcheck="false"
          aria-label="第 ${i + 1} 处填空" placeholder="填空 ${i + 1}" value="${text}">`;
      } else {
        if (line) flushLine();
        const indent = Math.min(part.indent.replace(/\t/g, '    ').length, 12);
        html.push(`<div class="template-block" style="--template-indent:${indent}ch">
          <label class="small muted" for="region-${i}">自由编辑区 ${i + 1}</label>
          <textarea class="textarea mono" id="region-${i}" data-region rows="5" spellcheck="false">
${text}</textarea>
        </div>`);
      }
    }
    if (line) flushLine();
    box.innerHTML = `
      <div class="editor">
        <div class="editor-bar">
          <span class="lang">Python 3</span><span>main.py</span>
          <div class="right">
            <button type="button" class="btn btn-sm btn-ghost" id="resetTemplate">恢复起始代码</button>
          </div>
        </div>
        <div class="template-code">${html.join('')}</div>
      </div>
      <div class="hint">只填写可编辑区域。自由编辑区的基础缩进由系统补齐。</div>
      <div class="flex" style="margin-top:14px">
        <span class="small muted">时间限制 ${p.time_limit}ms · ${p.testcase_count} 个测试点</span>
        <div class="right flex">
          <button class="btn" onclick="V.switchTab('desc')">返回题目</button>
          <button class="btn btn-primary" id="submitBtn" onclick="V.doSubmit()">提交评测</button>
        </div>
      </div>`;
    function save() {
      const answers = Array.from(box.querySelectorAll('[data-region]'), (field) => field.value);
      try { localStorage.setItem(key, JSON.stringify({ version: p.editor.version, answers })); }
      catch { /* 不影响当前提交 */ }
    }
    box.querySelector('#resetTemplate').addEventListener('click', () => {
      for (const [i, field] of Array.from(box.querySelectorAll('[data-region]')).entries()) {
        field.value = regions[i].text || '';
      }
      save();
      box.querySelector('[data-region]').focus();
    });
    for (const field of box.querySelectorAll('[data-region]')) {
      field.addEventListener('input', save);
      field.addEventListener('keydown', (event) => {
        if ((event.ctrlKey || event.metaKey) && event.key === 'Enter') {
          event.preventDefault();
          V.doSubmit();
        } else if (field.tagName === 'TEXTAREA' && event.key === 'Tab' && !event.shiftKey) {
          event.preventDefault();
          field.setRangeText('    ', field.selectionStart, field.selectionEnd, 'end');
          save();
        } else if (field.tagName === 'TEXTAREA' && event.key === 'Enter' && !event.isComposing) {
          const text = field.value.slice(0, field.selectionStart).split('\n').pop();
          const indent = text.match(/^[ \t]*/)[0] + (text.trimEnd().endsWith(':') ? '    ' : '');
          event.preventDefault();
          field.setRangeText('\n' + indent, field.selectionStart, field.selectionEnd, 'end');
          save();
        }
      });
    }
  }

  V.insertTemplate = function () {
    const ta = document.querySelector('.editor-area');
    if (!ta) return;
    const tpl = `import sys\n\ndef solve():\n    data = sys.stdin.read().split()\n    if not data:\n        return\n    # TODO: 在这里写你的逻辑\n    print(data[0])\n\nif __name__ == "__main__":\n    solve()\n`;
    ta.value = tpl;
    ta.dispatchEvent(new Event('input'));
    ta.focus();
  };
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
    const body = { problem_id: p.id };
    const draftKey = p.editor ? templateDraftKey(p) : 'oj_draft_' + p.id;
    if (p.editor) {
      body.template_version = p.editor.version;
      body.answers = Array.from(document.querySelectorAll('#pTab [data-region]'), (field) => field.value);
      if (body.answers.some((answer) => !answer.trim())) return A.toast('请填写全部可编辑区域', 'err');
    } else {
      body.code = document.querySelector('#pTab .editor-area')?.value || '';
      if (!body.code.trim()) return A.toast('代码不能为空', 'err');
    }
    btn.disabled = true;
    btn.textContent = '提交中…';
    try {
      if (A.query.contest) body.contest_id = +A.query.contest;
      if (A.query.assignment) body.assignment_id = +A.query.assignment;
      const r = await A.post('/api/submissions', body);
      A.toast('已提交，正在评测…');
      try { localStorage.removeItem(draftKey); }
      catch { /* 已完成提交 */ }
      A.go('#/submission/' + r.id);
    } catch (e) {
      A.toast(e.message, 'err');
      if (btn) { btn.disabled = false; btn.textContent = '提交评测'; }
    }
  };

  // ============================================================ 评测列表
  V.sState = { mine: 0, status: '', keyword: '', page: 1 };

  V.submissions = async function () {
    A.setCrumb([{ t: '评测记录' }]);
    const st = V.sState;
    if (st.mine && !A.user) st.mine = 0;
    view().innerHTML = `
      <div class="page-head">
        <div><h1>评测记录</h1><p>平台全部提交记录${A.isAdmin() ? '，管理员可查看所有人的代码并重测' : ''}</p></div>
        <div class="right">
          ${A.user ? `<div class="tabs pill" style="margin:0">
            <button class="tab ${!st.mine ? 'on' : ''}" onclick="V.sSet('mine',0)">全部</button>
            <button class="tab ${st.mine ? 'on' : ''}" onclick="V.sSet('mine',1)">我的</button>
          </div>` : ''}
        </div>
      </div>
      <div class="card" style="margin-bottom:14px"><div class="card-body" style="padding:12px 16px">
        <div class="flex" style="gap:10px;flex-wrap:wrap">
          <select class="select" style="width:160px" onchange="V.sSet('status',this.value)">
            <option value="">全部状态</option>
            ${Object.entries({ AC: '通过', WA: '答案错误', TLE: '超时', MLE: '超出内存限制', RE: '运行错误', CE: '语法错误', PD: '等待/评测中' }).map(([k, label]) =>
              `<option value="${k}" ${st.status === k ? 'selected' : ''}>${label}</option>`).join('')}
          </select>
          ${A.isAdmin() ? `<div class="search-box" style="flex:1;max-width:280px">${A.icon('search', 15)}
            <input class="input" placeholder="搜索用户…" value="${A.esc(st.keyword)}"
              onkeydown="if(event.key==='Enter')V.sSet('keyword',this.value)"></div>` : ''}
          <button class="btn btn-ghost btn-sm" onclick="location.reload()">刷新</button>
        </div>
      </div></div>
      <div class="card"><div id="slist"></div></div>`;
    await V.loadSubs();
  };

  V.sSet = function (k, v) { V.sState[k] = v; V.sState.page = 1; V.submissions(); };
  V.sPage = function (p) { V.sState.page = p; V.loadSubs(); };

  V.loadSubs = async function () {
    const st = V.sState;
    const box = document.getElementById('slist');
    if (!box) return;
    box.innerHTML = '<div style="padding:40px;text-align:center;color:#9aa3b5">加载中…</div>';
    const qs = new URLSearchParams({ page: st.page, page_size: 25 });
    if (st.mine) qs.set('mine', 1);
    if (st.status) qs.set('status', st.status);
    if (st.keyword) qs.set('keyword', st.keyword);
    const d = await A.get('/api/submissions?' + qs.toString());
    if (!d.items.length) { box.innerHTML = emptyBox('暂无记录', '', '📭'); return; }
    box.innerHTML = `
      <div class="table-wrap"><table class="tbl">
        <thead><tr><th style="width:70px">#</th><th style="width:130px">状态</th><th>题目</th><th>用户</th>
          <th class="num" style="width:70px">得分</th><th class="num" style="width:90px">耗时</th><th class="num" style="width:140px">提交时间</th></tr></thead>
        <tbody>${d.items.map((s) => `<tr class="row-link" onclick="App.go('#/submission/${s.id}')">
          <td class="mono small muted">${s.id}</td>
          <td>${A.statusBadge(s.status)}</td>
          <td><span class="cell-title">${A.esc(s.problem_title)}</span>
            ${s.contest_title ? `<span class="badge" style="margin-left:6px">比赛</span>` : ''}
            ${s.assignment_id ? `<span class="badge primary" style="margin-left:6px">作业</span>` : ''}</td>
          <td class="small">${A.esc(s.display_name)}</td>
          <td class="num small">${s.score}</td>
          <td class="num">${A.timeBadge(s.time_used)}</td>
          <td class="num small muted">${A.fmtDate(s.created_at)}</td>
        </tr>`).join('')}</tbody></table></div>
      ${pager(d.total, d.page, d.page_size, 'V.sPage')}`;
  };

  // ============================================================ 评测详情
  V.submission = async function (id) {
    const s = await A.get('/api/submissions/' + id);
    A.setCrumb([{ t: '评测记录', href: '#/submissions' }, { t: '#' + s.id }]);
    const cls = { AC: 'v-ac', WA: 'v-wa', TLE: 'v-tle', MLE: 'v-tle', RE: 'v-re' }[s.status] || 'v-ce';
    const big = { AC: '🎉', WA: '❌', TLE: '⏱️', MLE: '⚠️', RE: '💥', CE: '🧩', PD: '⌛', JD: '⌛', SE: '🛠️' }[s.status] || '❔';
    const label = (A.statusBadge(s.status).match(/>([^<]+)</) || [0, s.status])[1];
    const passed = (s.detail || []).filter((x) => x.status === 'AC').length;

    view().innerHTML = `
      <div class="verdict ${cls}" style="margin-bottom:16px">
        <div class="big">${big}</div>
        <div style="flex:1">
          <h2>${A.esc(label)}</h2>
          <div class="sub">提交 #${s.id} · ${A.esc(s.problem_title)} · ${A.esc(s.user.display_name)} · ${A.fmtDate(s.created_at)}</div>
        </div>
        <div style="text-align:right">
          <div style="font-size:22px;font-weight:700;letter-spacing:-.02em">${s.score}<span style="font-size:13px;color:#8a93a6"> / 100</span></div>
          <div class="small muted">${passed} / ${s.detail_count} 测试点通过 · ${s.time_used} ms</div>
        </div>
      </div>

      <div class="split">
        <div style="display:flex;flex-direction:column;gap:16px">
          ${s.message ? `<div class="card"><div class="card-head"><h3>评测信息</h3></div>
            <div class="card-body"><pre class="code" style="border:0;background:#fbfcfe;padding:0">${A.esc(s.message)}</pre></div></div>` : ''}
          <div class="card">
            <div class="card-head"><h3>测试点结果</h3>
              <div class="right"><span class="small muted">${s.detail_count} 个测试点</span></div></div>
            <div class="card-body" style="padding:8px 18px 14px">
              ${(s.detail || []).length ? s.detail.map((c) => `
                <div class="case-row">
                  <span class="no">测试点 ${c.case}</span>
                  ${A.statusBadge(c.status)}
                  <span class="mono small muted">${c.time} ms</span>
                  <span class="msg" title="${A.esc(c.message || '')}">${A.esc(c.message || '')}</span>
                </div>`).join('') : `<div class="empty" style="padding:26px"><div class="ico">${s.status === 'PD' || s.status === 'JD' ? '⌛' : '📭'}</div>
                <b>${s.status === 'PD' || s.status === 'JD' ? '正在排队评测…' : '没有测试点明细'}</b>
                <p>${s.status === 'PD' || s.status === 'JD' ? '页面会在 2 秒后自动刷新' : ''}</p></div>`}
            </div>
          </div>

          <div class="card">
            <div class="card-head"><h3>源代码</h3>
              <div class="right">
                ${s.code ? `<button class="btn btn-sm btn-ghost" onclick="App.copySel('#codeBlock')">复制</button>` : ''}
                ${A.isAdmin() ? `<button class="btn btn-sm" onclick="V.rejudge(${s.id})">重新评测</button>` : ''}
              </div>
            </div>
            <div class="card-body" style="padding:0">
              ${s.code ? `<pre class="code" id="codeBlock" style="border:0;border-radius:0 0 14px 14px">${A.esc(s.code)}</pre>`
                : `<div class="empty" style="padding:34px"><div class="ico">🔒</div><b>代码不可见</b><p>${A.esc(s.code_hidden || '')}</p></div>`}
            </div>
          </div>
        </div>

        <div class="sticky" style="display:flex;flex-direction:column;gap:16px">
          <div class="card"><div class="card-head"><h3>详情</h3></div>
            <div class="card-body" style="padding:10px 16px 14px">
              <div class="kv"><span>题目</span><a href="#/problem/${s.problem_id}">${A.esc(s.problem_title)}</a></div>
              <div class="kv"><span>难度</span>${A.diffBadge(s.difficulty)}</div>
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
      setTimeout(() => { if (A.route.startsWith('/submission/')) V.submission(id); }, 1800);
    }
  };

  V.rejudge = async function (id) {
    if (!(await A.confirm('重新评测会清空当前结果并重新运行全部测试点，确定吗？'))) return;
    await A.post('/api/submissions/' + id + '/rejudge');
    A.toast('已加入评测队列');
    setTimeout(() => V.submission(id), 900);
  };

  // ============================================================ 竞赛
  const CSTAT = { upcoming: ['未开始', 'info'], running: ['进行中', 'ok'], ended: ['已结束', ''] };

  V.contests = async function () {
    A.setCrumb([{ t: '竞赛' }]);
    const list = await A.get('/api/contests');
    const kinds = { acm: 'ACM 赛制', ioi: 'IOI 赛制' };
    view().innerHTML = `
      <div class="page-head">
        <div><h1>竞赛</h1><p>限时比赛，赛后自动生成排名。比赛中提交不计入题目首杀积分。</p></div>
        <div class="right">${A.isAdmin() ? '<button class="btn btn-primary" onclick="V.adminNewContest()">+ 创建竞赛</button>' : ''}</div>
      </div>
      ${list.length ? `<div class="grid grid-2">${list.map((c) => {
        const [txt, cls] = CSTAT[c.status] || ['', ''];
        return `<div class="card card-hover" style="cursor:pointer" onclick="App.go('#/contest/${c.id}')">
          <div class="card-body">
            <div class="flex" style="margin-bottom:8px">
              <span class="badge ${cls}">${txt}</span>
              <span class="badge">${kinds[c.kind] || ''}</span>
              ${c.need_password ? '<span class="badge warn">🔑 需密码</span>' : ''}
              <span class="right small muted">${c.problem_count} 题 · ${c.participants} 人</span>
            </div>
            <h3 style="font-size:16px;margin-bottom:6px">${A.esc(c.title)}</h3>
            <p class="small muted" style="margin:0 0 10px;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden">
              ${A.esc((c.description || '').replace(/[#*`>]/g, '').slice(0, 110))}</p>
            <div class="flex small muted">
              ${A.icon('clock', 14)}
              <span>${A.fmtDate(c.start_at)} → ${A.fmtDate(c.end_at)}</span>
              ${c.status === 'running' ? `<span class="right countdown" style="color:#b45309" data-cd="${c.end_at}">${A.hms(c.end_at)}</span>` : ''}
            </div>
          </div>
        </div>`;
      }).join('')}</div>` : `<div class="card"><div class="card-body">${emptyBox('暂无竞赛', '等管理员发布比赛吧', '🏁')}</div></div>`}`;
  };

  V.contest = async function (id) {
    const c = await A.get('/api/contests/' + id);
    A.setCrumb([{ t: '竞赛', href: '#/contests' }, { t: c.title }]);
    const [txt, cls] = CSTAT[c.status] || ['', ''];
    const tab = V.cTab || 'problems';

    view().innerHTML = `
      <div class="card" style="margin-bottom:16px;background:linear-gradient(120deg,#f5f3ff,#eef6ff);border-color:#e4e7f5">
        <div class="card-body" style="padding:22px 24px">
          <div class="flex" style="margin-bottom:8px;flex-wrap:wrap">
            <span class="badge ${cls}">${txt}</span>
            <span class="badge">${c.kind === 'acm' ? 'ACM 赛制' : 'IOI 赛制'}</span>
            <span class="badge">${c.problem_count} 道题</span>
            <span class="badge">${c.participants} 人参赛</span>
            ${c.joined ? '<span class="badge primary">已报名</span>' : ''}
          </div>
          <h1 style="font-size:22px;margin-bottom:8px">${A.esc(c.title)}</h1>
          <div class="flex small muted" style="gap:14px;flex-wrap:wrap">
            <span>${A.icon('clock', 14)} ${A.fmtDate(c.start_at)} → ${A.fmtDate(c.end_at)}</span>
            ${c.status === 'running' ? `<span class="countdown" style="color:#b45309">剩余 <span data-cd="${c.end_at}">${A.hms(c.end_at)}</span></span>` : ''}
            ${c.status === 'upcoming' ? `<span>距开始 ${A.remain(c.start_at)}</span>` : ''}
          </div>
          <div class="flex" style="margin-top:16px">
            <button class="btn btn-primary" onclick="V.joinContest(${c.id})" ${c.joined ? 'disabled' : ''}>
              ${c.joined ? '✓ 已报名' : '报名参赛'}</button>
            ${A.isAdmin() ? `<button class="btn" onclick="V.adminEditContest(${c.id})">编辑竞赛</button>` : ''}
          </div>
        </div>
      </div>

      ${c.description ? `<div class="card" style="margin-bottom:16px"><div class="card-body md">${A.md(c.description)}</div></div>` : ''}

      <div class="tabs">
        <button class="tab ${tab === 'problems' ? 'on' : ''}" onclick="V.cSwitch('problems')">题目列表</button>
        <button class="tab ${tab === 'standings' ? 'on' : ''}" onclick="V.cSwitch('standings')">实时排名</button>
      </div>
      <div id="cBody"></div>`;

    V._contest = c;
    V.cSwitch(tab);
  };

  V.cSwitch = function (t) {
    V.cTab = t;
    document.querySelectorAll('.tabs .tab').forEach((el, i) => el.classList.toggle('on', ['problems', 'standings'][i] === t));
    const box = document.getElementById('cBody');
    const c = V._contest;
    if (!box || !c) return;

    if (t === 'problems') {
      if (!c.started) {
        box.innerHTML = `<div class="card"><div class="card-body">${emptyBox('比赛尚未开始', '开始后题目才会公开（' + A.fmtDate(c.start_at) + '）', '⏳')}</div></div>`;
        return;
      }
      box.innerHTML = `<div class="card"><div class="table-wrap"><table class="tbl">
        <thead><tr><th style="width:70px">题号</th><th>题目</th><th style="width:130px">难度</th><th style="width:120px">我的状态</th><th class="num" style="width:90px"></th></tr></thead>
        <tbody>${c.problems.map((p) => `<tr class="row-link" onclick="App.go('#/problem/${p.problem_id}?contest=${c.id}')">
          <td><b class="mono">${p.alias}</b></td>
          <td class="cell-title">${A.esc(p.title)}</td>
          <td>${A.diffBadge(p.difficulty)}</td>
          <td>${p.my ? A.statusBadge(p.my.status) : '<span class="badge">未提交</span>'}</td>
          <td class="num"><span class="btn btn-sm btn-primary" style="pointer-events:none">去做题</span></td>
        </tr>`).join('') || `<tr><td colspan="5">${emptyBox('这场比赛还没有题目')}</td></tr>`}</tbody></table></div></div>`;
    }

    if (t === 'standings') {
      const sb = c.standings || [];
      const aliases = c.problems.map((p) => p.alias);
      box.innerHTML = `
        <div class="card">
          <div class="card-head"><h3>${c.kind === 'acm' ? '排名（按通过题数，罚时少者优先）' : '排名（按总分）'}</h3>
            <div class="right small muted">共 ${sb.length} 人</div></div>
          ${sb.length ? `<div class="table-wrap"><table class="tbl">
            <thead><tr><th style="width:64px">名次</th><th>选手</th>
              <th class="center" style="width:80px">${c.kind === 'acm' ? '通过' : '总分'}</th>
              <th class="num" style="width:90px">${c.kind === 'acm' ? '罚时' : 'AC'}</th>
              ${aliases.map((a) => `<th class="center" style="width:52px">${a}</th>`).join('')}
            </tr></thead>
            <tbody>${sb.map((r) => `<tr>
              <td><span class="medal ${r.rank <= 3 ? 'm' + r.rank : ''}">${r.rank}</span></td>
              <td class="cell-title">${A.esc(r.user.display_name)}</td>
              <td class="center"><b>${c.kind === 'acm' ? r.solved : r.score}</b></td>
              <td class="num small muted">${c.kind === 'acm' ? r.penalty : r.solved}</td>
              ${aliases.map((a) => {
                const cell = r.problems[a] || {};
                if (c.kind === 'acm') {
                  const st = cell.status;
                  return `<td class="center">${st === 'AC' ? '<span class="st-cell ac">✓</span>' : st === 'WA' ? '<span class="st-cell wa">✗</span>' : '<span class="st-cell zero">·</span>'}</td>`;
                }
                const sc = cell.status;
                return `<td class="center"><span class="st-cell ${sc === 100 ? 'ac' : sc > 0 ? 'wa' : 'zero'}">${sc || '·'}</span></td>`;
              }).join('')}
            </tr>`).join('')}</tbody></table></div>`
            : `<div class="card-body">${emptyBox('还没有人提交', '', '🏅')}</div>`}
        </div>`;
    }
  };

  V.joinContest = async function (id) {
    if (!A.requireLogin()) return;
    const c = V._contest;
    let password = '';
    if (c && c.need_password) {
      password = await A.prompt({ title: '输入比赛密码', label: '比赛密码', placeholder: '由管理员提供' });
      if (password === null) return;
    }
    try {
      await A.post('/api/contests/' + id + '/register', { password });
      A.toast('报名成功，加油！');
      V.contest(id);
    } catch (e) { A.toast(e.message, 'err'); }
  };

  // ============================================================ 作业
  const ASTAT = { upcoming: ['未开始', 'info'], running: ['进行中', 'ok'], ended: ['已截止', 'err'] };

  V.assignments = async function () {
    A.setCrumb([{ t: '作业' }]);
    const list = await A.get('/api/assignments');
    view().innerHTML = `
      <div class="page-head">
        <div><h1>作业</h1><p>老师布置的练习，截止前完成全部题目可获得额外积分</p></div>
        <div class="right">${A.isAdmin() ? '<button class="btn btn-primary" onclick="V.adminNewAssignment()">+ 布置作业</button>' : ''}</div>
      </div>
      ${list.length ? `<div class="grid grid-2">${list.map((a) => {
        const [txt, cls] = ASTAT[a.status] || ['', ''];
        const pct = a.problem_count ? Math.round(a.solved / a.problem_count * 100) : 0;
        return `<div class="card card-hover" style="cursor:pointer" onclick="App.go('#/assignment/${a.id}')">
          <div class="card-body">
            <div class="flex" style="margin-bottom:8px">
              <span class="badge ${cls}">${txt}</span>
              <span class="badge" style="background:#fffbeb;color:#b45309">+${a.reward} 积分</span>
              ${(a.class_names && a.class_names.length)
                ? `<span class="badge info" title="${A.esc(a.audience)}">${A.esc(a.class_names[0])}${a.class_names.length > 1 ? ' 等 ' + a.class_names.length + ' 个班' : ''}</span>`
                : '<span class="badge">全体</span>'}
              <span class="right small muted">${a.problem_count} 题</span>
            </div>
            <h3 style="font-size:16px;margin-bottom:6px">${A.esc(a.title)}</h3>
            <p class="small muted" style="margin:0 0 12px">截止 ${A.fmtDate(a.end_at)} · ${A.remain(a.end_at)}</p>
            <div class="flex small" style="margin-bottom:6px">
              <span class="muted">完成进度</span>
              <span class="right"><b>${a.solved}</b><span class="muted"> / ${a.problem_count}</span></span>
            </div>
            <div class="progress ${pct === 100 ? 'green' : ''}"><i style="width:${pct}%"></i></div>
          </div>
        </div>`;
      }).join('')}</div>` : `<div class="card"><div class="card-body">${emptyBox('暂无作业', '老师还没布置作业', '📚')}</div></div>`}`;
  };

  V.assignment = async function (id) {
    const a = await A.get('/api/assignments/' + id);
    A.setCrumb([{ t: '作业', href: '#/assignments' }, { t: a.title }]);
    const [txt, cls] = ASTAT[a.status] || ['', ''];
    const pct = a.problem_count ? Math.round(a.solved / a.problem_count * 100) : 0;

    view().innerHTML = `
      <div class="card" style="margin-bottom:16px">
        <div class="card-body" style="padding:22px 24px">
          <div class="flex" style="margin-bottom:8px">
            <span class="badge ${cls}">${txt}</span>
            <span class="badge" style="background:#fffbeb;color:#b45309">完成后 +${a.reward} 积分</span>
            ${(a.class_names && a.class_names.length)
              ? `<span class="badge info">下发：${A.esc(a.audience)}</span>`
              : '<span class="badge">全体学生</span>'}
            ${a.done ? '<span class="badge ok">✓ 已完成</span>' : ''}
          </div>
          <h1 style="font-size:21px;margin-bottom:8px">${A.esc(a.title)}</h1>
          <div class="flex small muted" style="gap:16px;flex-wrap:wrap">
            <span>${A.icon('clock', 14)} 截止 ${A.fmtDate(a.end_at)}</span>
            <span>${a.status === 'ended' ? '已截止' : '剩余 ' + A.remain(a.end_at)}</span>
            ${A.isAdmin() ? `<span class="right"><button class="btn btn-sm" onclick="V.adminEditAssignment(${a.id})">编辑作业</button></span>` : ''}
          </div>
          <div style="margin-top:16px;max-width:420px">
            <div class="flex small" style="margin-bottom:5px"><span class="muted">我的完成度</span>
              <span class="right"><b>${a.solved}</b><span class="muted"> / ${a.problem_count}</span></span></div>
            <div class="progress ${pct === 100 ? 'green' : ''}"><i style="width:${pct}%"></i></div>
          </div>
        </div>
      </div>

      ${a.description ? `<div class="card" style="margin-bottom:16px"><div class="card-head"><h3>作业说明</h3></div>
        <div class="card-body md">${A.md(a.description)}</div></div>` : ''}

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

      ${A.isAdmin() && a.progress ? `<div class="card">
        <div class="card-head"><h3>完成情况（管理员视图）</h3>
          <div class="right small muted">${a.progress.length} 名学生</div></div>
        <div class="table-wrap"><table class="tbl">
          <thead><tr><th>学生</th><th class="center" style="width:100px">完成</th>
            ${a.problems.map((p, i) => `<th class="center" style="width:54px">${i + 1}</th>`).join('')}</tr></thead>
          <tbody>${a.progress.map((r) => `<tr>
            <td class="cell-title">${A.esc(r.user.display_name)} <span class="small muted">${A.esc(r.user.username)}</span></td>
            <td class="center"><b>${r.solved}</b><span class="muted">/${r.total}</span></td>
            ${a.problems.map((p) => `<td class="center">${r.cells[p.problem_id] ? '<span class="st-cell ac">✓</span>' : '<span class="st-cell zero">·</span>'}</td>`).join('')}
          </tr>`).join('')}</tbody></table></div>
      </div>` : ''}`;
  };

  // ============================================================ 登录 / 注册
  V.login = async function () {
    A.setCrumb([{ t: '登录' }]);
    const next = A.query.next || '#/';
    view().innerHTML = `
      <div class="auth-wrap"><div class="auth-card">
        <div class="auth-logo">
          <span class="brand-mark">✦</span>
          <h1>${A.esc((A.meta && A.meta.settings.site_name) || '星火 OJ')}</h1>
          <p>登录后即可提交代码、参赛和做作业</p>
        </div>
        <div class="card"><div class="card-body" style="padding:22px">
          <div class="field"><label class="label">用户名</label>
            <input class="input" id="lgUser" autocomplete="username" placeholder="请输入用户名"></div>
          <div class="field"><label class="label">密码</label>
            <input class="input" id="lgPass" type="password" autocomplete="current-password" placeholder="请输入密码"></div>
          <button class="btn btn-primary btn-block btn-lg" onclick="V.doLogin()">登录</button>
          <div class="flex small muted" style="justify-content:space-between;margin-top:14px">
            <span>还没有账号？<a href="#/register">立即注册</a></span>
            <a href="#/" class="muted">返回首页</a>
          </div>
        </div></div>
        <div class="small muted" style="text-align:center;margin-top:14px">
          默认管理员账号 admin / admin123，登录后请及时修改密码
        </div>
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
    const u = document.getElementById('lgUser').value.trim();
    const p = document.getElementById('lgPass').value;
    if (!u || !p) return A.toast('请输入用户名和密码', 'err');
    try {
      const r = await A.post('/api/auth/login', { username: u, password: p });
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
          <div class="field"><label class="label">用户名 <span class="req">*</span></label>
            <input class="input" id="rgUser" placeholder="3-20 位字母、数字或下划线">
            <div class="hint">登录用，注册后不可修改</div></div>
          <div class="field"><label class="label">昵称 <span class="req">*</span></label>
            <input class="input" id="rgName" placeholder="显示在排行榜上的名字"></div>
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
    const username = document.getElementById('rgUser').value.trim();
    const display_name = document.getElementById('rgName').value.trim();
    const password = document.getElementById('rgPass').value;
    const password2 = document.getElementById('rgPass2').value;
    const email = document.getElementById('rgMail').value.trim();
    if (password !== password2) return A.toast('两次输入的密码不一致', 'err');
    try {
      const r = await A.post('/api/auth/register', { username, password, display_name, email });
      A.toast(r.message);
      V._regDone = true;
      setTimeout(() => A.go('#/login'), 1200);
    } catch (e) { A.toast(e.message, 'err'); }
  };
})();
