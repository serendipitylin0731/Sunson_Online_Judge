/* ============================================================
   星火 OJ — 页面视图（三）：讨论区 / 题解
   ============================================================ */
(function () {
  'use strict';
  const A = App, V = window.V;
  const view = () => document.getElementById('view');

  function emptyBox(txt, sub, ico) {
    return `<div class="empty"><div class="ico">${ico || '💬'}</div><b>${A.esc(txt)}</b>
      ${sub ? `<p>${A.esc(sub)}</p>` : ''}</div>`;
  }

  V.dState = { kind: '', keyword: '', page: 1 };
  let discussRequest = 0;

  function kindBadge(kind) {
    return kind === 'solution'
      ? '<span class="badge ok">题解</span>'
      : '<span class="badge info">讨论</span>';
  }

  function userLine(u, at) {
    return `
      <b class="post-author">${A.esc(u.display_name)}</b>
      ${u.role === 'admin' ? '<span class="badge primary">管理员</span>' : ''}
      <span class="muted">·</span><span class="muted">${A.ago(at)}</span>`;
  }

  function postCard(p) {
    const title = p.kind === 'solution' ? (p.title || '题解') : (p.title || (p.excerpt || '').split('\n')[0].slice(0, 40));
    return `<div class="post-card" onclick="App.go('#/discuss/${p.id}')">
      <div class="post-like-box">
        <span class="heart">${p.my_like ? '♥' : '♡'}</span>
        <b>${p.likes}</b>
      </div>
      <div class="post-card-main">
        <div class="post-card-title">
          ${p.pinned ? '<span class="badge warn">置顶</span>' : ''}
          ${kindBadge(p.kind)}
          <span class="pt">${A.esc(title)}</span>
        </div>
        <div class="post-excerpt">${A.esc(p.excerpt || '')}</div>
        <div class="post-meta">
          ${userLine(p.user, p.created_at)}
          ${p.problem_id ? `<a class="post-problem" href="#/problem/${p.problem_id}" onclick="event.stopPropagation()">P${p.problem_id} ${A.esc(p.problem_title)}</a>` : '<span class="badge">综合讨论</span>'}
          <span class="right">💬 ${p.reply_count} 回复</span>
        </div>
      </div>
    </div>`;
  }

  // ============================================================ 讨论区列表
  function renderDiscussShell(st) {
    A.setCrumb([{ t: '讨论区' }]);
    view().innerHTML = `
      <div class="page-head">
        <div><h1>讨论区</h1><p>题目思路、题解与提问都在这里；做题卡住时先来搜一搜</p></div>
        <div class="right">
          <button class="btn btn-primary" onclick="V.newPost({})">
            ${A.user ? '✏️ 发起讨论' : '登录后发帖'}</button>
        </div>
      </div>

      <div class="grid grid-3" style="margin-bottom:18px">
        <div class="stat"><div class="ico">💬</div><div><b data-discuss-stat="total">—</b><span>全部主题</span></div></div>
        <div class="stat"><div class="ico">📘</div><div><b data-discuss-stat="solutions">—</b><span>题解</span></div></div>
        <div class="stat"><div class="ico">🔥</div><div><b data-discuss-stat="today">—</b><span>近 24 小时新帖</span></div></div>
      </div>

      <div class="card" style="margin-bottom:14px"><div class="card-body" style="padding:12px 16px">
        <div class="flex" style="gap:10px;flex-wrap:wrap">
          <div class="tabs pill" id="dKind" style="margin:0;border:0">
            ${[['', '全部'], ['solution', '题解'], ['comment', '讨论']].map(([k, t]) =>
              `<button class="tab" data-kind="${k}" onclick="V.dSet('kind','${k}')">${t}</button>`).join('')}
          </div>
          <div class="search-box" style="flex:1;min-width:200px;max-width:340px">
            ${A.icon('search', 15)}
            <input class="input" id="dKw" placeholder="搜索标题或内容，回车确认" value="${A.esc(st.keyword)}"
              onkeydown="if(event.key==='Enter')V.dSearch(this.value)">
          </div>
          <button class="btn btn-sm btn-ghost" id="dClear" onclick="V.dSearch('')">清空搜索</button>
        </div>
      </div></div>
      <div id="dResults"><div class="muted" style="padding:40px;text-align:center">加载中…</div></div>`;
  }

  V.discuss = async function () {
    const st = { ...V.dState };
    if (!document.getElementById('dResults')) renderDiscussShell(st);
    const results = document.getElementById('dResults');
    const request = ++discussRequest;
    const qs = new URLSearchParams({ page: st.page, page_size: 20 });
    if (st.kind) qs.set('kind', st.kind);
    if (st.keyword) qs.set('keyword', st.keyword);
    document.querySelectorAll('#dKind .tab').forEach((button) => {
      const active = button.dataset.kind === st.kind;
      button.classList.toggle('on', active);
      button.setAttribute('aria-pressed', String(active));
    });
    document.getElementById('dClear').style.display = st.keyword ? '' : 'none';
    results.setAttribute('aria-busy', 'true');
    let d;
    try {
      d = await A.get('/api/posts?' + qs.toString());
    } catch (e) {
      if (results.isConnected && request === discussRequest) {
        results.removeAttribute('aria-busy');
        results.innerHTML = `<div class="card"><div class="card-body">${emptyBox('讨论加载失败', e.message)}</div></div>`;
      }
      return;
    }
    if (!results.isConnected || request !== discussRequest) return;
    results.removeAttribute('aria-busy');
    view().querySelectorAll('[data-discuss-stat]').forEach((stat) => {
      stat.textContent = d.stats[stat.dataset.discussStat];
    });
    results.innerHTML = d.items.length ? `<div class="post-list">${d.items.map(postCard).join('')}</div>
        ${d.total > d.page_size ? `<div class="pager">
          <button ${d.page <= 1 ? 'disabled' : ''} onclick="V.dPage(${d.page - 1})">上一页</button>
          <span class="info">第 ${d.page} / ${Math.ceil(d.total / d.page_size)} 页 · 共 ${d.total} 帖</span>
          <button ${d.page * d.page_size >= d.total ? 'disabled' : ''} onclick="V.dPage(${d.page + 1})">下一页</button>
        </div>` : ''}`
        : `<div class="card"><div class="card-body">${emptyBox(
          st.keyword ? '没有找到相关帖子' : '讨论区还很安静',
          st.keyword ? '换个关键词试试' : '发第一个帖子，问题、思路、题解都欢迎', '🌱')}</div></div>`;
  };

  V.dSet = function (k, v) {
    A.preserveTabScroll();
    V.dState[k] = v;
    V.dState.page = 1;
    V.discuss();
  };
  V.dPage = function (p) { V.dState.page = p; V.discuss(); };
  V.dSearch = function (v) {
    V.dState.keyword = (v || '').trim();
    V.dState.page = 1;
    document.getElementById('dKw').value = V.dState.keyword;
    V.discuss();
  };

  // ============================================================ 帖子详情
  V.postDetail = async function (id) {
    const d = await A.get('/api/posts/' + id);
    A.setCrumb([{ t: '讨论区', href: '#/discuss' }, { t: d.title || '讨论' }]);
    const mine = A.user && (A.user.id === d.user.id || A.user.role === 'admin');
    const title = d.kind === 'solution' ? (d.title || '题解') : (d.title || '讨论');

    view().innerHTML = `
      <div style="margin-bottom:14px"><a class="btn btn-sm" href="#/discuss">← 返回讨论区</a></div>

      <div class="card" style="margin-bottom:16px">
        <div class="card-body" style="padding:22px 26px">
          <div class="flex" style="gap:7px;flex-wrap:wrap;margin-bottom:10px">
            ${kindBadge(d.kind)}
            ${d.pinned ? '<span class="badge warn">置顶</span>' : ''}
            ${d.problem ? `<a class="badge info" href="#/problem/${d.problem_id}">P${d.problem_id} ${A.esc(d.problem.title)}</a>` : '<span class="badge">综合讨论</span>'}
          </div>
          <h1 class="post-detail-title">${A.esc(title)}</h1>
          <div class="flex post-meta" style="margin:10px 0 18px">
            ${userLine(d.user, d.created_at)}
            ${d.updated_at ? `<span class="muted small">编辑于 ${A.fmtTime(d.updated_at)}</span>` : ''}
          </div>
          <div class="md post-content">${A.md(d.content)}</div>
          <div class="post-actions">
            <button class="btn btn-sm ${d.my_like ? 'btn-primary' : ''}" onclick="V.postLike(${d.id}, ${d.my_like ? 'true' : 'false'})">
              ${d.my_like ? '♥' : '♡'} 有帮助 ${d.likes}</button>
            <span class="small muted">${d.reply_count} 条回复</span>
            <span class="right flex" style="gap:6px">
              ${A.isAdmin() ? `<button class="btn btn-sm btn-ghost" onclick="V.pinPost(${d.id})">${d.pinned ? '取消置顶' : '置顶'}</button>` : ''}
              ${mine ? `<button class="btn btn-sm btn-ghost" style="color:var(--red)" onclick="V.delPost(${d.id})">删除</button>` : ''}
            </span>
          </div>
        </div>
      </div>

      <div class="card">
        <div class="card-head"><h3>回复（${d.replies.length}）</h3></div>
        <div class="card-body" style="padding-top:6px">
          ${d.replies.length ? d.replies.map((r) => `
            <div class="reply-item">

              <div style="flex:1;min-width:0">
                <div class="flex small" style="gap:6px">
                  <b>${A.esc(r.user.display_name)}</b>
                  ${r.user.role === 'admin' ? '<span class="badge primary">管理员</span>' : ''}
                  <span class="muted">${A.ago(r.created_at)}</span>
                  <span class="right flex" style="gap:4px">
                    <button class="btn btn-xs btn-ghost" onclick="V.postLike(${r.id}, ${r.my_like ? 'true' : 'false'}, ${d.id})">
                      ${r.my_like ? '♥' : '♡'} ${r.likes}</button>
                    ${(A.user && (A.user.id === r.user.id || A.user.role === 'admin'))
                      ? `<button class="btn btn-xs btn-ghost" style="color:var(--red)" onclick="V.delPost(${r.id}, ${d.id})">删除</button>` : ''}
                  </span>
                </div>
                <div class="md reply-content">${A.md(r.content)}</div>
              </div>
            </div>`).join('') : `<div class="empty" style="padding:26px"><div class="ico">💭</div><b>还没有回复</b><p>来说点什么吧</p></div>`}
        </div>
        <div class="card-body" style="border-top:1px solid var(--border);background:var(--bg-soft)">
          ${A.user ? `
            <div class="field" style="margin-bottom:8px">
              <textarea class="textarea" id="replyBox" rows="3" placeholder="回复这个帖子…（支持 Markdown）"></textarea>
            </div>
            <div class="flex"><span class="small muted">请友善交流，不要直接贴完整答案，先说说思路</span>
              <button class="btn btn-primary btn-sm right" onclick="V.sendReply(${d.id})">发表回复</button></div>`
            : `<div class="small muted" style="text-align:center;padding:6px">
                 <a href="#/login?next=${encodeURIComponent(location.hash)}">登录</a> 后可以回复</div>`}
        </div>
      </div>`;
  };

  V.sendReply = async function (id) {
    const box = document.getElementById('replyBox');
    const content = (box.value || '').trim();
    if (content.length < 2) return A.toast('回复内容太短了', 'err');
    try {
      await A.post('/api/posts', { reply_to: id, content });
      A.toast('回复成功');
      V.postDetail(id);
    } catch (e) { A.toast(e.message, 'err'); }
  };

  V.postLike = async function (id, liked, backTo) {
    if (!A.requireLogin()) return;
    try {
      const r = await A.post('/api/posts/' + id + '/like');
      A.toast(r.liked ? '已点赞' : '已取消点赞');
      if (backTo) V.postDetail(backTo);
      else if (A.route.startsWith('/discuss/')) V.postDetail(+A.route.split('/')[2]);
      else V.discuss();
    } catch (e) { A.toast(e.message, 'err'); }
  };

  V.delPost = async function (id, backTo) {
    if (!(await A.confirm('删除后无法恢复，确定删除这个帖子吗？', { danger: true, okText: '删除' }))) return;
    try {
      await A.del('/api/posts/' + id);
      A.toast('已删除');
      if (backTo) V.postDetail(backTo);
      else A.go('#/discuss');
    } catch (e) { A.toast(e.message, 'err'); }
  };

  V.pinPost = async function (id) {
    try {
      const r = await A.post('/api/admin/posts/' + id + '/pin');
      A.toast(r.pinned ? '已置顶' : '已取消置顶');
      V.postDetail(id);
    } catch (e) { A.toast(e.message, 'err'); }
  };

  // ============================================================ 题目页的题解 / 讨论 tab
  V.problemPosts = async function (box, p) {
    box.innerHTML = '<div style="padding:24px;text-align:center;color:var(--muted)">加载中…</div>';
    let d;
    try {
      d = await A.get(`/api/posts?problem_id=${p.id}&page_size=50`);
    } catch (e) {
      box.innerHTML = emptyBox('讨论加载失败', e.message, '😵');
      return;
    }
    box.innerHTML = `
      <div class="flex" style="margin-bottom:14px;flex-wrap:wrap">
        <span class="small muted">这道题共有 ${d.total} 个主题，其中 ${p.solution_count || 0} 篇题解</span>
        <span class="right flex" style="gap:6px">
          <button class="btn btn-sm" onclick="V.newPost({problem_id:${p.id},kind:'comment'})">发起讨论</button>
          <button class="btn btn-sm btn-primary" onclick="V.newPost({problem_id:${p.id},kind:'solution'})">写题解</button>
        </span>
      </div>
      ${d.items.length ? `<div class="post-list compact">${d.items.map((x) => `
        <div class="post-card" onclick="App.go('#/discuss/${x.id}')">
          <div class="post-like-box"><span class="heart">${x.my_like ? '♥' : '♡'}</span><b>${x.likes}</b></div>
          <div class="post-card-main">
            <div class="post-card-title">
              ${x.pinned ? '<span class="badge warn">置顶</span>' : ''}${kindBadge(x.kind)}
              <span class="pt">${A.esc(x.kind === 'solution' ? (x.title || '题解') : (x.title || (x.excerpt || '').slice(0, 42)))}</span>
            </div>
            <div class="post-excerpt">${A.esc(x.excerpt || '')}</div>
            <div class="post-meta">${userLine(x.user, x.created_at)}
              <span class="right">💬 ${x.reply_count}</span></div>
          </div>
        </div>`).join('')}</div>`
        : emptyBox('还没有人讨论这道题', '把你的思路写下来，帮到后来的同学', '✍️')}`;
  };

  // ============================================================ 发帖弹窗
  V.newPost = function (opts) {
    if (!A.user) {
      A.toast('请先登录后再发帖', 'err');
      A.go('#/login?next=' + encodeURIComponent(location.hash));
      return;
    }
    const pid = opts.problem_id || 0;
    const kind = opts.kind || 'comment';
    V._np = { problem_id: pid, kind };
    A.modal({
      title: kind === 'solution' ? '写一篇题解' : '发起讨论',
      size: 'lg',
      body: `
        ${pid ? `<div class="badge primary" style="margin-bottom:12px">P${pid} ${A.esc((V._problem && V._problem.id === pid) ? V._problem.title : '')}</div>` : ''}
        <div class="tabs pill" id="npKind" style="margin-bottom:12px">
          <button class="tab ${kind === 'solution' ? 'on' : ''}" data-k="solution"
            onclick="V.npKind('solution')">题解 / 思路</button>
          <button class="tab ${kind === 'comment' ? 'on' : ''}" data-k="comment"
            onclick="V.npKind('comment')">提问 / 讨论</button>
        </div>
        <div class="field" id="npTitleWrap" style="display:${kind === 'solution' ? '' : 'none'}">
          <label class="label">题解标题</label>
          <input class="input" id="npTitle" placeholder="例如：用前缀和把 O(n²) 降到 O(n)" maxlength="80">
        </div>
        <div class="field">
          <label class="label">内容 <span class="req">*</span></label>
          <textarea class="textarea" id="npBody" rows="10"
            placeholder="支持 Markdown：**加粗**、行内代码、python 代码块、$公式$&#10;&#10;题解建议写：思路 → 关键步骤 → 复杂度 → 参考代码"></textarea>
          <div class="hint">请勿直接抄袭他人代码；提问请附上你的思路或报错信息，方便别人帮你定位。</div>
        </div>`,
      footer: `<button class="btn" onclick="App.closeModal()">取消</button>
        <button class="btn btn-primary" onclick="V.submitPost()">发布</button>`,
    });
  };

  V.npKind = function (k) {
    V._np.kind = k;
    document.querySelectorAll('#npKind .tab').forEach((t) => t.classList.toggle('on', t.dataset.k === k));
    const w = document.getElementById('npTitleWrap');
    if (w) w.style.display = k === 'solution' ? '' : 'none';
  };

  V.submitPost = async function () {
    const t = document.getElementById('npTitle');
    const b = document.getElementById('npBody');
    const content = (b.value || '').trim();
    if (content.length < 2) return A.toast('内容太短了', 'err');
    try {
      const r = await A.post('/api/posts', {
        problem_id: V._np.problem_id, kind: V._np.kind,
        title: t ? t.value.trim() : '', content,
      });
      A.closeModal();
      A.toast('已发布');
      if (A.route.startsWith('/problem/')) {
        const p = V._problem;
        if (p) p.post_count = (p.post_count || 0) + 1;
        if (p && V._np.kind === 'solution') p.solution_count = (p.solution_count || 0) + 1;
        A.go('#/discuss/' + r.id);
      } else {
        V.discuss();
      }
    } catch (e) { A.toast(e.message, 'err'); }
  };
})();
