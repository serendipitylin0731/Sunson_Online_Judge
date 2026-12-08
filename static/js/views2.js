/* ============================================================
   星火 OJ — 页面视图（二）：资料 / 积分 / 商城 / 个人中心 / 管理后台
   ============================================================ */
(function () {
  'use strict';
  const A = App, V = window.V;
  const view = () => document.getElementById('view');

  function emptyBox(txt, sub, ico) {
    return `<div class="empty"><div class="ico">${ico || '📭'}</div><b>${A.esc(txt)}</b>
      ${sub ? `<p>${A.esc(sub)}</p>` : ''}</div>`;
  }
  function fmtSize(n) {
    if (!n) return '—';
    if (n < 1024) return n + ' B';
    if (n < 1024 * 1024) return (n / 1024).toFixed(1) + ' KB';
    return (n / 1024 / 1024).toFixed(1) + ' MB';
  }
  function extIcon(name) {
    const e = (name || '').split('.').pop().toLowerCase();
    if (['pdf'].includes(e)) return '📕';
    if (['doc', 'docx'].includes(e)) return '📘';
    if (['xls', 'xlsx', 'csv'].includes(e)) return '📗';
    if (['ppt', 'pptx'].includes(e)) return '📙';
    if (['zip', 'rar', '7z'].includes(e)) return '🗜️';
    if (['py', 'ipynb', 'md', 'txt', 'c', 'cpp', 'java'].includes(e)) return '📄';
    if (['png', 'jpg', 'jpeg', 'gif', 'webp'].includes(e)) return '🖼️';
    return '📎';
  }

  // ============================================================ 资料
  V.rState = { keyword: '', category: '' };

  V.resources = async function () {
    A.setCrumb([{ t: '资料' }]);
    const query = A.query;
    const d = await A.get('/api/resources');
    if (A.route !== '/resources' || A.query !== query) return;
    const st = V.rState;
    const cats = ['', ...(d.categories || [])];
    const items = d.items.filter((r) => {
      const kw = st.keyword.toLowerCase();
      return (!st.category || r.category === st.category) &&
        (!kw || (r.title + r.description).toLowerCase().includes(kw));
    });

    view().innerHTML = `
      <div class="page-head">
        <div><h1>学习资料</h1><p>课件、题解、模板等教学资源，管理员可直接上传文件或收藏链接</p></div>
        <div class="right">${A.isAdmin() ? '<button class="btn btn-primary" onclick="V.uploadResource()">上传资料 / 收藏链接</button>' : ''}</div>
      </div>

      <div class="card" style="margin-bottom:16px"><div class="card-body" style="padding:12px 16px">
        <div class="flex" style="gap:10px;flex-wrap:wrap">
          <div class="search-box" style="flex:1;max-width:320px">${A.icon('search', 15)}
            <input class="input" id="rKw" placeholder="搜索资料，回车确认…" value="${A.esc(st.keyword)}"
              onchange="V.rSearch(this.value)" onkeydown="if(event.key==='Enter')V.rSearch(this.value)"></div>
          <div class="flex" style="gap:6px;flex-wrap:wrap">
            ${cats.map((c) => `<span class="chip ${st.category === c ? 'on' : ''}"
              onclick="V.rState.category='${c}';V.resources()">${c || '全部'}</span>`).join('')}
          </div>
        </div>
      </div></div>

      ${items.length ? `<div class="grid grid-3">${items.map((r) => `
        <div class="card card-hover" style="display:flex;flex-direction:column">
          <div class="card-body" style="padding:16px;display:flex;flex-direction:column;gap:8px;flex:1">
            <div class="flex">
              <span style="font-size:22px">${r.kind === 'link' ? '🔗' : extIcon(r.orig_name || r.title)}</span>
              <span class="badge">${A.esc(r.category)}</span>
              <span class="right small muted">${r.kind === 'link' ? '外链' : fmtSize(r.size)}</span>
            </div>
            <div style="font-weight:650;font-size:14px;line-height:1.45">${A.esc(r.title)}</div>
            <div class="small muted" style="flex:1;line-height:1.6">${A.esc(r.description || '暂无描述')}</div>
            <div class="flex small muted">
              <span>${A.esc(r.uploader || '管理员')}</span>
              <span class="right">${A.fmtTime(r.created_at)}</span>
            </div>
            <div class="flex">
              <a class="btn btn-sm btn-primary" href="/api/resources/${r.id}/download"
                 ${r.kind === 'link' ? 'target="_blank" rel="noopener"' : ''}>
                ${r.kind === 'link' ? '打开链接' : '下载文件'}</a>
              <span class="small muted">${r.downloads} 次获取</span>
              ${A.isAdmin() ? `<button class="btn btn-sm btn-ghost right" style="color:var(--red)"
                onclick="V.delResource(${r.id})">删除</button>` : ''}
            </div>
          </div>
        </div>`).join('')}</div>`
        : `<div class="card"><div class="card-body">${emptyBox('没有资料', '管理员可以在右上角上传', '📚')}</div></div>`}`;
  };

  V.rSearch = function (v) {
    V.rState.keyword = (v || '').trim();
    V.resources();
  };

  V.uploadResource = function () {
    A.modal({
      title: '上传资料',
      body: `
        <div class="tabs pill" id="rsKind">
          <button class="tab on" data-k="file" onclick="V.rsKind('file')">上传文件</button>
          <button class="tab" data-k="link" onclick="V.rsKind('link')">收藏链接</button>
        </div>
        <div class="field"><label class="label">标题 <span class="req">*</span></label>
          <input class="input" id="rsTitle" placeholder="例如：第 3 章 循环结构课件"></div>
        <div class="form-grid">
          <div class="field"><label class="label">分类</label>
            <input class="input" id="rsCat" value="学习资料" placeholder="学习资料 / 课件 / 题解…"></div>
          <div class="field" id="rsFileWrap"><label class="label">文件</label>
            <input class="input" type="file" id="rsFile"></div>
          <div class="field" id="rsUrlWrap" style="display:none"><label class="label">链接地址</label>
            <input class="input" id="rsUrl" placeholder="https://…"></div>
        </div>
        <div class="field"><label class="label">描述</label>
          <textarea class="textarea" id="rsDesc" rows="3" placeholder="简单说明这份资料的内容"></textarea></div>`,
      footer: `<button class="btn" onclick="App.closeModal()">取消</button>
               <button class="btn btn-primary" onclick="V.doUploadResource()">保存</button>`,
    });
    V._rsKind = 'file';
  };

  V.rsKind = function (k) {
    V._rsKind = k;
    document.querySelectorAll('#rsKind .tab').forEach((t) => t.classList.toggle('on', t.dataset.k === k));
    document.getElementById('rsFileWrap').style.display = k === 'file' ? '' : 'none';
    document.getElementById('rsUrlWrap').style.display = k === 'link' ? '' : 'none';
  };

  V.doUploadResource = async function () {
    const modal = document.querySelector('#modalRoot .modal');
    const fd = new FormData();
    fd.append('title', document.getElementById('rsTitle').value.trim());
    fd.append('category', document.getElementById('rsCat').value.trim() || '学习资料');
    fd.append('description', document.getElementById('rsDesc').value.trim());
    fd.append('kind', V._rsKind);
    if (V._rsKind === 'file') {
      const f = document.getElementById('rsFile').files[0];
      if (!f) return A.toast('请选择文件', 'err');
      fd.append('file', f);
    } else {
      fd.append('url', document.getElementById('rsUrl').value.trim());
    }
    try {
      await A.api('POST', '/api/admin/resources', fd);
      if (modal?.isConnected) A.closeModal();
      A.toast('已保存');
      if (A.route === '/resources') await V.resources();
    } catch (e) { A.toast(e.message, 'err'); }
  };

  V.delResource = async function (id) {
    if (!(await A.confirm('删除后文件也会一并删除，确定吗？', { danger: true, okText: '删除' }))) return;
    try {
      await A.del('/api/admin/resources/' + id);
      A.toast('已删除');
      if (A.route === '/resources') await V.resources();
    } catch (e) { A.toast(e.message, 'err'); }
  };

  // ============================================================ 商城与积分
  function mallHeader() {
    const tabs = [
      { id: '', label: '商城商品' },
      { id: 'rank', label: '积分排行' },
      A.isAdmin() ? { id: 'redemptions', label: '学生兑换' } : { id: 'log', label: '积分明细' },
    ];
    return `
      <div class="page-head"><h1>积分商城</h1></div>
      <nav class="tabs" id="mallTabs" aria-label="积分商城栏目">
        ${tabs.map(({ id, label }) => `<a class="tab" data-mall-tab="${id}"
          href="#/mall${id ? '?tab=' + id : ''}">${label}</a>`).join('')}
      </nav>`;
  }

  V.mall = async function () {
    const renderers = A.isAdmin()
      ? { '': renderAdminMallItems, rank: renderMallRank, redemptions: renderMallRedemptions }
      : { '': renderMallItems, rank: renderMallRank, log: renderMallPointLog };
    const tab = Object.hasOwn(renderers, A.query.tab) ? A.query.tab : '';
    const page = view();
    if (!page.querySelector('#mallBody')) {
      page.innerHTML = `${mallHeader()}<div id="mallBody"></div>`;
    }
    const tabs = page.querySelector('#mallTabs');
    const selected = tabs.querySelector(`[data-mall-tab="${tab}"]`);
    for (const link of tabs.children) {
      const active = link === selected;
      link.classList.toggle('on', active);
      if (active) link.setAttribute('aria-current', 'page');
      else link.removeAttribute('aria-current');
    }
    A.setCrumb(tab
      ? [{ t: '积分商城', href: '#/mall' }, { t: selected.textContent }]
      : [{ t: '积分商城' }]);
    const panel = document.createElement('div');
    panel.innerHTML = '<div class="muted" style="padding:40px 0;text-align:center">加载中…</div>';
    const body = page.querySelector('#mallBody');
    body.replaceChildren(panel);
    try {
      await renderers[tab](panel);
    } catch (e) {
      if (panel.isConnected) panel.innerHTML = emptyBox('商城加载失败', e.message);
    }
  };

  async function renderMallRank(box) {
    const rank = await A.get('/api/points/rank');
    if (box.isConnected) box.innerHTML = V.rankTable(rank);
  }

  async function renderMallPointLog(box) {
    const log = await A.get('/api/points/log?page=1&page_size=30');
    if (!box.isConnected) return;
    const u = A.user;
    const nextLevel = (A.meta.levels || []).find((l) => l.threshold > u.points);

    box.innerHTML = `
      <p class="small muted" style="margin:0 0 12px">首次通过题目、按时完成作业和在竞赛中获得 AC 都能获得积分</p>

      <div class="grid points-summary">
        <div class="card" style="background:var(--gold-bg);border-color:var(--amber-line)">
          <div class="card-body" style="padding:20px">
            <div class="small" style="color:var(--amber)">我的积分</div>
            <div style="font-size:34px;font-weight:750;letter-spacing:-.03em;color:var(--amber);line-height:1.2">${u.points}</div>
            <div class="small" style="color:var(--amber)">${A.esc(u.level)}${nextLevel ? ' · 距 ' + nextLevel.name + ' 还差 ' + (nextLevel.threshold - u.points) + ' 分' : ' · 已满级'}</div>
          </div>
        </div>
        <div class="card"><div class="card-body" style="padding:20px">
          <div class="small muted">累计获得</div>
          <div style="font-size:26px;font-weight:700;color:var(--green)">+${log.earned}</div>
          <div class="small muted" style="margin-top:6px">共 ${log.total} 条积分记录</div>
        </div></div>
        <div class="card"><div class="card-body" style="padding:20px">
          <div class="small muted">累计消耗</div>
          <div style="font-size:26px;font-weight:700;color:var(--amber)">${log.spent}</div>
          <div class="small muted" style="margin-top:6px">兑换记录见商城页面</div>
        </div></div>
      </div>

      ${log.items.length ? `<div class="card"><div class="table-wrap"><table class="tbl">
        <thead><tr><th>时间</th><th>说明</th><th class="num">变动</th><th class="num">余额</th></tr></thead>
        <tbody>${log.items.map((l) => `<tr>
          <td class="small muted">${A.fmtDate(l.created_at)}</td>
          <td>${A.esc(l.reason)}</td>
          <td class="num" style="color:${l.delta > 0 ? '#15803d' : '#dc2626'};font-weight:600">
            ${l.delta > 0 ? '+' : ''}${l.delta}</td>
          <td class="num muted">${l.balance}</td>
        </tr>`).join('')}</tbody></table></div></div>`
        : `<div class="card"><div class="card-body">${emptyBox('还没有积分记录', '去做几道题吧', '🌱')}</div></div>`}`;
  }

  V.rankTable = function (rank) {
    if (!rank.length) return `<div class="card"><div class="card-body">${emptyBox('还没有排行数据')}</div></div>`;
    return `<div class="card">
      <div class="card-head"><h3>积分排行榜</h3><div class="right small muted">前 ${rank.length} 名</div></div>
      <div class="table-wrap"><table class="tbl">
        <thead><tr><th style="width:70px">名次</th><th>用户</th><th>等级</th>
          <th class="num" style="width:100px">通过题数</th><th class="num" style="width:100px">积分</th></tr></thead>
        <tbody>${rank.map((u) => `<tr>
          <td><span class="medal ${u.rank <= 3 ? 'm' + u.rank : ''}">${u.rank}</span></td>
          <td><div class="flex">
            <div><div class="cell-title">${A.esc(u.display_name)}</div>
            ${A.isAdmin() ? `<div class="cell-sub">${A.esc(u.username)}</div>` : ''}</div></div></td>
          <td class="small muted">${A.esc(u.level)}</td>
          <td class="num small">${u.solved}</td>
          <td class="num"><b style="color:var(--amber)">${u.points}</b></td>
        </tr>`).join('')}</tbody></table></div></div>`;
  };

  async function renderMallItems(box) {
    const [items, redemptions] = await Promise.all([
      A.get('/api/mall'),
      A.get('/api/redemptions'),
    ]);
    if (!box.isConnected) return;
    const myPoints = A.user.points;

    box.innerHTML = `
      <div class="flex" style="flex-wrap:wrap;gap:8px;margin-bottom:12px">
        <p class="small muted" style="margin:0">用积分兑换奖品，兑换后凭记录找管理员领取</p>
        <span class="pts-chip right">🪙 ${myPoints} <small>可用积分</small></span>
      </div>

      ${items.length ? `<div class="grid grid-auto">${items.map((it) => {
        const out = it.stock === 0;
        const afford = myPoints >= it.cost;
        return `<div class="card mall-card">
          <div class="mall-cover">${A.esc(it.icon || '🎁')}</div>
          <div class="mall-body">
            <div class="flex"><span class="mall-name">${A.esc(it.name)}</span>
              ${it.stock >= 0 ? `<span class="badge right">余 ${it.stock}</span>` : '<span class="badge right">不限量</span>'}</div>
            <div class="mall-desc">${A.esc(it.description || '')}</div>
            <div class="mall-foot">
              <span class="cost">🪙 ${it.cost}<small>积分</small></span>
              <div class="right flex" style="gap:6px">
                <button class="btn btn-sm ${afford && !out ? 'btn-primary' : ''}" ${out ? 'disabled' : ''}
                  data-item-name="${A.esc(it.name)}" onclick="V.redeem(${it.id}, this.dataset.itemName, ${it.cost})">
                  ${out ? '已兑完' : (afford ? '兑换' : '积分不足')}</button>
              </div>
            </div>
          </div>
        </div>`;
      }).join('')}</div>` : `<div class="card"><div class="card-body">${emptyBox('商城还没有商品', '', '🎁')}</div></div>`}

      <div class="card" style="margin-top:20px">
        <div class="card-head"><h3>我的兑换记录</h3></div>
        ${redemptions.length ? `<div class="table-wrap"><table class="tbl">
          <thead><tr><th>商品</th><th class="num">数量</th><th class="num">花费</th><th>状态</th><th>时间</th><th>备注</th></tr></thead>
          <tbody>${redemptions.map((r) => `<tr>
            <td class="cell-title">${A.esc(r.item_name)}</td>
            <td class="num">${r.count}</td>
            <td class="num">${r.cost}</td>
            <td>${V.redStatus(r.status)}</td>
            <td class="small muted">${A.fmtDate(r.created_at)}</td>
            <td class="small muted">${A.esc(r.admin_note || r.note || '—')}</td>
          </tr>`).join('')}</tbody></table></div>`
          : `<div class="card-body">${emptyBox('还没有兑换记录', '攒够积分来换点东西吧', '🧾')}</div>`}
      </div>`;
  }

  V.redStatus = function (s) {
    return { pending: '<span class="badge warn">待处理</span>', approved: '<span class="badge info">已受理</span>',
      delivered: '<span class="badge ok">已领取</span>', rejected: '<span class="badge err">已驳回（积分退回）</span>' }[s] || s;
  };

  V.redeem = async function (id, name, cost) {
    if (!A.user) return A.go('#/login');
    if (A.isAdmin()) return A.go('#/mall');
    const ok = await A.confirm(`确定用 <b>${cost}</b> 积分兑换「${A.esc(name)}」吗？<br>
      <span class="small muted">兑换后积分立即扣除，请到管理员处领取实物。</span>`,
      { title: '确认兑换', okText: '确认兑换' });
    if (!ok) return;
    try {
      const r = await A.post(`/api/mall/${id}/redeem`, { count: 1 });
      A.user.points = r.points;
      A.renderTop(); A.renderSide();
      A.toast(r.message);
      if (A.route === '/mall' && !A.query.tab) await V.mall();
    } catch (e) { A.toast(e.message, 'err'); }
  };

  // ============================================================ 个人中心
  let profileRender = 0;
  V.profile = async function (tab = 'set') {
    if (!A.requireLogin()) return;
    if (document.getElementById('pfBody')) A.preserveTabScroll();
    const render = ++profileRender;
    const d = await A.refreshMe();
    if (render !== profileRender || A.route !== '/profile') return;
    if (!d) {
      if (A.requireLogin()) throw new Error('账号资料加载失败');
      return;
    }
    const u = d.user, st = d.stats;
    const isAdmin = u.role === 'admin';
    if (isAdmin && tab === 'red') tab = 'set';
    A.setCrumb([{ t: '个人中心' }]);

    view().innerHTML = `
      <div class="card" style="margin-bottom:18px">
        <div class="card-body" style="padding:22px 24px;display:flex;gap:18px;align-items:center;flex-wrap:wrap">

          <div style="flex:1;min-width:180px">
            <div class="flex" style="gap:8px">
              <h1 style="font-size:20px">${A.esc(u.display_name)}</h1>
              ${isAdmin ? '<span class="badge primary">管理员</span>'
                : `<span class="badge" style="background:var(--amber-soft);color:var(--amber)">${A.esc(u.level)}</span>`}
            </div>
            <div class="small muted" style="margin-top:3px">${u.uid ? 'UID' : '登录标识'} ${A.esc(u.username)} · 注册于 ${A.fmtDate(u.created_at)}</div>
            <div class="small" style="margin-top:6px;color:var(--text-2)">${A.esc(u.bio || '这个人很懒，什么都没写。')}</div>
          </div>
          <div class="flex" style="gap:22px">
            <div style="text-align:center"><div style="font-size:20px;font-weight:700">${st.solved}</div><div class="small muted">通过题目</div></div>
            <div style="text-align:center"><div style="font-size:20px;font-weight:700">${st.submissions}</div><div class="small muted">提交次数</div></div>
            ${isAdmin ? '' : `<div style="text-align:center"><div style="font-size:20px;font-weight:700;color:var(--amber)">${u.points}</div><div class="small muted">积分</div></div>`}
            ${st.rank === null ? '' : `<div style="text-align:center"><div style="font-size:20px;font-weight:700">#${st.rank}</div><div class="small muted">排名</div></div>`}
          </div>
        </div>
      </div>

      <div class="tabs">
        <button class="tab ${tab === 'set' ? 'on' : ''}" onclick="V.profile()">账号设置</button>
        <button class="tab ${tab === 'subs' ? 'on' : ''}" onclick="V.profile('subs')">我的提交</button>
        ${isAdmin ? '' : `<button class="tab ${tab === 'red' ? 'on' : ''}" onclick="V.profile('red')">我的兑换</button>`}
      </div>
      <div id="pfBody"></div>`;

    const box = document.getElementById('pfBody');
    if (tab === 'subs') {
      const subs = await A.get('/api/submissions?mine=1&page_size=20');
      box.innerHTML = subs.items.length ? `<div class="card"><div class="table-wrap"><table class="tbl">
        <thead><tr><th>#</th><th>状态</th><th>题目</th><th class="num">得分</th><th class="num">耗时</th><th class="num">时间</th></tr></thead>
        <tbody>${subs.items.map((s) => `<tr class="row-link" onclick="App.go('#/submission/${s.id}')">
          <td class="mono small muted">${s.id}</td><td>${A.statusBadge(s.status)}</td>
          <td class="cell-title">${A.esc(s.problem_title)}</td>
          <td class="num small">${s.score}</td><td class="num">${A.timeBadge(s.time_used)}</td>
          <td class="num small muted">${A.fmtDate(s.created_at)}</td></tr>`).join('')}</tbody></table></div>
        <div style="padding:12px 16px"><a class="btn btn-sm" href="#/submissions">查看全部记录</a></div></div>`
        : `<div class="card"><div class="card-body">${emptyBox('还没有提交记录', '去题库挑一道题吧', '📝')}</div></div>`;
    }

    if (tab === 'red') {
      const rs = await A.get('/api/redemptions');
      box.innerHTML = rs.length ? `<div class="card"><div class="table-wrap"><table class="tbl">
        <thead><tr><th>商品</th><th class="num">数量</th><th class="num">花费</th><th>状态</th><th>时间</th><th>备注</th></tr></thead>
        <tbody>${rs.map((r) => `<tr><td class="cell-title">${A.esc(r.item_name)}</td>
          <td class="num">${r.count}</td><td class="num">${r.cost}</td>
          <td>${V.redStatus(r.status)}</td><td class="small muted">${A.fmtDate(r.created_at)}</td>
          <td class="small muted">${A.esc(r.admin_note || r.note || '—')}</td></tr>`).join('')}</tbody></table></div></div>`
        : `<div class="card"><div class="card-body">${emptyBox('还没有兑换记录', '', '🧾')}</div></div>`;
    }

    if (tab === 'set') {
      const nameReadOnly = u.role === 'user' || u.name_locked;
      box.innerHTML = `<div class="card"><div class="card-head"><h3>个人资料</h3></div>
        <form class="card-body" id="profileForm" onsubmit="event.preventDefault(); V.saveProfile(this)">
          <div class="form-grid">
            ${u.role === 'user' || u.uid ? `<div class="field"><label class="label" for="pfUid">UID</label>
              <input class="input" id="pfUid" readonly value="${A.esc(u.uid || '')}" placeholder="待管理员分配"></div>` : ''}
            <div class="field"><label class="label" for="pfName">昵称</label>
              <input class="input" id="pfName" name="display_name" required maxlength="20" value="${A.esc(u.display_name)}"></div>
            <div class="field"><label class="label" for="pfRealName">真实姓名</label>
              <input class="input" id="pfRealName" name="real_name" autocomplete="name" maxlength="20" value="${A.esc(u.real_name || '')}"
                ${nameReadOnly ? 'readonly aria-describedby="pfNameLocked" placeholder="待管理员补录"' : 'placeholder="选填"'}>
              ${nameReadOnly ? '<div class="hint" id="pfNameLocked">姓名和 UID 由管理员管理。</div>' : ''}
            </div>
            <div class="field"><label class="label" for="pfMail">邮箱</label>
              <input class="input" id="pfMail" name="email" inputmode="email" autocomplete="email" value="${A.esc(u.email || '')}" placeholder="选填"></div>
          </div>
          <div class="field"><label class="label" for="pfBio">个性签名</label>
            <textarea class="textarea" id="pfBio" name="bio" rows="3" placeholder="介绍一下自己">${A.esc(u.bio || '')}</textarea></div>
          <div class="flex" style="flex-wrap:wrap">
            <button class="btn btn-primary" type="submit">保存资料</button>
            <button class="btn" type="button" onclick="V.openPasswordDialog()">修改密码</button>
            <button class="btn btn-danger right" type="button" onclick="V.logout()">退出登录</button>
          </div>
        </form>
      </div>`;
    }
  };

  V.saveProfile = async function (form) {
    const fields = form.elements;
    const data = { display_name: fields.display_name.value.trim(), email: fields.email.value.trim(), bio: fields.bio.value.trim() };
    if (!fields.real_name.readOnly) data.real_name = fields.real_name.value.trim();
    const submit = form.querySelector('[type="submit"]');
    submit.disabled = true;
    try {
      const r = await A.post('/api/auth/profile', data);
      A.setUser(r.user);
      A.toast('资料已保存');
      if (form.isConnected && A.route === '/profile') await V.profile();
    } catch (e) { A.toast(e.message, 'err'); }
    finally { submit.disabled = false; }
  };

  V.openPasswordDialog = function () {
    A.modal({
      title: '修改密码',
      size: 'sm',
      body: `<form id="profilePasswordForm" onsubmit="event.preventDefault(); V.savePassword(this)">
        <div class="field"><label class="label" for="pwOld">原密码</label>
          <input class="input" type="password" id="pwOld" name="old_password" autocomplete="current-password" required></div>
        <div class="field"><label class="label" for="pwNew">新密码</label>
          <input class="input" type="password" id="pwNew" name="new_password" autocomplete="new-password" required minlength="6" placeholder="至少 6 位"></div>
        <div class="field"><label class="label" for="pwNew2">确认新密码</label>
          <input class="input" type="password" id="pwNew2" name="confirmation" autocomplete="new-password" required></div>
      </form>`,
      footer: `<button class="btn" type="button" onclick="App.closeModal()">取消</button>
        <button class="btn btn-primary" id="profilePasswordSubmit" type="submit" form="profilePasswordForm">更新密码</button>`,
      onMount(el) {
        el.setAttribute('role', 'dialog');
        el.setAttribute('aria-label', '修改密码');
        el.setAttribute('aria-modal', 'true');
        el.querySelector('#pwOld').focus();
      },
    });
  };

  V.savePassword = async function (form) {
    const { old_password, new_password, confirmation } = form.elements;
    if (new_password.value !== confirmation.value) return A.toast('两次输入的新密码不一致', 'err');
    const submit = document.getElementById('profilePasswordSubmit');
    submit.disabled = true;
    try {
      await A.post('/api/auth/password', { old_password: old_password.value, new_password: new_password.value });
      if (form.isConnected) A.closeModal();
      A.toast('密码已更新');
    } catch (e) { A.toast(e.message, 'err'); }
    finally { submit.disabled = false; }
  };

  V.logout = async function () {
    if (!(await A.confirm('确定要退出登录吗？'))) return;
    try { await A.post('/api/auth/logout'); } catch (e) {}
    A.user = null; A.renderTop(); A.renderSide();
    A.go('#/'); location.reload();
  };

  // ============================================================
  // 管理后台
  // ============================================================
  V.adminTab = 'overview';
  const ATABS = [
    ['overview', '概览', 'chart'], ['users', '用户', 'user'], ['classes', '班级', 'layers'],
    ['plagiarism', '代码查重', 'scan'], ['settings', '设置', 'shield'],
  ];

  V.admin = async function () {
    if (!A.requireLogin()) return;
    if (!A.isAdmin()) {
      view().innerHTML = `<div class="card"><div class="card-body">${emptyBox('需要管理员权限', '', '🔒')}</div></div>`;
      return;
    }
    const tab = A.query.tab;
    if (['problems', 'contests', 'assignments', 'resources', 'mall'].includes(tab)) return A.go(`#/${tab}`, true);
    if (tab === 'redemptions') return A.go('#/mall?tab=redemptions', true);
    if (ATABS.some(([key]) => key === tab)) V.adminTab = tab;
    A.setCrumb([{ t: '管理后台' }]);
    view().innerHTML = `
      <div class="page-head"><h1>管理后台</h1>
        <div class="right small muted">当前管理员：${A.esc(A.user.display_name)}</div></div>
      <div class="tabs pill">
        ${ATABS.map(([k, t]) => `<a class="tab ${V.adminTab === k ? 'on' : ''}"
          href="#/admin?tab=${k}">${t}</a>`).join('')}
      </div>
      <div id="adBody"><div style="padding:40px;text-align:center;color:var(--muted)">加载中…</div></div>`;
    const fns = {
      overview: V.adOverview, users: V.adUsers, classes: V.adClasses,
      plagiarism: V.adPlagiarism, settings: V.adSettings,
    };
    await (fns[V.adminTab] || V.adOverview)();
  };

  // ---------- 概览
  V.adOverview = async function () {
    const box = document.getElementById('adBody');
    const query = A.query;
    const period = Object.hasOwn(A.submissionPeriods, query.period) ? query.period : '24h';
    const [d, announcements] = await Promise.all([
      A.get('/api/admin/overview?period=' + period),
      A.get('/api/admin/announcements'),
    ]);
    if (!box?.isConnected || A.route !== '/admin' || V.adminTab !== 'overview' || A.query !== query) return;
    const s = d.stats;
    const maxC = Math.max(1, ...d.by_status.map((x) => x.c));
    box.innerHTML = `
      <div class="admin-overview-summary">
        <div class="admin-overview-stats">
          <div class="stat"><div class="ico">${A.icon('user', 19)}</div><div><b>${s.users}</b><span>注册用户${s.pending_users ? ' · ' + s.pending_users + ' 待审核' : ''}</span></div></div>
          <div class="stat"><div class="ico">${A.icon('list', 19)}</div><div><b>${s.problems}</b><span>题目</span></div></div>
          <div class="stat"><div class="ico">${A.icon('code', 19)}</div><div><b>${s.submissions}</b><span>提交（近 24h ${s.today_submissions}）</span></div></div>
          <a class="stat" href="#/mall?tab=redemptions"><div class="ico">${A.icon('gift', 19)}</div><div><b>${s.pending_redemptions}</b><span>待处理兑换</span></div></a>
        </div>
        <div class="card"><div class="card-head admin-overview-chart-head">
          <h3>近期评测状态分布</h3>
          <div class="right">
            <select class="select input-sm" aria-label="评测时间范围" onchange="App.go('#/admin?tab=overview&amp;period=' + this.value)">
              ${Object.entries(A.submissionPeriods).map(([key, label]) => `<option value="${key}" ${key === period ? 'selected' : ''}>${label}</option>`).join('')}
            </select>
            <a class="btn btn-sm" href="#/submissions?period=${period}">最近提交</a>
          </div>
        </div>
          <div class="card-body admin-overview-chart">
            ${d.by_status.length ? d.by_status.map((x) => `<div class="admin-overview-status small">
              <span>${A.statusBadge(x.status)}</span>
              <div class="progress" aria-hidden="true"><i style="width:${Math.round(x.c / maxC * 100)}%"></i></div>
              <span class="num muted">${x.c}</span>
            </div>`).join('') : '<p class="muted small">暂无数据</p>'}
          </div></div>
      </div>
      ${d.admin_default_password ? `<div class="card" style="margin-bottom:18px;border-color:var(--red-line);background:var(--red-soft)">
        <div class="card-body" style="padding:14px 18px">
          <span class="badge" style="background:var(--red-soft);color:var(--red)">安全提醒</span>
          管理员还在用默认密码 <code>admin123</code>，局域网内任何人都能登录后台改题库、看成绩。
          <a href="#/profile" style="margin-left:8px">去改密码 →</a>
        </div></div>` : ''}
      ${s.pending_users ? `<div class="card" style="margin-bottom:18px;border-color:var(--amber-line);background:var(--amber-soft)">
        <div class="card-body" style="padding:14px 18px">
          <span class="badge warn">待处理</span> 有 <b>${s.pending_users}</b> 个注册申请等待审核
          <a class="btn btn-sm btn-primary" style="margin-left:10px" href="#/admin?tab=users">去审核</a>
        </div></div>` : ''}
      <div class="card"><div class="card-head"><h3>公告管理</h3>
        <div class="right"><button class="btn btn-sm btn-primary" onclick="V.adNewAnn()">+ 发布公告</button></div></div>
        <div class="card-body" style="padding-top:8px">
          ${announcements.map((a) => `<div class="list-item" style="flex-wrap:wrap">
            <div class="ico">${a.pinned ? '📢' : '📄'}</div>
            <div style="min-width:0;flex:1">
              <div class="ann-title">${A.esc(a.title)} ${a.pinned ? '<span class="badge primary">置顶</span>' : ''}
                <span class="badge ${a.show_on_home ? 'ok' : ''}">${a.show_on_home ? '首页显示' : '首页隐藏'}</span></div>
              <div class="ann-body md">${A.md((a.content || '').slice(0, 160))}</div>
              <div class="small muted">${A.fmtDate(a.created_at)}</div>
            </div>
            <div class="flex" style="flex-wrap:wrap">
              <button type="button" class="btn btn-sm" onclick="V.adSetAnnHome(${a.id}, ${!a.show_on_home}, this)">${a.show_on_home ? '从首页隐藏' : '在首页显示'}</button>
              <button type="button" class="btn btn-sm btn-ghost" style="color:var(--red)" onclick="V.adDelAnn(${a.id})">删除</button>
            </div>
          </div>`).join('') || emptyBox('暂无公告')}
        </div></div>`;
  };

  // ---------- 题目管理
  async function refreshProblemLibrary() {
    await A.refreshMeta();
    if (A.route === '/problems') await V.problems();
  }

  V.manageProblemTags = async function (selected = '') {
    const url = '/api/admin/problem-tags';
    try {
      const tags = await A.get(url);
      const groups = new Map();
      for (const tag of tags) {
        if (!groups.has(tag.category)) groups.set(tag.category, []);
        groups.get(tag.category).push(tag);
      }
      const modal = A.modal({
        title: '管理题目标签',
        body: `<form id="problemTagForm">
          <div class="field"><label class="label" for="problemTagChoice">选择标签</label>
            <select class="select" id="problemTagChoice" name="id">
              <option value="">新增标签</option>
              ${Array.from(groups, ([category, items]) => `<optgroup label="${A.esc(category || '未分类')}">
                ${items.map((tag) => `<option value="${tag.id}" ${tag.id === selected ? 'selected' : ''}>${A.esc(tag.name)}</option>`).join('')}
              </optgroup>`).join('')}
            </select></div>
          <div class="form-grid">
            <div class="field"><label class="label" for="problemTagName">标签名称</label>
              <input class="input" id="problemTagName" name="name" required maxlength="40"></div>
            <div class="field"><label class="label" for="problemTagCategory">分类</label>
              <input class="input" id="problemTagCategory" name="category" list="problemTagCategories" maxlength="40" placeholder="未分类">
              <datalist id="problemTagCategories">${Array.from(groups.keys()).filter(Boolean).map((category) =>
                `<option value="${A.esc(category)}"></option>`).join('')}</datalist>
            </div>
          </div>
        </form>`,
        footer: `<button class="btn btn-ghost" id="deleteProblemTag" style="color:var(--red)" hidden>删除标签</button>
          <button class="btn" onclick="App.closeModal()">关闭</button>
          <button class="btn btn-primary" id="saveProblemTag" type="submit" form="problemTagForm">保存</button>`,
      });
      const form = modal.querySelector('#problemTagForm');
      const { id, name, category } = form.elements;
      const save = modal.querySelector('#saveProblemTag');
      const remove = modal.querySelector('#deleteProblemTag');
      function selectTag() {
        const tag = tags.find((item) => item.id === Number(id.value));
        name.value = tag?.name || '';
        category.value = tag?.category || '';
        remove.hidden = !tag;
      }
      async function refresh(message) {
        A.toast(message);
        await refreshProblemLibrary();
      }
      id.addEventListener('change', selectTag);
      selectTag();
      form.addEventListener('submit', async (event) => {
        event.preventDefault();
        const tagId = Number(id.value);
        const payload = { name: name.value, category: category.value };
        save.disabled = true;
        remove.disabled = true;
        try {
          const result = tagId ? await A.put(`${url}/${tagId}`, payload) : await A.post(url, payload);
          await refresh('标签已保存');
          if (modal.isConnected) await V.manageProblemTags(tagId || result.id);
        } catch (e) { A.toast(e.message, 'err'); }
        finally { save.disabled = false; remove.disabled = false; }
      });
      remove.addEventListener('click', async () => {
        const tag = tags.find((item) => item.id === Number(id.value));
        if (!tag) return;
        if (!(await A.confirm(`确定从题库移除标签「${A.esc(tag.name)}」？`, { danger: true, okText: '删除' }))) {
          V.manageProblemTags(tag.id);
          return;
        }
        try {
          await A.del(`${url}/${tag.id}`);
          await refresh('标签已删除');
          if (A.route === '/problems' && !document.querySelector('#modalRoot .modal')) {
            await V.manageProblemTags();
          }
        } catch (e) { A.toast(e.message, 'err'); }
      });
    } catch (e) { A.toast(e.message, 'err'); }
  };

  V.adminDelProblem = async function (id) {
    if (!(await A.confirm('删除题目会同时删除测试数据，确定吗？', { danger: true, okText: '删除' }))) return;
    try {
      await A.del('/api/admin/problems/' + id);
      A.toast('题目已删除');
      await refreshProblemLibrary();
    } catch (e) { A.toast(e.message, 'err'); }
  };

  // ---------- 题目表单
  const checkingProblemForms = new WeakSet();

  function distributeProblemPoints(count, total = 100n) {
    if (!count) return [];
    const size = BigInt(count);
    const base = total / size;
    const extra = Number(total % size);
    return Array.from({ length: count }, (_, i) => String(base + (i < extra ? 1n : 0n)));
  }

  V.adminNewProblem = function () {
    V.pf = {
      id: null, title: '', difficulty: A.meta.difficulties[0], tags: [], time_limit: 1000, memory_limit: 256,
      visible: true, contest_only: false, description: '', input_desc: '', output_desc: '',
      hint: '', source: '', templated: false, code_template: '',
      score_mode: 'tests', blank_keys: [], blank_points: [], reference_code: '',
      samples: [{ input: '', output: '' }], testcases: [{ input: '', output: '' }],
    };
    V.openProblemForm();
  };

  V.adminEditProblem = async function (id) {
    const p = await A.get('/api/admin/problems/' + id);
    const testcases = p.testcases?.length ? p.testcases.map((test) => ({ ...test })) : [{ input: '', output: '' }];
    const blankKeys = p.blank_keys || [];
    const byBlank = p.score_mode === 'blanks';
    const defaults = distributeProblemPoints(byBlank ? blankKeys.length : enteredCases(testcases).length);
    const weights = (p.case_points || []).map(String);
    const custom = weights.length === defaults.length &&
      (p.case_points_custom ?? weights.some((weight, i) => weight !== defaults[i]));
    if (custom && !byBlank) {
      enteredCases(testcases).forEach((test, i) => { test.points = weights[i]; });
    }
    V.pf = {
      id: p.id, title: p.title, difficulty: p.difficulty, tags: p.tags || [],
      time_limit: p.time_limit, memory_limit: p.memory_limit,
      visible: !!p.visible, contest_only: !!p.contest_only,
      description: p.description, input_desc: p.input_desc, output_desc: p.output_desc,
      hint: p.hint, source: p.source,
      templated: Boolean(p.code_template), code_template: p.code_template || '',
      score_mode: p.score_mode || 'tests', blank_keys: blankKeys, blank_points: custom && byBlank ? weights : [],
      reference_code: p.reference_code || '',
      samples: (p.samples && p.samples.length) ? p.samples : [{ input: '', output: '' }],
      testcases,
    };
    V.openProblemForm();
  };

  V.openProblemForm = function () {
    const f = V.pf;
    A.modal({
      title: (f.id ? '编辑题目 #' + f.id : '新建题目'),
      size: 'lg',
      body: V.problemFormHtml(),
      footer: `<button class="btn" onclick="App.closeModal()">取消</button>
        <button class="btn btn-primary" id="pfSaveBtn" onclick="V.saveProblem()">保存题目</button>`,
    });
  };

  function problemTagPicker(tags) {
    return `<select class="select" id="problemTagAdd" onchange="V.pfChangeTags(this.value)">
      <option value="">添加标签</option>${A.tagOptions('', tags)}</select>
      ${tags.map((tag, i) => `<button type="button" class="btn btn-sm" onclick="V.pfChangeTags('', ${i})"
        aria-label="移除标签 ${A.esc(tag)}">${A.esc(tag)} ×</button>`).join('')}`;
  }

  function problemPointEntries(form) {
    const byBlank = form.templated && form.score_mode === 'blanks';
    const rows = byBlank ? form.blank_keys.map((_, index) => ({ index, points: form.blank_points[index] }))
      : form.testcases.flatMap((test, index) => caseEntered(test) ? [{ index, points: test.points }] : []);
    const defaults = distributeProblemPoints(rows.length);
    return rows.map(({ index, points }, i) => ({ index, custom: points !== undefined, value: points ?? defaults[i] }));
  }

  function validProblemPoints(points) { return /^[0-9]+$/.test(points); }

  function problemPointTotal(entries) {
    let total = 0n;
    for (const { value } of entries) {
      if (!validProblemPoints(value)) return '满分待确认';
      total += BigInt(value);
    }
    return `满分 ${total} 分`;
  }

  function problemPointsHtml(form) {
    const entries = problemPointEntries(form);
    if (!entries.length) return '';
    const name = form.templated && form.score_mode === 'blanks' ? '填空' : '测试点';
    return `<div class="problem-points-title">
        <h3>分项分值</h3><output id="pfPointTotal" aria-live="polite">${problemPointTotal(entries)}</output>
        <button class="btn btn-sm" type="button" id="pfResetPoints" onclick="V.pfResetPoints()">恢复 100 分均分</button>
      </div>
      <p class="hint">每个${name}可填零或正整数。</p>
      <div class="problem-points-distribute">
        <label for="pfPointTarget">指定总分</label>
        <input class="input mono" type="text" id="pfPointTarget" inputmode="numeric" pattern="[0-9]+" placeholder="例如 100">
        <button class="btn btn-sm" type="button" id="pfDistributePoints" onclick="V.pfDistributePoints()">平均分配</button>
      </div>
      <div class="problem-point-fields" id="pfPointFields">${entries.map(({ index, value }) => `
        <div class="problem-point-field">
          <label for="pfPoint${index}">${name} ${index + 1}</label>
          <input class="input mono" type="text" id="pfPoint${index}" data-case-index="${index}"
            inputmode="numeric" pattern="[0-9]+" required value="${A.esc(value)}"
            aria-invalid="${!validProblemPoints(value)}" oninput="V.pfSetPoints(this)">
        </div>`).join('')}</div>`;
  }

  function refreshProblemPoints() {
    const panel = document.getElementById('pfPoints');
    const scroll = panel.querySelector('#pfPointFields')?.scrollTop || 0;
    panel.innerHTML = problemPointsHtml(V.pf);
    const fields = panel.querySelector('#pfPointFields');
    if (fields) fields.scrollTop = scroll;
  }

  function storeProblemPoints(form, entries) {
    const byBlank = form.templated && form.score_mode === 'blanks';
    for (const { index, value } of entries) {
      if (byBlank) form.blank_points[index] = value;
      else form.testcases[index].points = value;
    }
  }

  V.pfSetPoints = function (input) {
    const entries = problemPointEntries(V.pf);
    const index = Number(input.dataset.caseIndex);
    const entry = entries.find((row) => row.index === index);
    entry.value = input.value;
    storeProblemPoints(V.pf, entries);
    input.setAttribute('aria-invalid', String(!validProblemPoints(input.value)));
    document.getElementById('pfPointTotal').textContent = problemPointTotal(entries);
  };

  V.pfDistributePoints = function () {
    const input = document.getElementById('pfPointTarget');
    if (!validProblemPoints(input.value)) {
      input.focus();
      return A.toast('总分必须是非负整数', 'err');
    }
    const f = V.pf;
    const entries = problemPointEntries(f);
    const points = distributeProblemPoints(entries.length, BigInt(input.value));
    entries.forEach((entry, i) => { entry.value = points[i]; });
    storeProblemPoints(f, entries);
    refreshProblemPoints();
    document.getElementById('pfDistributePoints').focus();
  };

  V.pfResetPoints = function () {
    const f = V.pf;
    if (f.templated && f.score_mode === 'blanks') f.blank_points = [];
    else f.testcases.forEach((test) => { delete test.points; });
    refreshProblemPoints();
    document.getElementById('pfResetPoints').focus();
  };

  V.problemFormHtml = function () {
    const f = V.pf;
    const byBlank = f.templated && f.score_mode === 'blanks';
    return `
      <div class="form-grid">
        <div class="field"><label class="label">标题 <span class="req">*</span></label>
          <input class="input" id="fTitle" value="${A.esc(f.title)}" oninput="V.pf.title=this.value"></div>
        <div class="form-grid">
          <div class="field"><label class="label">难度</label>
            <select class="select" onchange="V.pf.difficulty=this.value">
              ${A.diffOptions(f.difficulty)}
            </select></div>
          <div class="field"><label class="label">来源</label>
            <input class="input" value="${A.esc(f.source)}" placeholder="如：课后练习" oninput="V.pf.source=this.value"></div>
        </div>
      </div>
      <div class="form-grid">
        <div class="field"><label class="label">时间限制 (ms)</label>
          <input class="input" type="number" value="${f.time_limit}" oninput="V.pf.time_limit=+this.value"></div>
        <div class="field"><label class="label">内存限制 (MB)</label>
          <input class="input" type="number" value="${f.memory_limit}" oninput="V.pf.memory_limit=+this.value"></div>
      </div>
      <div class="field"><label class="label" for="problemTagAdd">标签</label>
        <div class="problem-tag-picker" id="problemTagPicker">${problemTagPicker(f.tags)}</div></div>
      <div class="flex" style="gap:18px;margin-bottom:14px">
        <label class="check"><input type="checkbox" ${f.visible ? 'checked' : ''}
          onchange="V.pf.visible=this.checked"> 公开到题库</label>
        <label class="check"><input type="checkbox" ${f.contest_only ? 'checked' : ''}
          onchange="V.pf.contest_only=this.checked"> 仅比赛可见</label>
      </div>

      <div class="field">
        <label class="label" for="pfMode">题型</label>
        <select class="select" id="pfMode" onchange="V.pf.templated=this.value==='template';V.refreshPf()">
          <option value="programming" ${f.templated ? '' : 'selected'}>普通编程</option>
          <option value="template" ${f.templated ? 'selected' : ''}>代码填空 / 局部实现</option>
        </select>
      </div>
      <div class="field" id="pfTemplate" ${f.templated ? '' : 'hidden'}>
        <label class="label" for="pfScoreMode">填空计分方式</label>
        <select class="select" id="pfScoreMode" onchange="V.pf.score_mode=this.value;V.refreshPf()">
          <option value="tests" ${byBlank ? '' : 'selected'}>运行测试点</option>
          <option value="blanks" ${byBlank ? 'selected' : ''}>按空计分</option>
        </select>
        <label class="label" for="pfCodeTemplate">Python 代码模板</label>
        <div class="flex template-actions">
          <button type="button" class="btn btn-sm" onclick="V.pfInsertCodeRegion('blank')">插入填空</button>
          <button type="button" class="btn btn-sm" onclick="V.pfInsertCodeRegion('block')">标记自由编辑区</button>
        </div>
        <textarea class="textarea mono" id="pfCodeTemplate" rows="8" spellcheck="false"
          placeholder="print({{填空}})" oninput="V.pf.code_template=this.value">${A.esc(f.code_template)}</textarea>
        <div class="hint">${byBlank ? '按空计分只使用单行填空，与答案文件中的任意一行匹配即可得分。' : '填空接受单行 Python 表达式，也可标记整行作为自由编辑区。'}</div>
      </div>

      <div class="field"><label class="label">题目描述</label>
        <textarea class="textarea" rows="5" placeholder="支持 Markdown，用 $a$ 表示数学符号"
          oninput="V.pf.description=this.value">${A.esc(f.description)}</textarea></div>
      <div class="form-grid">
        <div class="field"><label class="label">输入格式</label>
          <textarea class="textarea" rows="3" oninput="V.pf.input_desc=this.value">${A.esc(f.input_desc)}</textarea></div>
        <div class="field"><label class="label">输出格式</label>
          <textarea class="textarea" rows="3" oninput="V.pf.output_desc=this.value">${A.esc(f.output_desc)}</textarea></div>
      </div>
      <div class="field"><label class="label">提示</label>
        <textarea class="textarea" rows="2" oninput="V.pf.hint=this.value">${A.esc(f.hint)}</textarea></div>

      <div class="section-title" style="margin-top:20px">样例（展示给学生看）
        <button class="btn btn-sm" onclick="V.pfAddSample()">+ 添加样例</button></div>
      ${f.samples.map((s, i) => `<div style="display:grid;grid-template-columns:1fr 1fr 34px;gap:8px;margin-bottom:8px">
        <textarea class="textarea" rows="2" placeholder="样例输入 ${i + 1}"
          oninput="V.pf.samples[${i}].input=this.value">${A.esc(s.input)}</textarea>
        <textarea class="textarea" rows="2" placeholder="样例输出 ${i + 1}"
          oninput="V.pf.samples[${i}].output=this.value">${A.esc(s.output)}</textarea>
        <button class="btn btn-sm btn-ghost" style="height:34px;color:var(--red)" onclick="V.pfDelSample(${i})">✕</button>
      </div>`).join('')}

      <div class="section-title" style="margin-top:20px">${byBlank ? '填空答案' : '测试数据'}
        <div class="flex">
          <input type="file" id="pfArchive" accept=".zip,.rar" hidden onchange="V.pfLoadCases(this.files[0])">
          <button class="btn btn-sm" onclick="document.getElementById('pfArchive').click()">导入 ZIP/RAR</button>
          ${byBlank ? '' : '<button class="btn btn-sm" onclick="V.pfAddCase()">+ 添加测试点</button>'}
        </div></div>
      ${byBlank ? `<div class="hint">答案包使用 1.txt、2.txt 依次对应每一空，每行填一种答案。
        ${f.blank_keys.length ? '已加载 ' + f.blank_keys.length + ' 个空的答案。' : '请选择答案包。'}</div>` : `
      <div class="hint" style="margin-bottom:8px">测试包根目录放标程 main.py 和成对的 .in、.out 文件。标程全 AC 后才可保存测试点。
        ${f.reference_code ? '已载入标程。' : ''}</div>
      <div style="max-height:320px;overflow:auto;padding-right:4px">
      ${f.testcases.map((t, i) => `<div style="display:grid;grid-template-columns:34px 1fr 1fr 34px;gap:8px;margin-bottom:8px;align-items:start">
        <div class="mono small muted" style="padding-top:8px">#${i + 1}</div>
        <textarea class="textarea" rows="2" placeholder="输入数据"
          oninput="V.pfSetCase(${i},'input',this.value)">${A.esc(t.input)}</textarea>
        <textarea class="textarea" rows="2" placeholder="期望输出"
          oninput="V.pfSetCase(${i},'output',this.value)">${A.esc(t.output)}</textarea>
        <button class="btn btn-sm btn-ghost" style="height:34px;color:var(--red)" onclick="V.pfDelCase(${i})">✕</button>
      </div>`).join('')}
      </div>`}
      <section class="problem-points" id="pfPoints">${problemPointsHtml(f)}</section>`;
  };

  V.pfChangeTags = function (tag, index) {
    const tags = V.pf.tags;
    if (tag) {
      if (tags.length >= 8) {
        document.getElementById('problemTagAdd').value = '';
        return A.toast('每道题最多添加 8 个标签', 'err');
      }
      if (!tags.includes(tag)) tags.push(tag);
    } else if (Number.isInteger(index)) tags.splice(index, 1);
    document.getElementById('problemTagPicker').innerHTML = problemTagPicker(tags);
    document.getElementById('problemTagAdd').focus();
  };
  V.pfAddSample = function () { V.pf.samples.push({ input: '', output: '' }); V.refreshPf(); };
  V.pfDelSample = function (i) { V.pf.samples.splice(i, 1); if (!V.pf.samples.length) V.pf.samples.push({ input: '', output: '' }); V.refreshPf(); };
  V.pfInsertCodeRegion = function (kind) {
    const input = document.getElementById('pfCodeTemplate');
    const { value, selectionStart, selectionEnd } = input;
    if (kind === 'blank') {
      input.setRangeText('{{填空}}', selectionStart, selectionEnd, 'select');
    } else {
      const start = selectionStart > 0 ? value.lastIndexOf('\n', selectionStart - 1) + 1 : 0;
      const lastIndex = selectionEnd > selectionStart && value[selectionEnd - 1] === '\n'
        ? selectionEnd - 1 : selectionEnd;
      const newline = value.indexOf('\n', lastIndex);
      const end = newline < 0 ? value.length : newline;
      const line = value.slice(start, end);
      const indent = line.match(/^[ \t]*/)[0];
      const selected = selectionEnd > selectionStart && line.trim();
      const starter = selected ? line : indent + 'pass';
      const header = indent + '# >>> 自由编辑\n';
      const block = header + starter + '\n' + indent + '# <<< 自由编辑';
      if (selected || !line.trim()) {
        input.setRangeText(block, start, end, 'end');
      } else {
        input.setRangeText(block + '\n', start, start, 'end');
      }
      input.setSelectionRange(start + header.length, start + header.length + starter.length);
    }
    V.pf.code_template = input.value;
    input.focus();
  };

  V.pfAddCase = function () { V.pf.testcases.push({ input: '', output: '' }); V.refreshPf(); };
  V.pfDelCase = function (i) { V.pf.testcases.splice(i, 1); if (!V.pf.testcases.length) V.pf.testcases.push({ input: '', output: '' }); V.refreshPf(); };

  V.pfSetCase = function (i, field, value) {
    const test = V.pf.testcases[i];
    const wasEntered = caseEntered(test);
    test[field] = value;
    if (wasEntered !== caseEntered(test)) refreshProblemPoints();
  };

  function caseEntered(test) { return Boolean(test.id || test.imported || test.input || test.output); }

  function enteredCases(cases) {
    return cases.filter(caseEntered);
  }

  V.pfLoadCases = async function (file) {
    if (!file) return;
    const form = V.pf;
    document.getElementById('pfArchive').value = '';
    if (checkingProblemForms.has(form)) return A.toast('正在验题，请稍候');
    const button = document.getElementById('pfSaveBtn');
    const fd = new FormData();
    fd.append('file', file);
    fd.append('time_limit', form.time_limit);
    fd.append('memory_limit', form.memory_limit);
    checkingProblemForms.add(form);
    button.disabled = true;
    A.toast('正在检查数据包与标程…');
    try {
      const r = await A.api('POST', '/api/admin/problems/testcases/preview', fd);
      if (V.pf !== form || !document.getElementById('pfArchive')) return;
      if (r.score_mode === 'blanks') {
        form.templated = true;
        form.score_mode = 'blanks';
        form.blank_keys = r.blank_keys;
        if (form.blank_points.length > r.blank_keys.length) form.blank_points.length = r.blank_keys.length;
        V.refreshPf();
        return A.toast(`已载入 ${r.blank_keys.length} 个填空的答案`);
      }
      const cases = enteredCases(form.testcases);
      if (cases.length + r.testcases.length > 2000) return A.toast('每题最多 2000 个测试点', 'err');
      form.score_mode = 'tests';
      form.reference_code = r.reference_code;
      form.testcases = cases.concat(r.testcases.map((t) => ({ ...t, imported: true })));
      V.refreshPf();
      A.toast(`标程 AC，已追加 ${r.testcases.length} 个测试点，保存题目后生效`);
    } catch (e) { A.toast(e.message, 'err'); }
    finally { checkingProblemForms.delete(form); button.disabled = false; }
  };

  V.refreshPf = function () {
    const body = document.querySelector('.modal-body');
    if (!body) return;
    const scroll = body.scrollTop;
    const pointScroll = body.querySelector('#pfPointFields')?.scrollTop || 0;
    body.innerHTML = V.problemFormHtml();
    body.scrollTop = scroll;
    const pointFields = body.querySelector('#pfPointFields');
    if (pointFields) pointFields.scrollTop = pointScroll;
  };

  V.saveProblem = async function () {
    const f = V.pf;
    const route = A.route;
    if (checkingProblemForms.has(f)) return A.toast('正在验题，请稍候');
    f.title = (document.getElementById('fTitle') || {}).value || f.title;
    if (!f.title.trim()) return A.toast('请填写题目标题', 'err');
    if (f.templated && !f.code_template.trim()) return A.toast('请填写代码模板并标记可编辑区域', 'err');
    const cases = enteredCases(f.testcases).map(({ input, output }) => ({ input, output }));
    const scoreMode = f.templated ? f.score_mode : 'tests';
    if (scoreMode === 'tests' && !cases.length) return A.toast('至少需要一个测试点', 'err');
    if (scoreMode === 'tests' && !f.id && !f.reference_code) return A.toast('请导入含标程 main.py 的测试数据包', 'err');
    if (scoreMode === 'blanks' && !f.blank_keys.length) return A.toast('请导入填空答案包', 'err');
    const entries = problemPointEntries(f);
    const invalid = entries.find(({ value }) => !validProblemPoints(value));
    if (invalid) {
      document.getElementById('pfPoint' + invalid.index).focus();
      return A.toast('分值必须是非负整数', 'err');
    }
    const casePoints = entries.some(({ custom }) => custom) ? entries.map(({ value }) => BigInt(value).toString()) : [];
    const { templated, blank_points, ...problem } = f;
    const payload = { ...problem, code_template: templated ? f.code_template : '', score_mode: scoreMode,
      testcases: cases, case_points: casePoints };
    const button = document.getElementById('pfSaveBtn');
    checkingProblemForms.add(f);
    button.disabled = true;
    button.textContent = '检查并保存…';
    try {
      if (f.id) await A.put('/api/admin/problems/' + f.id, payload);
      else await A.post('/api/admin/problems', payload);
      if (button.isConnected) A.closeModal();
      A.toast('题目已保存');
      await A.refreshMeta();
      if (A.route === route) await A.rerender();
    } catch (e) { A.toast(e.message, 'err'); }
    finally {
      checkingProblemForms.delete(f);
      button.disabled = false;
      button.textContent = '保存题目';
    }
  };

  // ---------- 用户管理
  V._usel = new Set();
  V._ukw = '';
  V._uclass = '';

  function chooseUserAction(user, trigger) {
    const { id, role, status, uid, real_name: realName, display_name: displayName } = user;
    const name = realName || displayName;
    const actions = [];
    if (role === 'user') actions.push({ label: '调积分', run: () => V.adAdjust(id, name) });
    actions.push({ label: '重置密码', run: () => V.adResetPw(id) });
    if (role === 'user' && !uid) actions.push({ label: '补录 UID', run: () => V.adSetUid(id, !realName) });
    if (role === 'user') {
      actions.push({ label: '设为管理员', run: () => V.adUserAct(id, 'set_role', 'admin') });
    } else if (id !== A.user.id) {
      actions.push({ label: '降为学生', run: () => V.adUserAct(id, 'set_role', 'user') });
    }
    if (status === 'banned') {
      actions.push({ label: '解封', run: () => V.adUserAct(id, 'unban') });
    } else if (role === 'user') {
      actions.push({ label: '封禁', danger: true, run: () => V.adUserAct(id, 'ban') });
    }

    const modal = A.modal({
      title: `操作 · ${name}`,
      size: 'sm',
      body: `<p class="small muted">${uid ? 'UID' : '登录标识'} ${A.esc(user.username)}</p>
        <div class="user-actions">${actions.map(({ label, danger }) => `
          <button type="button" class="btn${danger ? ' btn-danger' : ''}">${label}</button>`).join('')}</div>`,
      footer: null,
    });
    const heading = modal.querySelector('.modal-head h3');
    heading.id = 'userActionTitle';
    modal.setAttribute('role', 'dialog');
    modal.setAttribute('aria-modal', 'true');
    modal.setAttribute('aria-labelledby', heading.id);
    const close = modal.querySelector('.modal-head button');
    const options = modal.querySelectorAll('.user-actions button');
    const last = options[options.length - 1];
    const closeChooser = () => {
      A.closeModal();
      trigger.focus({ preventScroll: true });
    };
    close.onclick = closeChooser;
    modal.parentElement.addEventListener('click', (e) => {
      if (e.target === e.currentTarget) trigger.focus({ preventScroll: true });
    });
    modal.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') {
        e.preventDefault();
        closeChooser();
      } else if (e.key === 'Tab' && e.shiftKey && document.activeElement === close) {
        e.preventDefault();
        last.focus();
      } else if (e.key === 'Tab' && !e.shiftKey && document.activeElement === last) {
        e.preventDefault();
        close.focus();
      }
    });
    options.forEach((button, i) => button.addEventListener('click', () => {
      closeChooser();
      actions[i].run();
    }));
    options[0].focus();
  }

  V.adUsers = async function () {
    const kw = V._ukw || '';
    const cid = V._uclass || '';
    const qs = new URLSearchParams();
    if (kw) qs.set('keyword', kw);
    if (cid) qs.set('class_id', cid);
    const [list, classes] = await Promise.all([
      A.get('/api/admin/users' + (qs.toString() ? '?' + qs.toString() : '')),
      A.get('/api/classes'),
    ]);
    const selectedClass = classes.find((c) => String(c.id) === String(cid));
    const box = document.getElementById('adBody');
    const pending = list.filter((u) => u.status === 'pending');
    // 筛选后自动清掉不可见的选择，避免误操作
    const visible = new Set(list.map((u) => u.id));
    [...V._usel].forEach((id) => { if (!visible.has(id)) V._usel.delete(id); });
    const nSel = V._usel.size;

    box.innerHTML = `
      ${pending.length ? `<div class="card" style="margin-bottom:16px;border-color:var(--amber-line)">
        <div class="card-head"><h3>待审核注册申请（${pending.length}）</h3></div>
        <div class="table-wrap"><table class="tbl">
          <thead><tr><th>登录标识</th><th>姓名 / 昵称</th><th>邮箱</th><th>申请时间</th><th class="num"></th></tr></thead>
          <tbody>${pending.map((u) => `<tr>
            <td class="mono">${A.esc(u.username)}</td><td>${A.esc(u.real_name || u.display_name)}</td>
            <td class="small muted">${A.esc(u.email || '—')}</td>
            <td class="small muted">${A.fmtDate(u.created_at)}</td>
            <td class="num">
              <button class="btn btn-sm btn-primary" onclick="V.adUserAct(${u.id},'approve')">通过</button>
              <button class="btn btn-sm btn-ghost" style="color:var(--red)" onclick="V.adUserAct(${u.id},'reject')">拒绝</button>
            </td></tr>`).join('')}</tbody></table></div></div>` : ''}

      <div class="card">
        <div class="card-head user-list-head"><h3>全部用户（${list.length}）</h3>
          <div class="filter-bar">
            <div class="user-list-filters">
              <select class="select filter-select" aria-label="班级筛选"
                title="${A.esc(selectedClass?.name || '全部班级')}" onchange="V.adClassFilter(this.value)">
                <option value="">全部班级</option>
                ${classes.map((c) => `<option value="${c.id}" ${String(c.id) === String(cid) ? 'selected' : ''}>${A.esc(c.name)}（${c.member_count}）</option>`).join('')}
              </select>
              <input class="input filter-search" id="uSearch" placeholder="搜索姓名 / 昵称 / UID"
                aria-label="搜索用户" value="${A.esc(kw)}"
                onkeydown="if(event.key==='Enter')V.adSearchUser(this.value)">
            </div>
            <div class="user-list-controls">
              <a class="btn btn-sm" href="/api/admin/export/grades?scope=overall">导出总成绩</a>
              <button class="btn btn-sm" onclick="V.importUsers()">批量导入学生</button>
            </div>
          </div></div>

        <div class="bulkbar" id="bulkBar" style="display:${nSel ? 'flex' : 'none'}">
          <span>已选 <b id="bulkCount">${nSel}</b> 个账号</span>
          <div class="right flex" style="gap:6px">
            <button class="btn btn-sm" onclick="V.bulkUsers('reset_password')">批量重置密码</button>
            <button class="btn btn-sm" onclick="V.bulkUsers('approve')">批量通过</button>
            <button class="btn btn-sm" onclick="V.bulkUsers('ban')">批量封禁</button>
            <button class="btn btn-sm btn-danger" onclick="V.bulkUsers('delete')">批量删除</button>
            <button class="btn btn-sm btn-ghost" onclick="V.uselClear()">取消选择</button>
          </div>
        </div>

        <div class="table-wrap"><table class="tbl">
          <thead><tr>
            <th style="width:38px" class="center"><input type="checkbox" id="uselAll"
              ${nSel && nSel === list.filter((u) => u.role !== 'admin').length ? 'checked' : ''}
              onchange="V.uselAll(this.checked)"></th>
            <th>用户</th><th style="width:110px">角色</th><th style="width:100px">状态</th>
            <th style="width:150px">班级</th>
            <th class="num" style="width:70px">通过</th><th class="num" style="width:70px">积分</th>
            <th style="width:140px">注册时间</th><th style="width:84px" class="num">操作</th></tr></thead>
          <tbody>${list.map((u) => `<tr>
            <td class="center"><input type="checkbox" class="usel" data-id="${u.id}"
              ${V._usel.has(u.id) ? 'checked' : ''} ${u.role === 'admin' ? 'disabled title="管理员账号不参与批量操作"' : ''}
              onchange="V.uselOne(${u.id}, this.checked)"></td>
            <td><div class="flex">
              <div><div class="cell-title">${A.esc(u.real_name || u.display_name)}</div>
              <div class="cell-sub">${u.uid ? 'UID' : '登录标识'} ${A.esc(u.username)}</div></div></div></td>
            <td>${u.role === 'admin' ? '<span class="badge primary">管理员</span>' : '<span class="badge">学生</span>'}</td>
            <td>${{ active: '<span class="badge ok">正常</span>', pending: '<span class="badge warn">待审核</span>',
              banned: '<span class="badge err">已封禁</span>' }[u.status] || u.status}</td>
            <td>${(u.classes && u.classes.length)
              ? u.classes.map((n) => `<span class="tag">${A.esc(n)}</span>`).join('')
              : '<span class="muted small">—</span>'}</td>
            <td class="num small">${u.solved}</td>
            <td class="num">${u.role === 'admin' ? '—' : `<b style="color:var(--amber)">${u.points}</b>`}</td>
            <td class="small muted">${A.fmtDate(u.created_at)}</td>
            <td class="num">
              <button type="button" class="btn btn-sm" data-user-actions="${u.id}"
                aria-haspopup="dialog" aria-label="账号操作 ${A.esc(u.real_name || u.display_name)}">操作</button>
            </td></tr>`).join('')}</tbody></table></div>
      </div>`;
    box.querySelectorAll('[data-user-actions]').forEach((button, index) => {
      button.addEventListener('click', () => chooseUserAction(list[index], button));
    });
  };

  V.adSearchUser = function (kw) {
    V._ukw = kw.trim();
    V.adUsers();
  };

  V.adClassFilter = function (cid) {
    V._uclass = cid || '';
    V.adUsers();
  };

  V.uselOne = function (id, on) {
    if (on) V._usel.add(id); else V._usel.delete(id);
    V.uselSync();
  };

  V.uselAll = function (on) {
    document.querySelectorAll('input.usel:not(:disabled)').forEach((el) => {
      el.checked = on;
      const id = +el.dataset.id;
      if (on) V._usel.add(id); else V._usel.delete(id);
    });
    V.uselSync();
  };

  V.uselClear = function () {
    V._usel.clear();
    document.querySelectorAll('input.usel').forEach((el) => { el.checked = false; });
    V.uselSync();
  };

  V.uselSync = function () {
    const bar = document.getElementById('bulkBar');
    const cnt = document.getElementById('bulkCount');
    if (cnt) cnt.textContent = V._usel.size;
    if (bar) bar.style.display = V._usel.size ? 'flex' : 'none';
  };

  V.bulkUsers = async function (action) {
    const ids = [...V._usel];
    if (!ids.length) return A.toast('请先勾选要操作的用户', 'err');
    const labels = { reset_password: '批量重置密码', approve: '批量通过审核', ban: '批量封禁', delete: '批量删除' };
    let password = '';
    if (action === 'reset_password') {
      password = await A.prompt({
        title: '批量重置密码', label: `将选中的 ${ids.length} 个账号密码重置为`,
        value: '123456', hint: '管理员账号会自动跳过；重置后这些用户的登录状态会失效',
      });
      if (!password) return;
      if (password.length < 6) return A.toast('密码至少 6 位', 'err');
    }
    const extra = action === 'delete'
      ? '<br><span class="small" style="color:var(--red)">会同时删除这些学生的提交记录、积分流水、兑换记录和讨论帖，操作不可恢复。</span>'
      : '<br><span class="small muted">管理员账号与当前登录账号会自动跳过。</span>';
    const ok = await A.confirm(
      `确定对选中的 <b>${ids.length}</b> 个账号执行「${labels[action]}」吗？${extra}`,
      { danger: action === 'delete', okText: '确定执行' });
    if (!ok) return;
    try {
      const r = await A.post('/api/admin/users/bulk', { action, ids, password });
      A.toast(r.message || '操作完成');
      V._usel.clear();
      V.adUsers();
    } catch (e) { A.toast(e.message, 'err'); }
  };

  V.adUserAct = async function (id, action, role) {
    const labels = { approve: '通过该注册申请', reject: '拒绝并删除该用户', ban: '封禁该用户', unban: '解除封禁' };
    if (labels[action] && !(await A.confirm(`确定要${labels[action]}吗？`, { danger: action === 'reject' || action === 'ban' }))) return;
    try {
      await A.post(`/api/admin/users/${id}`, { action, role });
      A.toast('操作成功'); V.adUsers();
    } catch (e) { A.toast(e.message, 'err'); }
  };

  V.adAdjust = async function (id, name) {
    const v = await A.prompt({ title: '调整积分 · ' + name, label: '变动值（正数增加，负数扣减）', placeholder: '例如 20 或 -10', value: '10' });
    if (v === null || v === '') return;
    const n = parseInt(v, 10);
    if (isNaN(n)) return A.toast('请输入整数', 'err');
    try {
      await A.post(`/api/admin/users/${id}`, { action: 'adjust_points', delta: n, reason: '管理员调整' });
      A.toast('积分已更新'); V.adUsers();
    } catch (e) { A.toast(e.message, 'err'); }
  };

  V.adSetUid = function (id, missingName) {
    const modal = A.modal({
      title: '补录学生 UID',
      size: 'sm',
      body: `<form id="setUidForm">
        <div class="field"><label class="label" for="newStudentUid">UID</label>
          <input class="input" id="newStudentUid" name="uid" maxlength="64" placeholder="例如 070305" required>
          <div class="hint">保存后学生使用此 UID 和原密码登录。</div></div>
        ${missingName ? `<div class="field"><label class="label" for="newStudentName">真实姓名</label>
          <input class="input" id="newStudentName" name="real_name" maxlength="20" placeholder="填写姓名用于班级名单核对" required></div>` : ''}
      </form>`,
      footer: `<button class="btn" onclick="App.closeModal()">取消</button>
        <button class="btn btn-primary" type="submit" form="setUidForm">保存 UID</button>`,
    });
    const form = modal.querySelector('#setUidForm');
    const save = modal.querySelector('[type="submit"]');
    form.addEventListener('submit', async (event) => {
      event.preventDefault();
      if (save.disabled) return;
      save.disabled = true;
      try {
        await A.post(`/api/admin/users/${id}`, {
          action: 'set_uid', uid: form.elements.uid.value.trim(), real_name: form.elements.real_name?.value.trim() || '',
        });
        if (modal.isConnected) A.closeModal();
        A.toast('UID 已保存');
        if (V.adminTab === 'users') V.adUsers();
      } catch (e) { A.toast(e.message, 'err'); }
      finally { save.disabled = false; }
    });
    form.elements.uid.focus();
  };

  V.adResetPw = async function (id) {
    const pw = await A.prompt({ title: '重置密码', label: '新密码', value: '123456', hint: '请把新密码告知该用户' });
    if (!pw) return;
    try {
      const r = await A.post(`/api/admin/users/${id}`, { action: 'reset_password', password: pw });
      A.toast(r.message);
    } catch (e) { A.toast(e.message, 'err'); }
  };

  // ---------- 班级分组
  V.adClasses = async function () {
    const list = await A.get('/api/classes');
    const box = document.getElementById('adBody');
    box.innerHTML = `
      <div class="flex" style="margin-bottom:14px;flex-wrap:wrap;gap:8px">
        <span class="small muted">共 ${list.length} 个班级 · 作业可以按班级下发，只有本班学生能看到</span>
        <button class="btn btn-sm right" onclick="V.importUsers(true)">导入班级</button>
        <button class="btn btn-primary btn-sm" onclick="V.classForm()">+ 新建班级</button>
      </div>
      ${list.length ? `<div class="grid grid-3">${list.map((c) => `
        <div class="card">
          <div class="card-body" style="padding:16px">
            <div class="flex">

              <div style="flex:1;min-width:0">
                <div class="cell-title" style="font-size:14px">${A.esc(c.name)}</div>
                <div class="cell-sub">${c.member_count} 名学生</div>
              </div>
            </div>
            <div class="small muted" style="margin:10px 0 12px;min-height:19px">${A.esc(c.description || '暂无说明')}</div>
            <div class="flex" style="gap:6px">
              <button class="btn btn-sm btn-primary" onclick="V.classMembers(${c.id})">成员管理</button>
              <button class="btn btn-sm btn-ghost" onclick="V.classForm(${c.id})">重命名</button>
              <button class="btn btn-sm btn-ghost right" style="color:var(--red)" onclick="V.delClass(${c.id})">删除</button>
            </div>
          </div>
        </div>`).join('')}</div>`
        : `<div class="card"><div class="card-body">${emptyBox('还没有班级', '建一个班级，把学生加进去，就能按班布置作业了', '🏫')}</div></div>`}`;
  };

  V.classForm = async function (id) {
    let c = { name: '', description: '' };
    if (id) {
      const list = await A.get('/api/classes');
      c = list.find((x) => x.id === id) || c;
    }
    A.modal({
      title: id ? '编辑班级' : '新建班级',
      size: 'sm',
      body: `
        <div class="field"><label class="label">班级名称 <span class="req">*</span></label>
          <input class="input" id="clsName" value="${A.esc(c.name)}" placeholder="例如：高一(1)班"></div>
        <div class="field"><label class="label">说明</label>
          <input class="input" id="clsDesc" value="${A.esc(c.description || '')}" placeholder="选填"></div>`,
      footer: `<button class="btn" onclick="App.closeModal()">取消</button>
        <button class="btn btn-primary" onclick="V.saveClass(${id || 0})">保存</button>`,
    });
    const el = document.getElementById('clsName');
    if (el) el.focus();
  };

  V.saveClass = async function (id) {
    const name = (document.getElementById('clsName').value || '').trim();
    const description = (document.getElementById('clsDesc').value || '').trim();
    if (!name) return A.toast('请填写班级名称', 'err');
    try {
      if (id) await A.put('/api/admin/classes/' + id, { name, description });
      else await A.post('/api/admin/classes', { name, description });
      A.closeModal(); A.toast('已保存'); V.adClasses();
    } catch (e) { A.toast(e.message, 'err'); }
  };

  V.delClass = async function (id) {
    if (!(await A.confirm('删除班级不会删除学生账号，但作业里的「下发班级」会一并移除。确定吗？',
      { danger: true, okText: '删除' }))) return;
    try {
      await A.del('/api/admin/classes/' + id);
      A.toast('已删除'); V.adClasses();
    } catch (e) { A.toast(e.message, 'err'); }
  };

  V.classMembers = async function (id) {
    const [c, all] = await Promise.all([A.get('/api/admin/classes/' + id), A.get('/api/admin/users')]);
    const students = all.filter((u) => u.role !== 'admin' && u.status !== 'banned');
    const sel = new Set((c.members || []).map((m) => m.id));
    V._cm = { id, sel, students };
    A.modal({
      title: '成员管理 · ' + c.name,
      size: 'lg',
      body: `
        <div class="flex" style="margin-bottom:12px;flex-wrap:wrap">
          <div class="search-box" style="flex:1;max-width:280px">${A.icon('search', 15)}
            <input class="input" id="cmSearch" placeholder="搜索姓名 / UID" oninput="V.cmFilter(this.value)"></div>
          <span class="small muted right">已选 <b id="cmCount">${sel.size}</b> / ${students.length} 人</span>
        </div>
        <div class="cm-list" id="cmList">
          ${students.map((u) => `
            <label class="check cm-row" data-kw="${A.esc([u.username, u.display_name, u.real_name, u.uid].join(' ').toLowerCase())}">
              <input type="checkbox" data-id="${u.id}" ${sel.has(u.id) ? 'checked' : ''} onchange="V.cmToggle(${u.id}, this.checked)">

              <span style="flex:1;min-width:0">
                <span class="cell-title">${A.esc(u.real_name || u.display_name)}</span>
                <span class="cell-sub">${u.uid ? 'UID' : '登录标识'} ${A.esc(u.username)}</span>
              </span>
              ${u.classes && u.classes.length ? `<span class="tag">${A.esc(u.classes[0])}</span>` : ''}
            </label>`).join('') || '<div class="muted small" style="padding:16px">还没有学生账号</div>'}
        </div>`,
      footer: `<button class="btn" onclick="App.closeModal()">取消</button>
        <button class="btn" onclick="V.cmAll(true)">全选</button>
        <button class="btn" onclick="V.cmAll(false)">清空</button>
        <button class="btn btn-primary" onclick="V.cmSave()">保存成员</button>`,
    });
  };

  V.cmToggle = function (uid, on) {
    if (on) V._cm.sel.add(uid); else V._cm.sel.delete(uid);
    const el = document.getElementById('cmCount');
    if (el) el.textContent = V._cm.sel.size;
  };

  V.cmAll = function (on) {
    document.querySelectorAll('#cmList input[type=checkbox]').forEach((el) => {
      const row = el.closest('.cm-row');
      if (!row || row.style.display === 'none') return;
      el.checked = on;
      const uid = +el.dataset.id;
      if (on) V._cm.sel.add(uid); else V._cm.sel.delete(uid);
    });
    const cnt = document.getElementById('cmCount');
    if (cnt) cnt.textContent = V._cm.sel.size;
  };

  V.cmFilter = function (kw) {
    const k = (kw || '').trim().toLowerCase();
    document.querySelectorAll('#cmList .cm-row').forEach((row) => {
      row.style.display = !k || (row.dataset.kw || '').includes(k) ? '' : 'none';
    });
  };

  V.cmSave = async function () {
    try {
      const r = await A.post(`/api/admin/classes/${V._cm.id}/members`,
        { mode: 'set', user_ids: [...V._cm.sel] });
      A.closeModal(); A.toast('已保存，共 ' + r.count + ' 名学生');
      V.adClasses();
    } catch (e) { A.toast(e.message, 'err'); }
  };

  // ---------- 代码查重
  function plagiarismThresholdOptions(defaultThreshold, selected = defaultThreshold) {
    const values = [0.7, 0.8, 0.9, 0.95, defaultThreshold];
    if (selected >= 0.5 && selected <= 0.99) values.push(selected);
    return [...new Set(values)].sort((a, b) => a - b)
      .map((value) => `<option value="${value}" ${value === selected ? 'selected' : ''}>≥ ${Math.round(value * 100)}%</option>`).join('');
  }

  V.adPlagiarism = async function () {
    const box = document.getElementById('adBody');
    const d = await A.get('/api/admin/plagiarism');
    if (!box?.isConnected || A.route !== '/admin' || V.adminTab !== 'plagiarism') return;
    const thDef = Number(Math.min(0.99, Math.max(0.5, Number(d.threshold) || 0.8)).toFixed(2));
    const requestedThreshold = Number(A.query.threshold);
    const scanThreshold = A.query.problem_id && requestedThreshold >= 0.5 && requestedThreshold <= 0.99
      ? requestedThreshold : thDef;
    box.innerHTML = `
      <div class="card" style="margin-bottom:16px">
        <div class="card-body" style="padding:16px 18px">
          <div class="filter-bar">
            <div class="field" style="margin:0;min-width:0;flex:1 1 240px">
              <label class="label" for="plagProblem">选择题目</label>
              <select class="select" id="plagProblem">
                ${d.problems.map((p) => `<option value="${p.id}">P${p.id} ${A.esc(p.title)}（${p.users} 人 / ${p.subs} 次提交）</option>`).join('')}
              </select>
            </div>
            <div class="field" style="margin:0;width:170px;max-width:100%">
              <label class="label" for="plagTh">相似度阈值</label>
              <select class="select" id="plagTh">
                ${plagiarismThresholdOptions(thDef, scanThreshold)}
              </select>
            </div>
            <button class="btn btn-primary" style="align-self:flex-end" onclick="V.plagScan()">开始查重</button>
          </div>
          <p class="hint" style="margin-top:10px">对每道题取每位学生「最好的一次提交」两两比对；已做过变量改名、常量替换、注释删除的归一化。</p>
          <div class="divider"></div>
          <form class="filter-bar" onsubmit="event.preventDefault(); V.savePlagiarismThreshold(this)">
            <div class="field" style="margin:0;width:170px;max-width:100%">
              <label class="label" for="plagDefaultThreshold">默认查重阈值</label>
              <input class="input" type="number" id="plagDefaultThreshold" min="0.5" max="0.99" step="0.01" required value="${thDef.toFixed(2)}">
            </div>
            <button type="submit" class="btn" style="align-self:flex-end">保存默认阈值</button>
          </form>
        </div>
      </div>
      <div id="plagResult">${d.problems.length
        ? `<div class="card"><div class="card-body">${emptyBox('选好题目后点「开始查重」', '至少需要 2 名学生在同一道题上有提交记录', '🔍')}</div></div>`
        : `<div class="card"><div class="card-body">${emptyBox('还没有可查重的题目', '同一道题至少要有 2 名学生提交过', '📭')}</div></div>`}</div>`;
    if (A.query.problem_id) {
      const sel = document.getElementById('plagProblem');
      if (sel) sel.value = String(A.query.problem_id);
      V.plagScan();
    }
  };

  V.savePlagiarismThreshold = async function (form) {
    const input = form.querySelector('input');
    const button = form.querySelector('button');
    if (!input.reportValidity() || button.disabled) return;
    button.disabled = true;
    const value = input.valueAsNumber;
    try {
      await A.put('/api/admin/settings', { plagiarism_threshold: value });
      if (form.isConnected) document.getElementById('plagTh').innerHTML = plagiarismThresholdOptions(value);
      A.toast('默认查重阈值已保存');
    } catch (e) { A.toast(e.message, 'err'); }
    finally { button.disabled = false; }
  };

  V.plagScan = async function () {
    const sel = document.getElementById('plagProblem');
    const th = document.getElementById('plagTh');
    const box = document.getElementById('plagResult');
    if (!sel || !box) return;
    box.innerHTML = '<div style="padding:36px;text-align:center;color:var(--muted)">正在比对代码，请稍候…</div>';
    let d;
    try {
      d = await A.get(`/api/admin/plagiarism?problem_id=${sel.value}&threshold=${th.value}`);
    } catch (e) {
      box.innerHTML = `<div class="card"><div class="card-body">${emptyBox('查重失败', e.message, '😵')}</div></div>`;
      return;
    }
    const pairs = d.pairs || [];
    const students = d.students || [];
    box.innerHTML = `
      <div class="grid grid-3" style="margin-bottom:16px">
        <div class="stat"><div class="ico">👥</div><div><b>${d.scanned}</b><span>参与比对的学生${d.truncated ? '（仅取前 60 人）' : ''}</span></div></div>
        <div class="stat"><div class="ico">⚠️</div><div><b>${pairs.length}</b><span>相似度 ≥ ${Math.round(d.threshold * 100)}% 的组合</span></div></div>
        <div class="stat"><div class="ico">🎯</div><div><b>${students.length}</b><span>涉及学生</span></div></div>
      </div>

      ${students.length ? `<div class="card" style="margin-bottom:16px">
        <div class="card-head"><h3>需要重点关注的同学</h3><div class="right small muted">按最高相似度排序</div></div>
        <div class="card-body" style="padding:10px 16px">
          ${students.slice(0, 12).map((s) => `<div class="flex" style="padding:7px 0;border-bottom:1px dashed #f1f3f8">

            <b class="small">${A.esc(s.user.display_name)}</b>
            <span class="small muted">@${A.esc(s.user.username)}</span>
            <span class="right small muted">与 ${A.esc(s.partner)} 最高 <b style="color:${s.max_similarity >= 0.95 ? '#dc2626' : '#b45309'}">${Math.round(s.max_similarity * 100)}%</b></span>
          </div>`).join('')}
        </div></div>` : ''}

      ${pairs.length ? `<div class="card">
        <div class="card-head"><h3>相似代码对</h3><div class="right small muted">${pairs.length} 组</div></div>
        <div class="table-wrap"><table class="tbl">
          <thead><tr><th style="width:120px">相似度</th><th>学生 A</th><th>学生 B</th>
            <th class="num" style="width:80px">代码行数</th><th class="num" style="width:90px">状态</th>
            <th style="width:110px"></th></tr></thead>
          <tbody>${pairs.map((p) => `<tr>
            <td>
              <div class="flex" style="gap:7px"><b style="color:${p.similarity >= 0.95 ? '#dc2626' : '#b45309'}">${Math.round(p.similarity * 100)}%</b>
              ${p.identical ? '<span class="badge err">完全一致</span>' : ''}</div>
              <div class="progress" style="margin-top:4px;height:4px"><i style="width:${Math.round(p.similarity * 100)}%;background:${p.similarity >= 0.95 ? '#dc2626' : '#f59e0b'}"></i></div>
            </td>
            <td><div class="cell-title">${A.esc(p.a.display_name)}</div><div class="cell-sub">@${A.esc(p.a.username)} · #${p.a.submission_id}</div></td>
            <td><div class="cell-title">${A.esc(p.b.display_name)}</div><div class="cell-sub">@${A.esc(p.b.username)} · #${p.b.submission_id}</div></td>
            <td class="num small muted">${p.a.code_lines} / ${p.b.code_lines}</td>
            <td class="num">${A.statusBadge(p.a.status)}</td>
            <td class="num"><button class="btn btn-sm" onclick="V.plagCompare(${p.a.submission_id},${p.b.submission_id},${p.similarity})">对比代码</button></td>
          </tr>`).join('')}</tbody></table></div>
      </div>` : `<div class="card"><div class="card-body">${emptyBox('没有发现相似度超过阈值的代码', '可以调低阈值再试，或换一道题', '✅')}</div></div>`}
      <p class="hint" style="margin-top:12px">${A.esc(d.note || '')}</p>`;
  };

  V.plagCompare = async function (aid, bid, sim) {
    let a, b;
    try {
      [a, b] = await Promise.all([A.get('/api/submissions/' + aid), A.get('/api/submissions/' + bid)]);
    } catch (e) { return A.toast(e.message, 'err'); }
    A.modal({
      title: `代码对比 · 相似度 ${Math.round(sim * 100)}%`,
      size: 'lg',
      body: `
        <div class="code-compare">
          <div>
            <div class="flex small" style="margin-bottom:6px">
              <b>${A.esc(a.user.display_name)}</b><span class="muted">@${A.esc(a.user.username)}</span>
              <a class="right small" href="#/submission/${a.id}" onclick="App.closeModal()">#${a.id} →</a>
            </div>
            <pre class="code" style="max-height:56vh">${A.esc(a.code || '（代码不可见）')}</pre>
          </div>
          <div>
            <div class="flex small" style="margin-bottom:6px">
              <b>${A.esc(b.user.display_name)}</b><span class="muted">@${A.esc(b.user.username)}</span>
              <a class="right small" href="#/submission/${b.id}" onclick="App.closeModal()">#${b.id} →</a>
            </div>
            <pre class="code" style="max-height:56vh">${A.esc(b.code || '（代码不可见）')}</pre>
          </div>
        </div>
        <p class="hint" style="margin-top:10px">提示：先把变量名、注释、空行去掉再比对；判定抄袭前请结合题目难度与代码长度人工确认。</p>`,
      footer: `<button class="btn" onclick="App.closeModal()">关闭</button>`,
    });
  };

  // ---------- 题目导入
  const PROBLEM_IMPORT_KINDS = {
    standard: {
      title: '普通编程题', detail: '提交完整程序', template: 'template.md',
      markupHelp: '用 Markdown 填写题目描述、输入输出格式和样例。',
      dataLabel: '测试数据包', dataHelp: '根目录放标程 main.py 和成对的 .in、.out 文件。标程须全 AC。',
    },
    fill_tests: {
      title: '代码填空 · 测试点计分', detail: '运行补全后的代码', template: 'template-fill-tests.md',
      markupHelp: '在「代码模板」章节用 {{填空}} 标记表达式，或用成对的自由编辑标记指定代码区。',
      sample: 'sample-fill.zip', dataLabel: '测试数据包', dataHelp: '根目录放完整标程 main.py 和成对的 .in、.out 文件。标程须全 AC。',
    },
    fill_blanks: {
      title: '代码填空 · 按空计分', detail: '逐空匹配标准答案', template: 'template-fill-blanks.md',
      markupHelp: '在「代码模板」章节用 {{填空}} 标记表达式，并按出现顺序准备答案。',
      sample: 'sample-fill-blanks.zip', dataLabel: '填空答案包', dataHelp: '从 1.txt 开始按空编号，每行填写一种可接受的答案。',
    },
  };
  const PROBLEM_IMPORT_URL = '/api/admin/problems/';
  let problemImportPending = false;

  V.importProblems = function () {
    if (problemImportPending) return A.toast('题目正在导入，请稍候');
    const modal = A.modal({
      title: '导入题目',
      size: 'lg',
      body: `<form class="problem-import" id="problemImportForm">
        <fieldset id="pimpFields" class="pimp-fields">
          <fieldset class="pimp-group">
            <legend class="label">导入方式</legend>
            <div class="pimp-options">
              <label class="pimp-choice"><input type="radio" name="import_mode" value="single" checked>
                <span><b>单题导入</b><small>一份 Markdown 或一个单题整包</small></span></label>
              <label class="pimp-choice"><input type="radio" name="import_mode" value="batch">
                <span><b>批量导入</b><small>一个 ZIP 或 RAR，可混合题型</small></span></label>
            </div>
          </fieldset>

          <div id="pimpSingle">
            <fieldset class="pimp-group">
              <legend class="label">题目类型</legend>
              <div class="pimp-options pimp-kinds">
                ${Object.entries(PROBLEM_IMPORT_KINDS).map(([key, kind]) => `<label class="pimp-choice">
                  <input type="radio" name="problem_kind" value="${key}" ${key === 'standard' ? 'checked' : ''}>
                  <span><b>${kind.title}</b><small>${kind.detail}</small></span></label>`).join('')}
              </div>
            </fieldset>
            <div class="pimp-guide">
              <p id="pimpKindHelp"></p>
              <div class="pimp-links">
                <a id="pimpTemplate" href="${PROBLEM_IMPORT_URL}template.md" download>下载 Markdown 模板</a>
                <a id="pimpSample" download hidden>下载样板 ZIP（单题整包）</a>
              </div>
            </div>
            <fieldset class="pimp-group">
              <legend class="label">上传方式</legend>
              <div class="pimp-radio-row">
                <label class="check"><input type="radio" name="single_format" value="markdown" checked> 分开上传</label>
                <label class="check"><input type="radio" name="single_format" value="archive"> 单题整包</label>
              </div>
            </fieldset>
            <div id="pimpSeparate" class="pimp-files">
              <div class="field">
                <label class="label" for="pimpMarkdown">题面 Markdown <span class="req">*</span></label>
                <input class="input" type="file" id="pimpMarkdown" accept=".md" aria-describedby="pimpMarkdownHelp">
                <div class="hint" id="pimpMarkdownHelp">.md，UTF-8，文件名即题目标题。最大 1 MB。</div>
              </div>
              <div class="field">
                <label class="label" id="pimpDataLabel" for="pimpData"></label>
                <input class="input" type="file" id="pimpData" accept=".zip,.rar" aria-describedby="pimpDataHelp">
                <div class="hint" id="pimpDataHelp"></div>
              </div>
            </div>
            <div id="pimpPacked" hidden>
              <div class="field">
                <label class="label" for="pimpSinglePack">单题 ZIP / RAR <span class="req">*</span></label>
                <input class="input" type="file" id="pimpSinglePack" accept=".zip,.rar" aria-describedby="pimpSinglePackHelp">
                <div class="hint" id="pimpSinglePackHelp"></div>
              </div>
            </div>
          </div>

          <div id="pimpBatch" hidden>
            <div class="pimp-guide">
              <p>每道题使用一份 Markdown 题面，文件名主体为题目标题。配套数据包与题面放在同一目录，使用相同的文件名主体。</p>
              <dl class="pimp-batch-types">
                <div><dt>普通编程题</dt><dd>数据包根目录放 <code>main.py</code> 和成对的 <code>.in</code>、<code>.out</code>。</dd></div>
                <div><dt>代码填空 · 测试点计分</dt><dd>题面包含「代码模板」，数据包也须提供通过测试的 <code>main.py</code>。</dd></div>
                <div><dt>代码填空 · 按空计分</dt><dd>题面包含「代码模板」，答案包内放 <code>1.txt</code>、<code>2.txt</code> 等。</dd></div>
              </dl>
              <details class="pimp-example">
                <summary>查看题目包目录示例</summary>
                <pre class="code">weekly-set.zip
├─ sum.md
├─ sum.zip          内含 main.py、1.in、1.out
├─ count-evens.md
├─ count-evens.zip    内含 main.py、1.in、1.out
├─ split-digits.md
└─ split-digits.zip        内含 1.txt、2.txt</pre>
              </details>
              <div class="pimp-links">
                <a href="${PROBLEM_IMPORT_URL}template.md" download>普通题 Markdown 模板</a>
                <a href="${PROBLEM_IMPORT_URL}sample-fill.zip" download>测试点计分样板 ZIP</a>
                <a href="${PROBLEM_IMPORT_URL}sample-fill-blanks.zip" download>按空计分样板 ZIP</a>
              </div>
            </div>
            <div class="field">
              <label class="label" for="pimpBatchPack">批量题目包 <span class="req">*</span></label>
              <input class="input" type="file" id="pimpBatchPack" accept=".zip,.rar" aria-describedby="pimpBatchHelp">
              <div class="hint" id="pimpBatchHelp">一个 .zip 或 .rar，最大 32 MB，最多 300 道题。</div>
            </div>
          </div>

          <div class="field pimp-duplicate"><label class="label" for="pimpDup">同名题目</label>
            <select class="select" id="pimpDup">
              <option value="skip">跳过同名题目</option>
              <option value="create">新建同名题目</option>
            </select>
          </div>
        </fieldset>
        <div id="pimpError" class="pimp-error" role="alert" hidden></div>
        <div id="pimpResult" aria-live="polite"></div>
      </form>`,
      footer: `<button class="btn" onclick="App.closeModal()">关闭</button>
        <button class="btn btn-primary" id="pimpBtn" type="submit" form="problemImportForm">导入单题</button>`,
    });
    const find = (id) => modal.querySelector('#' + id);
    const form = find('problemImportForm');
    const { import_mode, problem_kind, single_format } = form.elements;
    const md = find('pimpMarkdown'), data = find('pimpData');
    const singlePack = find('pimpSinglePack'), batchPack = find('pimpBatchPack');
    const button = find('pimpBtn'), error = find('pimpError'), result = find('pimpResult');

    function syncForm() {
      const single = import_mode.value === 'single';
      const separate = single_format.value === 'markdown';
      const kind = PROBLEM_IMPORT_KINDS[problem_kind.value];
      const blanks = problem_kind.value === 'fill_blanks';
      find('pimpSingle').hidden = !single;
      find('pimpBatch').hidden = single;
      find('pimpSeparate').hidden = !separate;
      find('pimpPacked').hidden = separate;
      md.required = single && separate;
      data.required = single && separate && blanks;
      singlePack.required = single && !separate;
      batchPack.required = !single;
      find('pimpKindHelp').textContent = kind.markupHelp;
      find('pimpTemplate').href = PROBLEM_IMPORT_URL + kind.template;
      const sample = find('pimpSample');
      sample.hidden = !kind.sample;
      if (kind.sample) sample.href = PROBLEM_IMPORT_URL + kind.sample;
      find('pimpDataLabel').innerHTML = kind.dataLabel + (blanks ? ' <span class="req">*</span>' : '（可选）');
      find('pimpDataHelp').textContent = `.zip 或 .rar，最大 32 MB。${kind.dataHelp}`;
      find('pimpSinglePackHelp').textContent = blanks
        ? '根目录直接放一个 .md 和 1.txt、2.txt 等答案文件。最大 32 MB。'
        : '根目录直接放一份 .md、标程 main.py 和成对的 .in、.out。标程须全 AC。最大 32 MB。';
      button.textContent = single ? '导入单题' : '导入题目包';
      form.querySelectorAll('.pimp-choice').forEach((choice) => {
        choice.classList.toggle('on', choice.querySelector('input').checked);
      });
    }

    form.addEventListener('change', (event) => {
      error.hidden = true;
      result.replaceChildren();
      if (event.target.type === 'radio') syncForm();
      if (event.target.name === 'import_mode') modal.querySelector('.modal-body').scrollTop = 0;
    });
    form.addEventListener('submit', async (event) => {
      event.preventDefault();
      if (problemImportPending) return;
      const single = import_mode.value === 'single';
      const separate = single && single_format.value === 'markdown';
      const primary = (separate ? md : single ? singlePack : batchPack).files[0];
      const companion = separate ? data.files[0] : null;
      const fd = new FormData();
      try {
        checkProblemUpload(primary, separate ? ['md'] : ['zip', 'rar'], separate ? 1 : 32);
        if (companion) checkProblemUpload(companion, ['zip', 'rar'], 32);
        fd.append('file', primary);
        if (companion) fd.append('archive', companion);
        fd.append('import_mode', import_mode.value);
        if (single) fd.append('problem_kind', problem_kind.value);
        fd.append('on_duplicate', find('pimpDup').value);
      } catch (e) {
        error.textContent = e.message;
        error.hidden = false;
        return;
      }
      problemImportPending = true;
      error.hidden = true;
      result.replaceChildren();
      find('pimpFields').disabled = true;
      button.disabled = true;
      button.textContent = '验题并导入中…';
      let report;
      try {
        report = await A.api('POST', PROBLEM_IMPORT_URL + 'import', fd);
        if (form.isConnected) showProblemImportResult(result, report);
        else A.toast(`题目导入完成，新增 ${report.created} 道题`);
      } catch (e) {
        if (form.isConnected) {
          error.textContent = e.message;
          error.hidden = false;
          error.scrollIntoView({ block: 'nearest' });
        } else A.toast(e.message, 'err');
      } finally {
        problemImportPending = false;
        find('pimpFields').disabled = false;
        button.disabled = false;
        syncForm();
      }
      if (report?.created) {
        try {
          await refreshProblemLibrary();
        } catch (e) { A.toast('题目已导入，列表刷新失败', 'err'); }
      }
    });
    syncForm();
  };

  function checkProblemUpload(file, extensions, limit) {
    if (!file) throw new Error('请先选择题目文件');
    if (!extensions.some((ext) => file.name.toLowerCase().endsWith('.' + ext))) {
      throw new Error(`请选择 ${extensions.map((ext) => '.' + ext).join(' 或 ')} 文件`);
    }
    if (!file.size || file.size > limit * 1024 * 1024) throw new Error(`文件须有内容，且不能超过 ${limit} MB`);
  }

  function showProblemImportResult(box, r) {
    const issues = r.issues || [];
    const kinds = { error: '<span class="badge err">失败</span>', skip: '<span class="badge">跳过</span>',
      warn: '<span class="badge warn">提醒</span>' };
    box.innerHTML = `
      <section class="card pimp-results">
        <div class="card-head"><h3>导入结果</h3><span class="small muted right">共读取 ${r.total} 份题面</span></div>
        <div class="card-body">
          <div class="pimp-result-counts">
            <span class="badge ok">新增 ${r.created}</span><span class="badge">跳过 ${r.skipped}</span>
            <span class="badge ${r.failed ? 'err' : ''}">失败 ${r.failed ?? r.total - r.created - r.skipped}</span>
            <span class="small muted">${r.test_points ?? r.testcases} 个测试点 · ${r.blank_count ?? 0} 个按空计分的填空</span>
          </div>
          ${(r.imported || []).length ? `<ul class="pimp-result-list" aria-label="已导入题目">${r.imported.map((p) => `<li>
            <b>P${p.id} ${A.esc(p.title)}</b>
            <div class="small muted">${A.esc(PROBLEM_IMPORT_KINDS[p.kind]?.title)} · ${p.blank_count ? `${p.blank_count} 个填空` :
              p.test_points ? `${p.test_points} 个测试点` : '<span class="badge warn">待补测试数据</span>'}</div>
          </li>`).join('')}</ul>` : ''}
          ${issues.length ? `<ul class="pimp-result-list" aria-label="导入明细">${issues.map((item) => `<li>
            <div class="pimp-result-counts">${kinds[item.kind] || A.esc(item.kind)} <b>${A.esc(item.title || '题目包')}</b></div>
            <div class="small muted">${A.esc(item.reason)}</div>
          </li>`).join('')}</ul>` : ''}
          ${r.issue_count > issues.length ? `<p class="hint">另有 ${r.issue_count - issues.length} 条结果未显示。</p>` : ''}
        </div>
      </section>`;
    box.scrollIntoView({ block: 'nearest' });
  }

  // ---------- 批量导入学生（Excel / CSV）
  V.importUsers = function (isClass = false) {
    const modal = A.modal({
      title: isClass ? '导入班级' : '批量导入学生账号',
      size: 'lg',
      body: `
        <form id="studentImportForm">
        <a class="btn btn-sm" href="/api/admin/users/template" download>下载 Excel 模板</a>
        <p class="hint">表格依次填 UID、姓名、密码和昵称。学生使用 UID 登录。昵称选填，留空时自动生成 12 位字母数字昵称。</p>
        <p class="hint">UID 推荐 6 位数字，由两位年级、两位班级和两位学号组成，例如 <code>070305</code>。模板中的 UID 列已设置为文本。</p>
        ${isClass ? `<div class="field">
          <label class="label" for="impClassName">班级名称</label>
          <input class="input" id="impClassName" name="class_name" maxlength="30" required placeholder="例如：高一（1）班">
          <div class="hint">已有同名班级时追加成员。UID 和姓名匹配的学生直接加入班级。</div>
        </div>` : '<p class="hint">UID 和姓名匹配的已有账号会跳过。旧账号可在用户列表点击「操作 → 补录 UID」。</p>'}
        <div class="field">
          <label class="label" for="impFile">学生名单（Excel 或 CSV）</label>
          <input class="input" type="file" id="impFile" name="file" accept=".xlsx,.csv" required>
        </div>
        <div class="field"><label class="label" for="impStatus">新账号状态</label>
          <select class="select" id="impStatus" name="status">
            <option value="active">正常，可立即登录</option><option value="pending">待审核</option>
          </select></div>
        </form>
        <div id="impResult"></div>`,
      footer: `<button class="btn" onclick="App.closeModal()">关闭</button>
               <button class="btn btn-primary" id="impBtn" type="submit" form="studentImportForm">开始导入</button>`,
    });
    const form = modal.querySelector('#studentImportForm');
    const button = modal.querySelector('#impBtn');
    form.addEventListener('submit', async (event) => {
      event.preventDefault();
      if (button.disabled) return;
      const file = form.elements.file.files[0];
      if (!file || file.size > 8 * 1024 * 1024) return A.toast('请选择不超过 8 MB 的表格', 'err');
      const fields = new FormData(form);
      button.disabled = true;
      button.textContent = '导入中…';
      try {
        const r = await A.api('POST', isClass ? '/api/admin/classes/import' : '/api/admin/users/import', fields);
        if (modal.isConnected) renderStudentImportResult(modal.querySelector('#impResult'), r);
        A.toast(isClass ? `导入完成，${r.joined} 名学生加入班级` : `导入完成，新增 ${r.created} 个账号`);
        if (isClass && V.adminTab === 'classes') V.adClasses();
        if (!isClass && V.adminTab === 'users') V.adUsers();
      } catch (e) {
        A.toast(e.message, 'err');
      } finally {
        button.disabled = false;
        button.textContent = '继续导入';
      }
    });
  };

  function renderStudentImportResult(box, r) {
    const issues = r.issues || [];
    const kinds = { error: '<span class="badge err">失败</span>', skip: '<span class="badge">跳过</span>' };
    box.innerHTML = `
      <div class="card" style="margin-top:18px">
        <div class="card-head"><h3>导入结果${r.class_name ? ` · ${A.esc(r.class_name)}` : ''}</h3>
          <span class="small muted right">共读取 ${r.total} 行</span></div>
        <div class="card-body" style="padding:16px 18px">
          <div class="flex" style="gap:30px;flex-wrap:wrap">
            <div class="stat"><b style="color:var(--green)">${r.created}</b><span>新增账号</span></div>
            ${r.class_name ? `<div class="stat"><b>${r.joined}</b><span>加入班级</span></div>
              <div class="stat"><b>${r.reused}</b><span>其中已有账号</span></div>
              <div class="stat"><b>${r.already_members}</b><span>已在班级</span></div>`
              : `<div class="stat"><b>${r.skipped}</b><span>跳过</span></div>`}
          </div>
        </div>
        ${issues.length ? `<div class="table-wrap" style="border-top:1px solid var(--border)">
          <table class="tbl">
            <thead><tr><th style="width:70px">行号</th><th>UID</th><th>姓名</th>
              <th style="width:80px">类型</th><th>说明</th></tr></thead>
            <tbody>${issues.map((i) => `<tr>
              <td class="num small">${i.row}</td>
              <td class="mono small">${A.esc(i.uid || '—')}</td>
              <td class="small">${A.esc(i.name || '—')}</td>
              <td>${kinds[i.kind] || A.esc(i.kind)}</td>
              <td class="small">${A.esc(i.reason)}</td></tr>`).join('')}</tbody></table></div>` : ''}
        ${r.issue_count > issues.length ? `<p class="card-body tight small muted">共 ${r.issue_count} 条结果，显示前 ${issues.length} 条。</p>` : ''}
      </div>`;
    if (box.scrollIntoView) box.scrollIntoView({ block: 'nearest' });
  }

  // ---------- 竞赛管理
  V.adDelContest = async function (id) {
    if (!(await A.confirm('删除竞赛不会删除题目与提交记录，确定吗？', { danger: true, okText: '删除' }))) return;
    try {
      await A.del('/api/admin/contests/' + id);
      A.toast('竞赛已删除');
      if (A.route === '/contests') await V.contests();
    } catch (e) { A.toast(e.message, 'err'); }
  };

  function toLocalInput(s) {
    if (!s) return '';
    return String(s).replace(' ', 'T').slice(0, 16);
  }

  function activityPicker(id, title, placeholder, ordered = false) {
    return `<div class="field activity-picker" id="${id}">
      <label class="label" for="${id}-search">${title}</label>
      <input class="input" id="${id}-search" type="search" placeholder="${placeholder}">
      <div data-choices class="activity-choices"></div>
      <div class="activity-selected">
        ${ordered ? '' : '<button type="button" class="btn btn-sm" data-clear>全体学生</button>'}
        <div class="small muted" data-summary aria-live="polite"></div>
        <div data-picked></div>
      </div>
    </div>`;
  }

  function mountActivityPicker(id, items, recent, selected, { ordered = false, contest = false, limit }) {
    const root = document.getElementById(id);
    const search = root.querySelector('input[type="search"]');
    const choices = root.querySelector('[data-choices]');
    const picked = root.querySelector('[data-picked]');
    const summary = root.querySelector('[data-summary]');
    const clear = root.querySelector('[data-clear]');
    const itemsById = new Map(items.map((item) => [item.id, item]));
    const recentIds = new Set(recent);
    let dragged = null, dropMark = null;

    function name(item) {
      return ordered ? `P${item.id} · ${A.esc(item.title)}` : A.esc(item.name);
    }

    function choice(item) {
      const checked = selected.includes(item.id) ? 'checked' : '';
      return `<label class="activity-choice check">
        <input type="checkbox" data-choice-id="${item.id}" ${checked}>
        <span>${name(item)}</span>
        <small class="muted">${ordered ? A.esc(item.difficulty) : item.member_count + ' 人'}</small>
      </label>`;
    }

    function renderChoices() {
      const query = search.value.trim().toLowerCase();
      const terms = query.split(/\s+/).filter(Boolean);
      const exactId = ordered && query.match(/^p?([0-9]+)$/);
      const visible = items.filter((item) => {
        if (exactId) return item.id === Number(exactId[1]);
        const text = [item.id, ordered ? 'P' + item.id : '', item.title, item.name, item.difficulty,
          item.description, ...(item.tags || [])].join(' ').toLowerCase();
        return terms.every((term) => text.includes(term));
      });
      const shortcuts = terms.length ? [] : recent.map((itemId) => itemsById.get(itemId)).filter(Boolean);
      const results = shortcuts.length ? visible.filter((item) => !recentIds.has(item.id)) : visible;
      choices.innerHTML = `${shortcuts.length ? `<div class="activity-group">最近常用</div>${shortcuts.map(choice).join('')}` : ''}
        ${shortcuts.length && results.length ? '<div class="activity-group">全部</div>' : ''}
        ${results.slice(0, 100).map(choice).join('')}
        ${results.length > 100 ? '<div class="hint activity-group">搜索可缩小结果范围</div>' : ''}
        ${!visible.length ? '<div class="hint activity-group">没有找到匹配项</div>' : ''}`;
    }

    function renderPicked() {
      summary.textContent = ordered
        ? `已选 ${selected.length} 道题${selected.length > 1 ? '，拖动或使用箭头排序' : ''}`
        : selected.length ? `已选 ${selected.length} 个班级` : '当前下发给全体学生';
      if (clear) clear.classList.toggle('btn-primary', !selected.length);
      picked.innerHTML = selected.map((itemId, index) => {
        const item = itemsById.get(itemId);
        return `<div class="activity-picked" data-picked-id="${itemId}">
          ${ordered ? `<span class="activity-handle" data-handle draggable="true" title="拖动排序" aria-hidden="true">⠿</span>
            <span class="activity-order">${contest ? String.fromCharCode(65 + index) : index + 1}</span>` : ''}
          <span class="activity-picked-name">${item ? name(item) : `已删除（${itemId}）`}</span>
          ${ordered ? `<button type="button" class="btn btn-sm" data-move="-1" aria-label="上移" ${index === 0 ? 'disabled' : ''}>↑</button>
            <button type="button" class="btn btn-sm" data-move="1" aria-label="下移" ${index === selected.length - 1 ? 'disabled' : ''}>↓</button>` : ''}
          <button type="button" class="btn btn-sm btn-ghost" data-remove aria-label="移除">×</button>
        </div>`;
      }).join('');
    }

    function move(from, to) {
      selected.splice(to, 0, selected.splice(from, 1)[0]);
      renderPicked();
    }

    search.addEventListener('input', renderChoices);
    choices.addEventListener('change', (event) => {
      const input = event.target;
      const itemId = Number(input.dataset.choiceId);
      if (!itemsById.has(itemId)) return;
      const index = selected.indexOf(itemId);
      if (input.checked && index < 0) {
        if (selected.length >= limit) {
          input.checked = false;
          return A.toast(`最多可选择 ${limit} ${ordered ? '道题' : '个班级'}`, 'err');
        }
        selected.push(itemId);
      } else if (!input.checked && index >= 0) {
        selected.splice(index, 1);
      }
      renderPicked();
    });
    picked.addEventListener('click', (event) => {
      const button = event.target.closest('button');
      if (!button) return;
      const itemId = Number(button.closest('[data-picked-id]').dataset.pickedId);
      const index = selected.indexOf(itemId);
      if (button.hasAttribute('data-remove')) {
        selected.splice(index, 1);
        const input = choices.querySelector(`[data-choice-id="${itemId}"]`);
        if (input) input.checked = false;
        renderPicked();
        (input || search).focus();
      } else {
        const to = index + Number(button.dataset.move);
        move(index, to);
        const row = picked.querySelector(`[data-picked-id="${itemId}"]`);
        (row.querySelector(`[data-move="${button.dataset.move}"]:enabled`) || row.querySelector('button:enabled')).focus();
      }
    });
    if (clear) clear.addEventListener('click', () => {
      selected.length = 0;
      renderChoices();
      renderPicked();
    });

    if (ordered) {
      function clearDropMark() {
        if (dropMark) dropMark.classList.remove('drop-before', 'drop-after');
        dropMark = null;
      }
      function target(event) {
        if (dragged === null) return null;
        const row = event.target.closest('[data-picked-id]');
        return row && Number(row.dataset.pickedId) !== dragged ? row : null;
      }
      function afterMidpoint(row, event) {
        const rect = row.getBoundingClientRect();
        return event.clientY > rect.top + rect.height / 2;
      }
      picked.addEventListener('dragstart', (event) => {
        const handle = event.target.closest('[data-handle]');
        if (!handle) return;
        dragged = Number(handle.closest('[data-picked-id]').dataset.pickedId);
        event.dataTransfer.effectAllowed = 'move';
        event.dataTransfer.setData('text/plain', String(dragged));
      });
      picked.addEventListener('dragover', (event) => {
        const row = target(event);
        clearDropMark();
        if (!row) return;
        event.preventDefault();
        event.dataTransfer.dropEffect = 'move';
        dropMark = row;
        row.classList.add(afterMidpoint(row, event) ? 'drop-after' : 'drop-before');
      });
      picked.addEventListener('drop', (event) => {
        const row = target(event);
        if (!row) return;
        event.preventDefault();
        const from = selected.indexOf(dragged);
        const onto = selected.indexOf(Number(row.dataset.pickedId));
        const to = onto + Number(afterMidpoint(row, event)) - Number(from < onto);
        dragged = null;
        clearDropMark();
        move(from, to);
      });
      picked.addEventListener('dragend', () => {
        dragged = null;
        clearDropMark();
      });
      picked.addEventListener('dragleave', (event) => {
        if (!picked.contains(event.relatedTarget)) clearDropMark();
      });
    }
    renderChoices();
    renderPicked();
  }

  const contestKindRules = {
    acm: '按通过题数排名。同题通过前的错误提交每次增加 20 分钟罚时，题数相同则罚时少者优先。',
    ioi: '每道题保留最高得分，按各题分数之和排名，无罚时。',
    oi: '每道题取最后一次有效评测的得分，按各题分数之和排名，无罚时。',
  };

  V.adminNewContest = function () {
    const now = new Date();
    const fmt = (d) => new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
    V.cf = { id: null, title: '', description: '', start_at: fmt(now), end_at: fmt(new Date(now.getTime() + 7200000)),
      kind: 'acm', password: '', visible: true, problem_ids: [] };
    V.openContestForm();
  };

  V.adminEditContest = async function (id) {
    const c = await A.get('/api/admin/contests/' + id);
    V.cf = { id: c.id, title: c.title, description: c.description, start_at: toLocalInput(c.start_at),
      end_at: toLocalInput(c.end_at), kind: c.kind, password: c.password, visible: !!c.visible,
      problem_ids: c.problem_ids || [] };
    V.openContestForm();
  };

  V.openContestForm = async function () {
    const f = V.cf;
    let options;
    try { options = await A.get('/api/admin/activity-options'); }
    catch (e) { return A.toast(e.message, 'err'); }
    if (V.cf !== f) return;
    const modal = A.modal({
      title: f.id ? '编辑竞赛' : '创建竞赛',
      size: 'lg',
      body: `
        <div class="form-grid">
          <div class="field"><label class="label">标题 <span class="req">*</span></label>
            <input class="input" id="cTitle" value="${A.esc(f.title)}" oninput="V.cf.title=this.value"></div>
          <div class="field"><label class="label" for="contestKind">赛制</label>
            <select class="select" id="contestKind" aria-describedby="contestKindRule">
              ${Object.keys(contestKindRules).map(kind => `<option value="${kind}" ${f.kind === kind ? 'selected' : ''}>${kind.toUpperCase()}</option>`).join('')}
            </select>
            <div class="hint" id="contestKindRule">${contestKindRules[f.kind] || contestKindRules.acm}</div></div>
        </div>
        <div class="form-grid">
          <div class="field"><label class="label">开始时间 <span class="req">*</span></label>
            <input class="input" type="datetime-local" step="60" required value="${A.esc(f.start_at)}" onchange="V.cf.start_at=this.value"></div>
          <div class="field"><label class="label">结束时间 <span class="req">*</span></label>
            <input class="input" type="datetime-local" step="60" required value="${A.esc(f.end_at)}" onchange="V.cf.end_at=this.value"></div>
        </div>
        <div class="form-grid">
          <div class="field"><label class="label">比赛密码（选填）</label>
            <input class="input" value="${A.esc(f.password)}" placeholder="留空则所有人可报名" oninput="V.cf.password=this.value"></div>
          <div class="field"><label class="label">可见性</label>
            <label class="check" style="height:36px"><input type="checkbox" ${f.visible ? 'checked' : ''}
              onchange="V.cf.visible=this.checked"> 在竞赛列表中显示</label></div>
        </div>
        <div class="field"><label class="label">比赛说明</label>
          <textarea class="textarea" rows="3" oninput="V.cf.description=this.value">${A.esc(f.description)}</textarea></div>
        ${activityPicker('contest-problems', '选择题目', '搜索题号、标题或标签', true)}`,
      footer: `<button class="btn" onclick="App.closeModal()">取消</button>
        <button class="btn btn-primary" onclick="V.saveContest()">保存</button>`,
    });
    modal.querySelector('#contestKind').addEventListener('change', (event) => {
      f.kind = event.currentTarget.value;
      modal.querySelector('#contestKindRule').textContent = contestKindRules[f.kind];
    });
    mountActivityPicker('contest-problems', options.problems, options.recent_problems, f.problem_ids,
      { ordered: true, contest: true, limit: 26 });
  };

  V.saveContest = async function () {
    const f = V.cf;
    const route = A.route;
    const modal = document.querySelector('#modalRoot .modal');
    if (!f.title.trim()) return A.toast('请填写竞赛标题', 'err');
    if (!f.start_at || !f.end_at) return A.toast('请填写开始时间和结束时间', 'err');
    if (f.end_at <= f.start_at) {
      return A.toast('结束时间必须晚于开始时间', 'err');
    }
    try {
      if (f.id) await A.put('/api/admin/contests/' + f.id, f);
      else await A.post('/api/admin/contests', f);
      if (modal?.isConnected) A.closeModal();
      A.toast('竞赛已保存');
      if (A.route === route) await A.rerender();
    } catch (e) { A.toast(e.message, 'err'); }
  };

  // ---------- 作业管理
  V.adDelAssignment = async function (id) {
    if (!(await A.confirm('确定删除这份作业吗？', { danger: true, okText: '删除' }))) return;
    try {
      await A.del('/api/admin/assignments/' + id);
      A.toast('作业已删除');
      if (A.route === '/assignments') await V.assignments();
    } catch (e) { A.toast(e.message, 'err'); }
  };

  V.adminNewAssignment = function () {
    const now = new Date();
    const fmt = (d) => new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
    V.af = { id: null, title: '', description: '', start_at: fmt(now),
      end_at: fmt(new Date(now.getTime() + 7 * 86400000)), visible: true,
      problem_ids: [], class_ids: [] };
    V.openAssignmentForm();
  };

  V.adminEditAssignment = async function (id) {
    const a = await A.get('/api/admin/assignments/' + id);
    V.af = { id: a.id, title: a.title, description: a.description, start_at: toLocalInput(a.start_at),
      end_at: toLocalInput(a.end_at), reward: a.reward, visible: !!a.visible,
      problem_ids: a.problem_ids || [], class_ids: a.class_ids || [] };
    V.openAssignmentForm();
  };

  V.openAssignmentForm = async function () {
    const f = V.af;
    let options;
    try { options = await A.get('/api/admin/activity-options'); }
    catch (e) { return A.toast(e.message, 'err'); }
    if (V.af !== f) return;
    if (!f.id) f.reward = options.assignment_default_points;
    A.modal({
      title: f.id ? '编辑作业' : '布置作业',
      size: 'lg',
      body: `
        <div class="form-grid">
          <div class="field"><label class="label">标题 <span class="req">*</span></label>
            <input class="input" id="aTitle" value="${A.esc(f.title)}" oninput="V.af.title=this.value"></div>
          <div class="field"><label class="label" for="aReward">完成奖励（积分）</label>
            <input class="input" id="aReward" type="number" min="0" max="500" step="1" required value="${A.esc(f.reward)}"></div>
        </div>
        <div class="form-grid">
          <div class="field"><label class="label">开始时间</label>
            <input class="input" type="datetime-local" value="${f.start_at}" onchange="V.af.start_at=this.value"></div>
          <div class="field"><label class="label">截止时间 <span class="req">*</span></label>
            <input class="input" type="datetime-local" value="${f.end_at}" onchange="V.af.end_at=this.value"></div>
        </div>
        ${activityPicker('assignment-classes', '下发班级', '搜索班级名称')}
        <div class="field"><label class="label">作业说明</label>
          <textarea class="textarea" rows="3" oninput="V.af.description=this.value">${A.esc(f.description)}</textarea></div>
        ${activityPicker('assignment-problems', '选择题目', '搜索题号、标题或标签', true)}`,
      footer: `<button class="btn" onclick="App.closeModal()">取消</button>
        <button class="btn btn-primary" onclick="V.saveAssignment()">保存</button>`,
    });
    mountActivityPicker('assignment-classes', options.classes, options.recent_classes, f.class_ids, { limit: 50 });
    mountActivityPicker('assignment-problems', options.problems, options.recent_problems, f.problem_ids,
      { ordered: true, limit: 50 });
  };

  V.saveAssignment = async function () {
    const f = V.af;
    const route = A.route;
    const modal = document.querySelector('#modalRoot .modal');
    if (!f.title.trim()) return A.toast('请填写作业标题', 'err');
    if (!f.problem_ids.length) return A.toast('请至少选择一道题', 'err');
    const reward = document.getElementById('aReward');
    if (!reward.reportValidity()) return;
    f.reward = reward.valueAsNumber;
    try {
      if (f.id) await A.put('/api/admin/assignments/' + f.id, f);
      else await A.post('/api/admin/assignments', f);
      if (modal?.isConnected) A.closeModal();
      A.toast('作业已保存');
      if (A.route === route) await A.rerender();
    } catch (e) { A.toast(e.message, 'err'); }
  };

  // ---------- 商城管理
  async function renderAdminMallItems(box) {
    const items = await A.get('/api/admin/mall');
    if (!box.isConnected) return;
    box.innerHTML = `
      <div class="card">
        <div class="card-head" style="flex-wrap:wrap">
          <span class="small muted">共 ${items.length} 件商品</span>
          <div class="right module-management-controls">
            <button class="btn" onclick="V.openPointRules()">积分规则</button>
            <button class="btn btn-primary" onclick="V.adminNewItem()">添加商品</button>
          </div>
        </div>
        <div class="table-wrap"><table class="tbl">
        <thead><tr><th style="width:60px"></th><th>商品</th><th style="width:100px">分类</th>
          <th class="num" style="width:90px">积分</th><th class="num" style="width:90px">库存</th>
          <th style="width:90px">状态</th><th style="width:150px"></th></tr></thead>
        <tbody>${items.map((it) => `<tr>
          <td style="font-size:22px">${A.esc(it.icon || '🎁')}</td>
          <td><div class="cell-title">${A.esc(it.name)}</div>
            <div class="cell-sub">${A.esc(it.description || '')}</div></td>
          <td class="small">${A.esc(it.category)}</td>
          <td class="num"><b style="color:var(--amber)">${it.cost}</b></td>
          <td class="num small">${it.stock < 0 ? '不限' : it.stock}</td>
          <td>${it.visible ? '<span class="badge ok">上架</span>' : '<span class="badge">下架</span>'}</td>
          <td class="num">
            <button class="btn btn-sm" onclick="V.adminEditItem(${it.id})">编辑</button>
            <button class="btn btn-sm btn-ghost" style="color:var(--red)" onclick="V.adDelItem(${it.id})">删除</button>
          </td></tr>`).join('') || `<tr><td colspan="7">${emptyBox('商城为空')}</td></tr>`}</tbody>
      </table></div></div>`;
  }

  V.openPointRules = async function () {
    const query = A.query;
    let full;
    try { full = await A.get('/api/admin/settings'); }
    catch (e) { return A.toast(e.message, 'err'); }
    if (A.route !== '/mall' || A.query !== query || !A.isAdmin()) return;
    let points = A.meta.settings.difficulty_points;
    try { points = JSON.parse(full.difficulty_points) || points; }
    catch { /* 沿用站点默认积分 */ }
    const pointRow = (id, label, value, max = Number.MAX_SAFE_INTEGER) => `
      <label class="kv" style="align-items:center">
        <span>${label}</span>
        <input class="input input-sm" id="${id}" style="width:90px" type="number"
          min="0" max="${max}" step="1" required value="${A.esc(value)}">
      </label>`;
    A.modal({
      title: '积分规则',
      body: `<form id="pointRules" onsubmit="event.preventDefault(); V.savePointRules(this)">
        <p class="hint">按难度设置题目首通过积分。</p>
        ${A.meta.difficulties.map((difficulty, i) =>
          pointRow('dp' + i, A.diffBadge(difficulty), points?.[difficulty] ?? 0)).join('')}
        ${pointRow('contestAcPoints', '竞赛通过奖励', full.contest_ac_points)}
        <p class="hint">在竞赛中通过题目后，每人每场最多领取一次。</p>
        ${pointRow('assignmentDefaultPoints', '作业默认完成奖励', full.assignment_default_points, 500)}
        <p class="hint">布置新作业时自动填入，可为每份作业单独调整。奖励填 0 表示停发。</p>
      </form>`,
      footer: `<button class="btn" onclick="App.closeModal()">取消</button>
        <button class="btn btn-primary" id="savePointRules" form="pointRules" type="submit">保存积分规则</button>`,
    });
  };

  V.adDelItem = async function (id) {
    const query = A.query;
    if (!(await A.confirm('删除商品不会影响已有兑换记录，确定吗？', { danger: true, okText: '删除' }))) return;
    await A.del('/api/admin/mall/' + id);
    A.toast('已删除');
    if (A.route === '/mall' && A.query === query) await V.mall();
  };

  V.adminNewItem = function () {
    V.if_ = { id: null, name: '', description: '', icon: '🎁', category: '实物', cost: 50, stock: 10, visible: true, sort: 0 };
    V.openItemForm();
  };

  V.adminEditItem = async function (id) {
    const items = await A.get('/api/admin/mall');
    const it = items.find((x) => x.id === id);
    if (!it) return A.toast('商品不存在', 'err');
    V.if_ = { id: it.id, name: it.name, description: it.description, icon: it.icon, category: it.category,
      cost: it.cost, stock: it.stock, visible: !!it.visible, sort: it.sort };
    V.openItemForm();
  };

  V.openItemForm = function () {
    const f = V.if_;
    A.modal({
      title: f.id ? '编辑商品' : '添加商品',
      size: 'sm',
      body: `
        <div class="form-grid">
          <div class="field"><label class="label">商品名称 <span class="req">*</span></label>
            <input class="input" id="iName" value="${A.esc(f.name)}" oninput="V.if_.name=this.value"></div>
          <div class="field"><label class="label">图标（emoji）</label>
            <input class="input" value="${A.esc(f.icon)}" oninput="V.if_.icon=this.value" placeholder="🎁"></div>
        </div>
        <div class="field"><label class="label">描述</label>
          <textarea class="textarea" rows="2" oninput="V.if_.description=this.value">${A.esc(f.description)}</textarea></div>
        <div class="form-grid">
          <div class="field"><label class="label">所需积分</label>
            <input class="input" type="number" value="${f.cost}" oninput="V.if_.cost=+this.value"></div>
          <div class="field"><label class="label">库存（-1 为不限）</label>
            <input class="input" type="number" value="${f.stock}" oninput="V.if_.stock=+this.value"></div>
        </div>
        <div class="form-grid">
          <div class="field"><label class="label">分类</label>
            <input class="input" value="${A.esc(f.category)}" oninput="V.if_.category=this.value"></div>
          <div class="field"><label class="label">上架</label>
            <label class="check" style="height:36px"><input type="checkbox" ${f.visible ? 'checked' : ''}
              onchange="V.if_.visible=this.checked"> 在学生端显示</label></div>
        </div>`,
      footer: `<button class="btn" onclick="App.closeModal()">取消</button>
        <button class="btn btn-primary" onclick="V.saveItem()">保存</button>`,
    });
  };

  V.saveItem = async function () {
    const f = V.if_;
    if (!f.name.trim()) return A.toast('请填写商品名称', 'err');
    try {
      if (f.id) await A.put('/api/admin/mall/' + f.id, f);
      else await A.post('/api/admin/mall', f);
      A.closeModal(); A.toast('已保存');
      if (A.route === '/mall' && !A.query.tab) await V.mall();
    } catch (e) { A.toast(e.message, 'err'); }
  };

  // ---------- 兑换处理
  async function renderMallRedemptions(box) {
    const records = await A.get('/api/redemptions?all=1');
    if (!box.isConnected) return;
    box.innerHTML = renderAdminRedemptions(records);
    box.querySelectorAll('[data-redemption-detail]').forEach((button) => {
      const id = Number(button.dataset.redemptionDetail);
      button.addEventListener('click', () => showRedemptionDetail(records.find((record) => record.id === id)));
    });
  }

  function renderAdminRedemptions(list) {
    if (!list.length) return `<div class="card"><div class="card-body">${emptyBox('暂无兑换申请')}</div></div>`;
    const pendingCount = list.filter((r) => r.status === 'pending').length;
    return `<div class="card">
      <div class="card-head" style="flex-wrap:wrap">
        <h3>兑换申请</h3><span class="right small muted">显示 ${list.length} 条 · 待处理 ${pendingCount} 条</span>
      </div>
      <div class="table-wrap"><table class="tbl">
        <thead><tr><th>学生</th><th>商品</th><th class="num" style="width:70px">数量</th>
          <th class="num" style="width:80px">积分</th><th style="width:110px">状态</th>
          <th style="width:140px">申请时间</th><th style="width:240px"></th></tr></thead>
        <tbody>${list.map((r) => `<tr>
          <td><div class="cell-title">${A.esc(r.display_name)}</div>
            <div class="cell-sub">${A.esc(r.username)}</div></td>
          <td>${A.esc(r.item_name)}</td>
          <td class="num">${r.count}</td>
          <td class="num">${r.cost}</td>
          <td>${V.redStatus(r.status)}</td>
          <td class="small muted">${A.fmtDate(r.created_at)}</td>
          <td class="num">
            <button type="button" class="btn btn-sm" data-redemption-detail="${r.id}">查看</button>
            ${r.status === 'pending' ? `
              <button class="btn btn-sm btn-primary" onclick="V.adHandleRed(${r.id},'approved')">受理</button>
              <button class="btn btn-sm btn-ghost" style="color:var(--red)" onclick="V.adHandleRed(${r.id},'rejected')">驳回退分</button>`
              : r.status === 'approved' ? `<button class="btn btn-sm" onclick="V.adHandleRed(${r.id},'delivered')">标记已领取</button>`
              : ''}
          </td></tr>`).join('')}</tbody></table></div></div>`;
  }

  function showRedemptionDetail(record) {
    A.modal({
      title: `兑换详情 #${record.id}`,
      body: `<div class="redemption-detail">
        <div class="kv"><span>学生</span><b>${A.esc(record.display_name)}</b></div>
        <div class="kv"><span>登录标识</span><b>${A.esc(record.username)}</b></div>
        <div class="kv"><span>商品</span><b>${A.esc(record.item_name)}</b></div>
        <div class="kv"><span>数量</span><b>${record.count}</b></div>
        <div class="kv"><span>兑换积分</span><b>${record.cost}</b></div>
        <div class="kv"><span>状态</span>${V.redStatus(record.status)}</div>
        <div class="kv"><span>申请时间</span><b>${A.fmtDate(record.created_at)}</b></div>
        <div class="kv"><span>处理时间</span><b>${A.fmtDate(record.handled_at)}</b></div>
        <div class="kv"><span>申请备注</span><b>${A.esc(record.note || '—')}</b></div>
        <div class="kv"><span>处理备注</span><b>${A.esc(record.admin_note || '—')}</b></div>
      </div>`,
      onMount: (modal) => modal.querySelector('.modal-head button').focus(),
    });
  }

  V.adHandleRed = async function (id, action) {
    let note = '';
    if (action === 'rejected') {
      const r = await A.prompt({ title: '驳回兑换', label: '驳回原因（会展示给学生）', placeholder: '例如：库存不足' });
      if (r === null) return;
      note = r;
    }
    try {
      await A.post(`/api/redemptions/${id}/handle`, { action, note });
      A.toast('已处理');
      if (A.route === '/mall' && A.query.tab === 'redemptions') await V.mall();
    } catch (e) { A.toast(e.message, 'err'); }
  };

  // ---------- 设置
  function loginLocks(sec) {
    const locked = [
      ...sec.by_user.filter((entry) => entry.locked).map((entry) => ({ ...entry, kind: 'user', key: entry.username })),
      ...sec.by_ip.filter((entry) => entry.locked).map((entry) => ({ ...entry, kind: 'ip', key: entry.ip })),
    ];
    return `<div class="hint" style="margin-bottom:6px">当前被锁定（${locked.length}）</div>
      ${locked.length ? locked.map((entry) => `<div class="list-item">
        <div class="ico">🔒</div>
        <div style="min-width:0;flex:1">
          <div style="overflow-wrap:anywhere"><b>${A.esc(entry.key)}</b>
            <span class="badge">${entry.kind === 'user' ? '账号' : 'IP'}</span></div>
          <div class="small muted">失败 ${entry.fails} 次 · 最后一次 ${A.fmtTime(entry.last)}</div>
        </div>
        <button type="button" class="btn btn-sm" data-kind="${entry.kind}" data-key="${A.esc(entry.key)}"
          onclick="V.unlockLogin(this.dataset.kind, this.dataset.key, this)">解锁</button>
      </div>`).join('') : '<p class="muted small">没有被锁定的账号或 IP。</p>'}`;
  }

  async function updateLoginLocks() {
    const locks = document.getElementById('loginLocks');
    if (!locks) return;
    const security = await A.get('/api/admin/security/login');
    if (locks.isConnected) locks.innerHTML = loginLocks(security);
  }

  V.adSettings = async function () {
    const box = document.getElementById('adBody');
    const [meta, full, sec] = await Promise.all([
      A.refreshMeta(),
      A.get('/api/admin/settings'),
      A.get('/api/admin/security/login'),
    ]);
    if (!box?.isConnected || A.route !== '/admin' || V.adminTab !== 'settings') return;
    const s = meta.settings;
    const lg = sec.rules;
    box.innerHTML = `
      <div class="grid grid-2" style="align-items:start">
        <div class="card"><div class="card-head"><h3>站点设置</h3></div>
          <form class="card-body" onsubmit="event.preventDefault(); V.saveSettings(this)">
            <div class="field"><label class="label">站点名称</label>
              <input class="input" id="stName" value="${A.esc(s.site_name)}"></div>
            <div class="field"><label class="label">副标题</label>
              <input class="input" id="stSub" value="${A.esc(s.site_subtitle)}"></div>
            <div class="field"><label class="label">页脚文字</label>
              <input class="input" id="stFoot" value="${A.esc(s.footer_text)}"></div>
            <div class="divider"></div>
            <label class="check" style="margin-bottom:10px"><input type="checkbox" id="stReg" ${s.registration_open ? 'checked' : ''}>
              开放新用户注册</label><br>
            <label class="check"><input type="checkbox" id="stAuto" ${s.auto_approve ? 'checked' : ''}>
              注册后自动通过审核（不需要人工审核）</label>
            <div class="divider"></div>
            <div class="field"><label class="label" for="stWorkers">评测进程数</label>
              <input class="input" type="number" id="stWorkers" min="1" max="8" required
                value="${A.esc(full.judge_workers || '2')}">
              <p class="hint">允许同时评测 1–8 份提交。减少进程数需要重启服务。</p>
            </div>
            <div class="field"><label class="label" for="stJudgePy">评测解释器</label>
              <input class="input" id="stJudgePy" list="pySuggest"
                placeholder="${A.esc(full.judge_python_effective || '')}" value="${A.esc(full.judge_python || '')}">
              <datalist id="pySuggest"><option value="${A.esc(full.server_python || '')}"></option></datalist>
              <p class="hint">留空时使用服务的 Python。当前生效 <code id="stJudgeEffective"
                style="overflow-wrap:anywhere">${A.esc(full.judge_python_effective || '')}</code></p>
            </div>
            <button type="submit" class="btn btn-primary">保存设置</button>
          </form></div>

        <div class="card"><div class="card-head" style="flex-wrap:wrap"><h3>登录保护</h3>
          <a class="btn btn-sm right" href="#/admin/login-records">查看登录记录</a></div>
          <div class="card-body">
            <form onsubmit="event.preventDefault(); V.saveLoginGuard(this)">
              <label class="check" style="margin-bottom:12px">
                <input type="checkbox" id="lgOn" ${lg.on ? 'checked' : ''}> 开启登录保护</label>
              <p class="hint" style="margin-bottom:10px">同一 IP 或账号在锁定时长内的失败次数达到上限时，系统暂时拒绝登录，到期自动恢复。</p>
              <label class="kv" style="align-items:center"><span>同一 IP 失败上限</span>
                <input class="input input-sm" type="number" min="3" max="100" id="lgIp" required
                  value="${lg.ip_limit}" style="width:90px"></label>
              <label class="kv" style="align-items:center"><span>同一账号失败上限</span>
                <input class="input input-sm" type="number" min="3" max="50" id="lgUser" required
                  value="${lg.user_limit}" style="width:90px"></label>
              <label class="kv" style="align-items:center"><span>锁定时长（秒）</span>
                <input class="input input-sm" type="number" min="30" max="86400" id="lgLock" required
                  value="${lg.lock}" style="width:110px"></label>
              <div class="divider"></div>
              <button type="submit" class="btn btn-primary">保存登录保护</button>
            </form>
            <p class="hint" style="margin-top:8px">无法登录后台时，在项目目录运行
              <code style="overflow-wrap:anywhere">python tools/login_guard.py --unlock 登录标识</code> 解锁。</p>
            <div class="divider"></div>
            <div id="loginLocks">${loginLocks(sec)}</div>
          </div></div>
      </div>`;
  };

  V.adLoginRecords = async function () {
    A.setCrumb([{ t: '管理后台', href: '#/admin?tab=settings' }, { t: '登录记录' }]);
    if (!A.isAdmin()) {
      view().innerHTML = `<div class="card"><div class="card-body">${emptyBox('需要管理员权限', '', '🔒')}</div></div>`;
      return;
    }
    const query = A.query;
    const { recent } = await A.get('/api/admin/security/login');
    if (A.route !== '/admin/login-records' || A.query !== query) return;
    view().innerHTML = `
      <div class="page-head">
        <div><h1>登录记录</h1><p>最多显示最近 50 条登录尝试</p></div>
        <div class="right"><a class="btn" href="#/admin?tab=settings">返回设置</a></div>
      </div>
      <div class="card"><div class="table-wrap"><table class="tbl">
        <thead><tr><th>时间</th><th>账号</th><th>IP</th><th>结果</th></tr></thead>
        <tbody>${recent.map((record) => `<tr>
          <td class="small muted" style="white-space:nowrap">${A.fmtDate(record.created_at)}</td>
          <td class="small">${A.esc(record.username) || '—'}</td>
          <td class="small mono" style="white-space:nowrap">${A.esc(record.ip) || '—'}</td>
          <td>${record.success ? '<span class="badge ok">成功</span>' : '<span class="badge warn">失败</span>'}</td>
        </tr>`).join('') || '<tr><td colspan="4" class="muted small">还没有登录记录</td></tr>'}</tbody>
      </table></div></div>`;
  };

  V.saveSettings = async function (form) {
    const { stName, stSub, stFoot, stReg, stAuto, stWorkers, stJudgePy } = form.elements;
    const button = form.querySelector('button[type="submit"]');
    if (!stWorkers.reportValidity() || button.disabled) return;
    button.disabled = true;
    try {
      await A.put('/api/admin/settings', {
        site_name: stName.value.trim() || '星火 OJ',
        site_subtitle: stSub.value.trim(),
        footer_text: stFoot.value.trim(),
        registration_open: stReg.checked ? '1' : '0',
        auto_approve: stAuto.checked ? '1' : '0',
        judge_workers: stWorkers.valueAsNumber,
        judge_python: stJudgePy.value.trim(),
      });
      const [meta, full] = await Promise.all([A.refreshMeta(), A.get('/api/admin/settings')]);
      if (form.isConnected) {
        form.querySelector('#stJudgeEffective').textContent = full.judge_python_effective;
        stJudgePy.placeholder = full.judge_python_effective;
      }
      const s = meta.settings;
      document.getElementById('brandName').textContent = s.site_name;
      document.getElementById('brandSub').textContent = s.site_subtitle;
      document.getElementById('foot').textContent = s.footer_text;
      A.toast('设置已保存');
    } catch (e) { A.toast(e.message, 'err'); }
    finally { button.disabled = false; }
  };

  V.savePointRules = async function (form) {
    const cols = A.meta.difficulties;
    const difficultyInputs = cols.map((_, i) => form.elements['dp' + i]);
    const { contestAcPoints, assignmentDefaultPoints } = form.elements;
    const button = document.getElementById('savePointRules');
    if (!form.reportValidity() || button.disabled) return;
    const dp = Object.fromEntries(cols.map((d, i) => [d, difficultyInputs[i].valueAsNumber]));
    button.disabled = true;
    try {
      await A.put('/api/admin/settings', {
        difficulty_points: dp,
        contest_ac_points: contestAcPoints.valueAsNumber,
        assignment_default_points: assignmentDefaultPoints.valueAsNumber,
      });
      await A.refreshMeta();
      if (form.isConnected) A.closeModal();
      A.toast('积分规则已保存');
    } catch (e) { A.toast(e.message, 'err'); }
    finally { button.disabled = false; }
  };

  V.saveLoginGuard = async function (form) {
    const { lgOn, lgIp, lgUser, lgLock } = form.elements;
    const button = form.querySelector('button[type="submit"]');
    if (!form.reportValidity() || button.disabled) return;
    button.disabled = true;
    try {
      await A.put('/api/admin/settings', {
        login_guard: lgOn.checked ? '1' : '0',
        login_ip_limit: lgIp.valueAsNumber,
        login_user_limit: lgUser.valueAsNumber,
        login_lock_seconds: lgLock.valueAsNumber,
      });
      A.toast('登录保护设置已保存');
      await updateLoginLocks();
    } catch (e) { A.toast(e.message, 'err'); }
    finally { button.disabled = false; }
  };

  V.unlockLogin = async function (kind, key, button) {
    if (button.disabled) return;
    button.disabled = true;
    try {
      const payload = kind === 'ip' ? { ip: key } : { username: key };
      const d = await A.post('/api/admin/security/unlock', payload);
      A.toast('已解锁，清掉 ' + (d.cleared || 0) + ' 条失败记录');
      await updateLoginLocks();
    } catch (e) { A.toast(e.message, 'err'); }
    finally { button.disabled = false; }
  };

  V.adNewAnn = function () {
    A.modal({
      title: '发布公告',
      body: `<div class="field"><label class="label">标题</label>
          <input class="input" id="anTitle" placeholder="公告标题"></div>
        <div class="field"><label class="label">内容（支持 Markdown）</label>
          <textarea class="textarea" id="anBody" rows="6"></textarea></div>
        <div class="flex" style="flex-wrap:wrap">
          <label class="check"><input type="checkbox" id="anShowOnHome" checked> 在首页显示</label>
          <label class="check"><input type="checkbox" id="anPin"> 置顶</label>
        </div>`,
      footer: `<button class="btn" onclick="App.closeModal()">取消</button>
        <button class="btn btn-primary" onclick="V.adSaveAnn()">发布</button>`,
    });
  };

  V.adSaveAnn = async function () {
    try {
      await A.post('/api/admin/announcements', {
        title: document.getElementById('anTitle').value.trim(),
        content: document.getElementById('anBody').value,
        pinned: document.getElementById('anPin').checked,
        show_on_home: document.getElementById('anShowOnHome').checked,
      });
      A.closeModal();
      A.toast('公告已发布');
      await refreshAnnouncementSettings();
    } catch (e) { A.toast(e.message, 'err'); }
  };

  async function refreshAnnouncementSettings() {
    await A.refreshMeta();
    if (A.route === '/admin' && V.adminTab === 'overview') await V.adOverview();
    else if (A.route === '/') await A.rerender();
  }

  V.adSetAnnHome = async function (id, showOnHome, button) {
    if (button.disabled) return;
    button.disabled = true;
    try {
      await A.put(`/api/admin/announcements/${id}/visibility`, { show_on_home: showOnHome });
      A.toast(showOnHome ? '公告已在首页显示' : '公告已从首页隐藏');
      await refreshAnnouncementSettings();
    } catch (e) { A.toast(e.message, 'err'); }
    finally { button.disabled = false; }
  };

  V.adDelAnn = async function (id) {
    if (!(await A.confirm('确定删除这条公告吗？', { danger: true }))) return;
    try {
      await A.del('/api/admin/announcements/' + id);
      await refreshAnnouncementSettings();
    } catch (e) { A.toast(e.message, 'err'); }
  };
})();
