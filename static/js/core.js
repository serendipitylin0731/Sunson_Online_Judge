/* ============================================================
   星火 OJ — 前端核心：API / 路由 / 通用组件
   ============================================================ */
(function () {
  'use strict';

  const App = {};
  const V = {};
  const PROBLEM_PATH = /^\/problem\/(\d+)$/;
  let savedSidebarCollapsed = false;
  window.App = App;
  window.V = V;

  // ---------------------------------------------------------- 工具
  const esc = (s) => String(s == null ? '' : s)
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;').replace(/'/g, '&#39;');

  function fmtTime(s) {
    if (!s) return '—';
    return String(s).slice(5, 16);
  }
  function fmtDate(s) {
    if (!s) return '—';
    return String(s).slice(0, 16);
  }
  function ago(s) {
    if (!s) return '';
    const t = new Date(String(s).replace(' ', 'T')).getTime();
    const d = Math.floor((Date.now() - t) / 1000);
    if (d < 60) return '刚刚';
    if (d < 3600) return Math.floor(d / 60) + ' 分钟前';
    if (d < 86400) return Math.floor(d / 3600) + ' 小时前';
    if (d < 86400 * 30) return Math.floor(d / 86400) + ' 天前';
    return String(s).slice(0, 10);
  }
  function remain(endStr) {
    const end = new Date(String(endStr).replace(' ', 'T')).getTime();
    let ms = end - Date.now();
    if (ms <= 0) return '已结束';
    const d = Math.floor(ms / 86400000);
    const h = Math.floor(ms % 86400000 / 3600000);
    const m = Math.floor(ms % 3600000 / 60000);
    if (d > 0) return d + ' 天 ' + h + ' 小时';
    if (h > 0) return h + ' 小时 ' + m + ' 分';
    return m + ' 分钟';
  }
  function hms(endTime) {
    const end = typeof endTime === 'number' ? endTime : new Date(String(endTime).replace(' ', 'T')).getTime();
    let ms = end - Date.now();
    if (ms <= 0) return '00:00:00';
    const d = Math.floor(ms / 86400000);
    const h = Math.floor(ms % 86400000 / 3600000);
    const m = Math.floor(ms % 3600000 / 60000);
    const s = Math.floor(ms % 60000 / 1000);
    const pad = (n) => String(n).padStart(2, '0');
    return (d > 0 ? d + '天 ' : '') + pad(h) + ':' + pad(m) + ':' + pad(s);
  }

  const STATUS = {
    PD: ['等待评测', 'pd'], JD: ['评测中', 'jd'], AC: ['通过', 'ac'], WA: ['答案错误', 'wa'], VOID: ['违规（VOID）', 'wa'],
    TLE: ['超出时间限制', 'tle'], MLE: ['超出内存限制', 'tle'], RE: ['运行错误', 're'], CE: ['语法错误', 'ce'],
    OLE: ['输出超限', 'tle'], SE: ['系统错误', 'ce'],
  };
  function statusBadge(st) {
    const s = STATUS[st] || [st || '未知', 'ce'];
    return `<span class="badge ${s[1]}">${esc(s[0])}</span>`;
  }
  const DIFFICULTY_ICONS = ['💧', '🌱', '⚙️', '🔥', '💥'];
  function diffBadge(d) {
    const i = (App.meta?.difficulties || []).indexOf(d);
    const mark = DIFFICULTY_ICONS[i];
    return `<span class="diff diff-${Math.max(0, i)}">${mark ? `<span aria-hidden="true">${mark}</span>` : ''}${esc(d || '未定级')}</span>`;
  }
  function diffOptions(selected) {
    return (App.meta?.difficulties || []).map((d, i) =>
      `<option value="${esc(d)}" ${d === selected ? 'selected' : ''}>${DIFFICULTY_ICONS[i]} ${esc(d)}</option>`).join('');
  }
  function tagOptions(selected, excluded = []) {
    return (App.meta?.tag_groups || []).map((group) => {
      const options = group.tags.filter((tag) => !excluded.includes(tag)).map((tag) =>
        `<option value="${esc(tag)}" ${tag === selected ? 'selected' : ''}>${esc(tag)}</option>`).join('');
      return options ? `<optgroup label="${esc(group.name)}">${options}</optgroup>` : '';
    }).join('');
  }
  function timeBadge(n) {
    if (!n) return '<span class="muted small">—</span>';
    return `<span class="mono small">${n} ms</span>`;
  }

  const SUP = { '0': '⁰', '1': '¹', '2': '²', '3': '³', '4': '⁴', '5': '⁵', '6': '⁶', '7': '⁷', '8': '⁸', '9': '⁹', '+': '⁺', '-': '⁻', 'n': 'ⁿ', 'i': 'ⁱ', 'k': 'ᵏ' };
  const SUB = { '0': '₀', '1': '₁', '2': '₂', '3': '₃', '4': '₄', '5': '₅', '6': '₆', '7': '₇', '8': '₈', '9': '₉', 'n': 'ₙ', 'i': 'ᵢ', 'k': 'ₖ' };
  const MATH_MAP = {
    '\\le': '≤', '\\leq': '≤', '\\ge': '≥', '\\geq': '≥', '\\ne': '≠', '\\neq': '≠',
    '\\times': '×', '\\cdot': '·', '\\pm': '±', '\\infty': '∞', '\\sum': 'Σ', '\\bmod': 'mod',
    '\\lfloor': '⌊', '\\rfloor': '⌋', '\\lceil': '⌈', '\\rceil': '⌉', '\\to': '→',
    '\\approx': '≈', '\\dots': '…', '\\ldots': '…', '\\cdots': '…', '\\quad': ' ', '\\,': ' ',
    '\\in': '∈', '\\forall': '∀', '\\exists': '∃', '\\lt': '<', '\\gt': '>',
  };
  function prettyMath(text) {
    let x = text.replace(/\\[a-zA-Z]+/g, (m) => (MATH_MAP[m] !== undefined ? MATH_MAP[m] : m.slice(1)));
    x = x.replace(/\^\{([^{}]+)\}/g, (m, g) => g.split('').map((c) => SUP[c] || c).join(''));
    x = x.replace(/\^(-?[0-9nikm])/g, (m, g) => g.split('').map((c) => SUP[c] || c).join(''));
    x = x.replace(/_\{([^{}]+)\}/g, (m, g) => g.split('').map((c) => SUB[c] || c).join(''));
    x = x.replace(/_([0-9nikm])/g, (m, g) => SUB[g] || g);
    return x;
  }

  // ---------------------------------------------------------- Markdown
  function md(text) {
    if (!text) return '';
    let s = String(text).replace(/\r\n/g, '\n');
    const store = [];
    const hold = (html) => { store.push(html); return '@@B' + (store.length - 1) + '@@'; };

    s = s.replace(/```[^\n]*\n([\s\S]*?)```/g, (m, code) => hold('<pre><code>' + esc(code.replace(/\n$/, '')) + '</code></pre>'));
    s = s.replace(/!\[([^\]]*)\]\(([^)\s]+)\)/g, (m, alt, src) => hold('<img alt="' + esc(alt) + '" src="' + esc(src) + '" style="max-width:100%;border-radius:10px">'));
    s = esc(s);
    s = s.replace(/`([^`\n]+)`/g, (m, c) => hold('<code>' + c + '</code>'));
    s = s.replace(/\$([^$\n]+)\$/g, (m, inner) => '<span class="math">' + prettyMath(inner) + '</span>');
    s = s.replace(/\*\*([^*]+)\*\*/g, '<b>$1</b>');
    s = s.replace(/(^|[\s(（])\*([^*\n]+)\*/g, '$1<i>$2</i>');
    s = s.replace(/~~([^~]+)~~/g, '<s>$1</s>');
    s = s.replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g,
      '<a href="$2" target="_blank" rel="noopener">$1</a>');

    const lines = s.split('\n');
    const out = [];
    let ul = [], ol = [], para = [], quote = [];

    const flushPara = () => { if (para.length) { out.push('<p>' + para.join('<br>') + '</p>'); para = []; } };
    const flushList = () => {
      if (ul.length) { out.push('<ul>' + ul.map((x) => '<li>' + x + '</li>').join('') + '</ul>'); ul = []; }
      if (ol.length) { out.push('<ol>' + ol.map((x) => '<li>' + x + '</li>').join('') + '</ol>'); ol = []; }
    };
    const flushQuote = () => { if (quote.length) { out.push('<blockquote>' + quote.join('<br>') + '</blockquote>'); quote = []; } };
    const flushAll = () => { flushPara(); flushList(); flushQuote(); };

    for (const raw of lines) {
      const line = raw.replace(/\s+$/, '');
      let m;
      if (!line.trim()) { flushAll(); continue; }
      if ((m = line.match(/^(#{1,4})\s+(.*)$/))) {
        flushAll();
        const lv = m[1].length <= 2 ? 'h2' : (m[1].length === 3 ? 'h3' : 'h4');
        out.push('<' + lv + '>' + m[2] + '</' + lv + '>');
        continue;
      }
      if (/^(---|\*\*\*|___)$/.test(line.trim())) { flushAll(); out.push('<hr>'); continue; }
      if ((m = line.match(/^&gt;\s?(.*)$/))) { flushPara(); flushList(); quote.push(m[1]); continue; }
      if (quote.length && !(m = line.match(/^&gt;\s?(.*)$/))) { flushQuote(); }
      if ((m = line.match(/^\s*[-*+]\s+(.*)$/))) { flushPara(); flushQuote(); if (ol.length) flushList(); ul.push(m[1]); continue; }
      if ((m = line.match(/^\s*\d+[.、]\s+(.*)$/))) { flushPara(); flushQuote(); if (ul.length) flushList(); ol.push(m[1]); continue; }
      if (/^@@B\d+@@$/.test(line.trim())) { flushAll(); out.push(line.trim()); continue; }
      flushList();
      para.push(line);
    }
    flushAll();
    return out.join('\n').replace(/@@B(\d+)@@/g, (m, i) => (store[+i] || ''));
  }

  // ---------------------------------------------------------- 请求
  async function api(method, path, body) {
    const opt = { method, credentials: 'same-origin', headers: {} };
    if (body instanceof FormData) {
      opt.body = body;
    } else if (body !== undefined) {
      opt.headers['Content-Type'] = 'application/json';
      opt.body = JSON.stringify(body);
    }
    let res, data;
    try {
      res = await fetch(path, opt);
    } catch (e) {
      throw new Error('网络请求失败，请检查服务是否在运行');
    }
    try {
      data = await res.json();
    } catch (e) {
      if (res.status === 401) { App.setUser(null); throw new Error('登录状态已失效'); }
      throw new Error('服务器返回了无法解析的内容（' + res.status + '）');
    }
    if (!res.ok || !data.ok) {
      if (res.status === 401 && App.user) {
        App.setUser(null);
        if (App.route === '/') App.rerender();
        else if (App.route !== '/login' && App.route !== '/register') App.requireLogin();
      }
      throw new Error((data && data.error) || ('请求失败（' + res.status + '）'));
    }
    return data.data;
  }
  const get = (p) => api('GET', p);
  const post = (p, b) => api('POST', p, b || {});
  const put = (p, b) => api('PUT', p, b || {});
  const del = (p) => api('DELETE', p);

  // ---------------------------------------------------------- Toast / Modal
  function toast(msg, type) {
    const root = document.getElementById('toastRoot');
    const el = document.createElement('div');
    el.className = 'toast ' + (type || 'ok');
    el.innerHTML = `<span>${type === 'err' ? '⚠️' : '✓'}</span><span>${esc(msg)}</span>`;
    root.appendChild(el);
    setTimeout(() => {
      el.style.transition = 'opacity .2s, transform .2s';
      el.style.opacity = '0';
      el.style.transform = 'translateX(12px)';
      setTimeout(() => el.remove(), 220);
    }, type === 'err' ? 3600 : 2300);
  }

  function closeModal() {
    const root = document.getElementById('modalRoot');
    root.innerHTML = '';
    document.body.style.overflow = '';
  }

  function modal(opts) {
    const root = document.getElementById('modalRoot');
    const size = opts.size ? ' ' + opts.size : '';
    root.innerHTML = `
      <div class="modal-backdrop" data-backdrop="1">
        <div class="modal${size}" onclick="event.stopPropagation()">
          <div class="modal-head">
            <h3>${esc(opts.title || '')}</h3>
            <button class="icon-btn x" onclick="App.closeModal()" aria-label="关闭">✕</button>
          </div>
          <div class="modal-body">${opts.body || ''}</div>
          ${opts.footer === null ? '' : `<div class="modal-foot">${opts.footer || '<button class="btn" onclick="App.closeModal()">关闭</button>'}</div>`}
        </div>
      </div>`;
    document.body.style.overflow = 'hidden';
    const bd = root.querySelector('.modal-backdrop');
    bd.addEventListener('click', (e) => { if (e.target === bd) closeModal(); });
    if (opts.onMount) opts.onMount(root.querySelector('.modal'));
    return root.querySelector('.modal');
  }

  function confirmBox(message, opts) {
    opts = opts || {};
    return new Promise((resolve) => {
      modal({
        title: opts.title || '确认操作',
        size: 'sm',
        body: `<p style="margin:0;color:var(--text-2);font-size:13.5px;line-height:1.7">${message}</p>`,
        footer: `<button class="btn" id="cfNo">取消</button>
                 <button class="btn ${opts.danger ? 'btn-danger' : 'btn-primary'}" id="cfYes">${esc(opts.okText || '确定')}</button>`,
        onMount(el) {
          el.querySelector('#cfNo').onclick = () => { closeModal(); resolve(false); };
          el.querySelector('#cfYes').onclick = () => { closeModal(); resolve(true); };
        },
      });
    });
  }

  function promptBox(opts) {
    return new Promise((resolve) => {
      modal({
        title: opts.title || '请输入',
        size: 'sm',
        body: `<div class="field"><label class="label">${esc(opts.label || '')}</label>
          <input class="input" id="pmInput" placeholder="${esc(opts.placeholder || '')}" value="${esc(opts.value || '')}">
          ${opts.hint ? `<div class="hint">${esc(opts.hint)}</div>` : ''}</div>`,
        footer: `<button class="btn" id="pmNo">取消</button><button class="btn btn-primary" id="pmYes">确定</button>`,
        onMount(el) {
          const inp = el.querySelector('#pmInput');
          inp.focus(); inp.select();
          const done = (v) => { closeModal(); resolve(v); };
          el.querySelector('#pmNo').onclick = () => done(null);
          el.querySelector('#pmYes').onclick = () => done(inp.value.trim());
          inp.onkeydown = (e) => {
            if (e.key === 'Enter') done(inp.value.trim());
            if (e.key === 'Escape') done(null);
          };
        },
      });
    });
  }

  // ---------------------------------------------------------- 图标
  const ICONS = {
    home: '<path d="M4 10.6 12 4l8 6.6V20a1 1 0 0 1-1 1h-4v-6H9v6H5a1 1 0 0 1-1-1z"/>',
    list: '<path d="M9 6h11M9 12h11M9 18h11"/><circle cx="4.5" cy="6" r="1.2"/><circle cx="4.5" cy="12" r="1.2"/><circle cx="4.5" cy="18" r="1.2"/>',
    trophy: '<path d="M8 4h8v5a4 4 0 0 1-8 0z"/><path d="M8 6H5v1.5A3.5 3.5 0 0 0 8.5 11M16 6h3v1.5A3.5 3.5 0 0 1 15.5 11"/><path d="M12 13v4M9 20h6"/>',
    clip: '<path d="M9 4h6v2H9zM7.5 5H5v15h14V5h-2.5"/><path d="M9 11h6M9 15h4"/>',
    book: '<path d="M4.5 5A2 2 0 0 1 6.5 3H19v18H6.5a2 2 0 0 1-2-2z"/><path d="M8.5 7.5h7M8.5 11h5"/>',
    coin: '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5v9M9.6 10.2h4.2a1.6 1.6 0 0 1 0 3.2H10a1.6 1.6 0 0 0 0 3.2h4.4"/>',
    gift: '<path d="M4 9.5h16V12H4zM5.5 12v8h13v-8M12 9.5v10.5"/><path d="M12 9.5C10 9.5 8 8.6 8 6.6a2 2 0 0 1 4 0zM12 9.5c2 0 4-.9 4-2.9a2 2 0 0 0-4 0z"/>',
    user: '<circle cx="12" cy="8.5" r="3.6"/><path d="M4.8 20c.7-3.6 3.6-5.6 7.2-5.6s6.5 2 7.2 5.6"/>',
    shield: '<path d="M12 3.5 19 6v6c0 4.2-3 7.2-7 8.5-4-1.3-7-4.3-7-8.5V6z"/><path d="M9.2 12.2 11.3 14l3.6-3.8"/>',
    fire: '<path d="M12 3s5 4 5 9a5 5 0 0 1-10 0c0-2 1-3.4 1-3.4S9 11 10.5 11c1 0 1.3-1.2.8-3-.4-1.6-.3-3.6.7-5z"/>',
    search: '<circle cx="11" cy="11" r="6.5"/><path d="m16 16 4 4"/>',
    back: '<path d="M19 12H5m6-6-6 6 6 6"/>',
    clock: '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/>',
    code: '<path d="m9 8-4 4 4 4M15 8l4 4-4 4"/>',
    chart: '<path d="M4 20V4M4 20h16"/><path d="M8 16v-4M12 16V8M16 16v-6"/>',
    chat: '<path d="M20 14.5a2 2 0 0 1-2 2H9l-4 3.2v-3.2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h12a2 2 0 0 1 2 2z"/><path d="M8 8.5h8M8 12h5"/>',
    layers: '<path d="m12 3 9 5-9 5-9-5z"/><path d="m4.5 12 7.5 4.2 7.5-4.2M4.5 16.5 12 20.7l7.5-4.2"/>',
    scan: '<circle cx="10.5" cy="10.5" r="6"/><path d="m15 15 5 5"/><path d="M8 10.5h5M10.5 8v5"/>',
    sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M5 19l1.5-1.5m11-11L19 5"/>',
    moon: '<path d="M20 15a8.5 8.5 0 0 1-11-11A8.5 8.5 0 1 0 20 15Z"/>',
  };
  function icon(name, size) {
    return `<svg viewBox="0 0 24 24" width="${size || 18}" height="${size || 18}" fill="none"
      stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${ICONS[name] || ''}</svg>`;
  }

  function renderThemeToggle() {
    const dark = document.documentElement.dataset.theme === 'dark';
    document.querySelectorAll('[data-theme-toggle]').forEach((button) => {
      button.setAttribute('aria-pressed', String(dark));
      button.title = dark ? '切换到浅色模式' : '切换到深色模式';
      button.innerHTML = `<span aria-hidden="true">${icon(dark ? 'sun' : 'moon', 17)}</span>`;
    });
  }

  App.toggleTheme = function () {
    const theme = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
    document.documentElement.dataset.theme = theme;
    try { localStorage.setItem('oj_theme', theme); } catch { /* 当前页面仍可切换 */ }
    renderThemeToggle();
  };

  // ---------------------------------------------------------- 状态
  App.meta = null;
  App.user = null;
  App.query = {};
  App.route = '';

  App.esc = esc; App.md = md; App.api = api; App.get = get; App.post = post;
  App.put = put; App.del = del; App.toast = toast; App.modal = modal;
  App.copyText = async function (text) {
    try {
      if (navigator.clipboard && window.isSecureContext) {
        await navigator.clipboard.writeText(text);
      } else {
        const ta = document.createElement('textarea');
        ta.value = text;
        ta.style.position = 'fixed';
        ta.style.opacity = '0';
        document.body.appendChild(ta);
        ta.select();
        document.execCommand('copy');
        ta.remove();
      }
      toast('已复制到剪贴板');
    } catch (e) {
      toast('复制失败，请手动选择文本', 'err');
    }
  };
  App.copySel = function (sel) {
    const el = document.querySelector(sel);
    if (el) App.copyText(el.innerText);
  };

  App.closeModal = closeModal; App.confirm = confirmBox; App.prompt = promptBox;
  App.icon = icon; App.fmtTime = fmtTime; App.fmtDate = fmtDate; App.ago = ago;
  App.remain = remain; App.hms = hms;
  App.statusBadge = statusBadge; App.diffBadge = diffBadge; App.timeBadge = timeBadge;
  App.diffOptions = diffOptions; App.tagOptions = tagOptions;
  App.isAdmin = () => !!(App.user && App.user.role === 'admin');
  App.submissionPeriods = { '1h': '1 小时', '2h': '2 小时', '24h': '24 小时', '3days': '3 天', '7days': '7 天' };

  App.setUser = function (u) {
    App.user = u || null;
    App.renderTop();
    App.renderSide();
  };
  App.refreshMeta = async function () {
    App.meta = await get('/api/meta');
    document.title = App.meta.settings.site_name + ' · 在线评测';
    return App.meta;
  };
  App.refreshMe = async function () {
    if (!App.user) return null;
    try {
      const d = await get('/api/auth/me');
      App.user = d.user;
      App.meStats = d.stats;
      App.renderTop();
      App.renderSide();
      return d;
    } catch (e) { return null; }
  };

  // ---------------------------------------------------------- 外壳渲染
  App.renderTop = function () {
    const el = document.getElementById('topActions');
    if (!el) return;
    if (App.user) {
      el.innerHTML = `<a href="#/profile" class="top-account">${esc(App.user.display_name)}</a>`;
    } else {
      el.innerHTML = `
        <a class="btn btn-sm" href="#/login">登录</a>
        <a class="btn btn-sm btn-primary" href="#/register">注册</a>`;
    }
  };

  App.renderSide = function () {
    const nav = document.getElementById('nav');
    if (!nav) return;
    const admin = App.isAdmin();
    const items = [
      { h: '#/', t: '首页', i: 'home', key: 'home' },
      { sep: '编程' },
      { h: '#/assignments', t: '作业', i: 'clip', key: 'assignments' },
      { h: '#/contests', t: '竞赛', i: 'trophy', key: 'contests' },
      { h: '#/problems', t: '题库', i: 'list', key: 'problems' },
      { h: '#/resources', t: '资料', i: 'book', key: 'resources' },
      { h: '#/discuss', t: '讨论区', i: 'chat', key: 'discuss' },
      { sep: '我的' },
      { h: '#/profile', t: '个人中心', i: 'user', key: 'profile' },
      { h: '#/mall', t: '积分商城', i: 'gift', key: 'mall' },
    ];
    if (admin) items.push({ sep: '管理' }, { h: '#/admin', t: '管理后台', i: 'shield', key: 'admin' });

    const seg = (location.hash || '#/').replace(/^#\/?/, '').split('?')[0].split('/')[0] || 'home';
    const ALIAS = { problem: 'problems', submission: 'submissions', contest: 'contests', assignment: 'assignments' };
    const cur = ALIAS[seg] || seg;
    nav.innerHTML = items.map((it) => {
      if (it.sep) return `<div class="nav-group">${it.sep}</div>`;
      const active = it.key === cur || (it.key === 'home' && seg === 'home');
      return `<a class="nav-item${active ? ' active' : ''}" href="${it.h}" aria-label="${it.t}" title="${it.t}">${icon(it.i, 17)}<span>${it.t}</span></a>`;
    }).join('');

    const help = document.getElementById('sidebarHelp');
    help.classList.toggle('active', cur === 'help');
    if (cur === 'help') help.setAttribute('aria-current', 'page');
    else help.removeAttribute('aria-current');
  };

  App.toggleNav = function (force) {
    const sb = document.getElementById('sidebar');
    const sc = document.getElementById('scrim');
    const mobile = window.matchMedia('(max-width: 860px)').matches;
    const open = mobile && (force === undefined ? !sb.classList.contains('open') : force);
    sb.classList.toggle('open', open);
    sc.classList.toggle('show', open);
    sb.inert = mobile && !open;
    const expanded = mobile ? open : !document.body.classList.contains('sidebar-collapsed');
    const toggle = document.getElementById('sidebarToggle');
    const label = expanded ? '收起侧边栏' : '展开侧边栏';
    toggle.setAttribute('aria-expanded', String(expanded));
    toggle.setAttribute('aria-label', label);
    toggle.title = label;
    toggle.querySelector('span').textContent = label;
    const menu = document.getElementById('menuToggle');
    menu.setAttribute('aria-expanded', String(open));
    menu.setAttribute('aria-label', open ? '关闭侧边栏' : '打开侧边栏');
  };

  App.toggleSidebar = function () {
    if (window.matchMedia('(max-width: 860px)').matches) {
      const open = !document.getElementById('sidebar').classList.contains('open');
      App.toggleNav(open);
      (open ? document.querySelector('#nav a') : document.getElementById('menuToggle'))?.focus();
    } else {
      const collapsed = document.body.classList.toggle('sidebar-collapsed');
      if (!PROBLEM_PATH.test(parseHash().path)) {
        savedSidebarCollapsed = collapsed;
        try { localStorage.setItem('oj_sidebar_collapsed', Number(collapsed)); } catch { /* 可继续操作 */ }
      }
      App.toggleNav(false);
    }
  };
  window.matchMedia('(max-width: 860px)').addEventListener('change', () => App.toggleNav(false));

  App.setCrumb = function (parts) {
    document.getElementById('crumb').innerHTML =
      parts.map((p, i) => (i ? '<span class="sep">/</span>' : '') +
        (p.href ? `<a href="${p.href}" style="color:inherit">${esc(p.t)}</a>` : `<b>${esc(p.t)}</b>`)).join('');
  };

  // ---------------------------------------------------------- 路由
  const ROUTES = [
    [/^\/?$/, () => V.home()],
    [/^\/problems$/, () => V.problems()],
    [PROBLEM_PATH, (m) => V.problem(+m[1])],
    [/^\/discuss$/, () => V.discuss()],
    [/^\/discuss\/(\d+)$/, (m) => V.postDetail(+m[1])],
    [/^\/submissions$/, () => V.submissions()],
    [/^\/submission\/(\d+)$/, (m) => V.submission(+m[1])],
    [/^\/contests$/, () => V.contests()],
    [/^\/contest\/(\d+)$/, (m) => V.contest(+m[1])],
    [/^\/assignments$/, () => V.assignments()],
    [/^\/assignment\/(\d+)$/, (m) => V.assignment(+m[1])],
    [/^\/resources$/, () => V.resources()],
    [/^\/points$/, () => {
      const requested = App.query.tab;
      if (requested === 'redemptions' && App.isAdmin()) return App.go('#/mall?tab=redemptions', true);
      if (requested === 'log' && !App.isAdmin()) return App.go('#/mall?tab=log', true);
      return App.go('#/mall?tab=rank', true);
    }],
    [/^\/mall$/, () => V.mall()],
    [/^\/redemptions$/, () => App.go(App.isAdmin() ? '#/mall?tab=redemptions' : '#/profile', true)],
    [/^\/profile$/, () => V.profile()],
    [/^\/help$/, () => V.help()],
    [/^\/admin$/, () => V.admin()],
    [/^\/admin\/login-records$/, () => V.adLoginRecords()],
    [/^\/login$/, () => V.login()],
    [/^\/register$/, () => V.register()],
  ];

  function parseHash() {
    let h = location.hash || '#/';
    if (h.startsWith('#')) h = h.slice(1);
    const [path, qs] = h.split('?');
    const query = {};
    new URLSearchParams(qs || '').forEach((v, k) => { query[k] = v; });
    return { path: path || '/', query };
  }

  App.go = function (hash, replace) {
    if (replace) location.replace(hash);
    else location.hash = hash;
  };

  App.requireLogin = function () {
    if (App.user) return true;
    const back = encodeURIComponent(location.hash || '#/');
    App.go('#/login?next=' + back, true);
    return false;
  };

  let renderToken = 0;
  const pageMain = document.querySelector('.main');

  App.preserveTabScroll = function () {
    const offset = window.scrollY;
    pageMain.style.minHeight = offset > 0 ? `${document.documentElement.clientHeight + offset}px` : '';
  };
  window.addEventListener('scroll', () => {
    if (window.scrollY === 0) pageMain.style.minHeight = '';
  }, { passive: true });

  async function renderRoute() {
    const { path, query } = parseHash();
    const isProblem = PROBLEM_PATH.test(path);
    const sameTabbedPage = path === App.route && ['/mall', '/admin', '/help'].includes(path);
    if (path !== App.route) {
      document.body.classList.toggle('sidebar-collapsed', isProblem || savedSidebarCollapsed);
    }
    App.query = query;
    App.route = path;
    const view = document.getElementById('view');
    const token = ++renderToken;

    document.body.classList.toggle('auth-mode', path === '/login' || path === '/register');
    document.body.classList.toggle('problem-mode', isProblem && Boolean(App.user));
    App.toggleNav(false);
    if (sameTabbedPage) App.preserveTabScroll();
    else {
      pageMain.style.minHeight = '';
      window.scrollTo({ top: 0 });
    }
    if (path !== '/' && path !== '/login' && path !== '/register' && !App.user) {
      view.replaceChildren();
      App.requireLogin();
      return;
    }
    let matched = false;
    for (const [re, fn] of ROUTES) {
      const m = path.match(re);
      if (m) {
        matched = true;
        try {
          if (!sameTabbedPage) {
            view.innerHTML = '<div style="padding:70px 0;text-align:center;color:var(--muted)">加载中…</div>';
          }
          await fn(m);
        } catch (e) {
          if (token !== renderToken) return;
          view.innerHTML = `<div class="card"><div class="card-body">
            <div class="empty"><div class="ico">😵</div><b>页面加载失败</b>
            <p>${esc(e.message || e)}</p>
            <div style="margin-top:14px"><button class="btn" onclick="location.reload()">重新加载</button></div>
            </div></div></div>`;
        }
        break;
      }
    }
    if (!matched) {
      view.innerHTML = `<div class="card"><div class="card-body"><div class="empty">
        <div class="ico">🧭</div><b>页面不存在</b><p>检查一下地址，或者回到首页。</p>
        <div style="margin-top:14px"><a class="btn btn-primary" href="#/">回到首页</a></div></div></div></div>`;
      App.setCrumb([{ t: '404' }]);
    }
    if (token === renderToken) App.renderSide();
  }

  window.addEventListener('hashchange', renderRoute);

  // 倒计时
  setInterval(() => {
    document.querySelectorAll('[data-cd]').forEach((el) => {
      el.textContent = hms(el.getAttribute('data-cd'));
    });
    V.updateActivityTimers?.();
  }, 1000);

  // ---------------------------------------------------------- 启动
  App.boot = async function () {
    renderThemeToggle();
    try { savedSidebarCollapsed = localStorage.getItem('oj_sidebar_collapsed') === '1'; }
    catch { /* 使用默认布局 */ }
    document.body.classList.toggle('sidebar-collapsed', PROBLEM_PATH.test(parseHash().path) || savedSidebarCollapsed);
    try {
      await App.refreshMeta();
    } catch (e) {
      document.getElementById('view').innerHTML =
        `<div class="card"><div class="card-body"><div class="empty"><div class="ico">🔌</div>
         <b>无法连接到服务</b><p>${esc(e.message)}</p></div></div></div>`;
      return;
    }
    const s = App.meta.settings;
    document.getElementById('brandName').textContent = s.site_name;
    document.getElementById('brandSub').textContent = s.site_subtitle || 'Python 程序设计评测';
    document.getElementById('foot').textContent = s.footer_text || '';
    try {
      const d = await get('/api/auth/me');
      App.user = d.user;
      App.meStats = d.stats;
    } catch (e) { App.user = null; }
    App.renderTop();
    App.renderSide();
    await renderRoute();
  };

  App.rerender = renderRoute;
})();
