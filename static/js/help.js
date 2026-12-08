/* 使用说明 */
(function () {
  'use strict';
  const A = App;

  const studentTopics = [
    { id: 'start', label: '首页与账号', icon: 'home', href: '#/', action: '打开首页', sections: [
      { title: '登录后查看学习安排', image: 'student-home.png',
        caption: '首页的题库入口、正在进行、即将开始和公告', steps: [
          '用老师发放的账号登录。如果站点开放注册，也可以自行申请账号。',
          '在首页查看本班作业、已报名且正在进行的竞赛，以及未来 24 小时内的安排。右侧或下方会显示站点公告。',
        ] },
      { title: '修改个人资料和密码', steps: [
        '打开侧栏「个人中心」或点击右上角的昵称。进入「账号设置」可以查看只读的 UID 和真实姓名，保存昵称等个人资料。点击「修改密码」会打开单独的窗口。',
        '教师导入并锁定的姓名由教师管理。右上角的主题按钮可切换浅色和深色模式。',
      ] },
    ] },
    { id: 'problems', label: '题库与答题', icon: 'list', href: '#/problems', action: '打开题库', sections: [
      { title: '按题号、难度或标签找题', image: 'problem-library.png',
        caption: '题库的搜索框、难度筛选和分组标签', steps: [
          '在题库输入题号或标题，也可以组合难度、标签筛选。列表底部可以翻页或输入页码跳转。',
          '点击题目标题。进入题目后，题面和编辑器会打开，侧栏会自动收起。',
        ] },
      { title: '在 IDE 中编写 Python 代码', image: 'problem-ide.png',
        caption: '题面、代码编辑器、提交评测和打开 IDE 的位置', steps: [
          '阅读题目描述、输入输出格式和样例，在代码区输入程序。需要重新展开编辑区域时，点击「打开 IDE」。',
          '完成后点击「提交评测」。程序用标准输入读取数据，将答案写到标准输出。',
        ] },
      { title: '完成代码填空', image: 'fill-in-ide.png',
        caption: '填空题的可编辑区域、恢复起始代码和提交按钮', steps: [
          '在标记为填空的区域填写一行表达式。遇到自由编辑区时，按题目要求编写多行代码。',
          '需要重来时点击「恢复起始代码」。提交后按该题设定的测试点或填空答案计分。',
        ] },
    ] },
    { id: 'grading', label: '评测与讨论', icon: 'chat', href: '#/submissions', action: '打开评测记录', sections: [
      { title: '看懂评测结果', image: 'grading-result.png',
        caption: '评测详情中的总体判定、各测试点结果和源代码', steps: [
          '提交后等候队列评测。可以在「评测记录」切换「我的」，或在「个人中心 → 我的提交」查看自己的记录。',
          'AC 表示通过，WA 表示输出与答案不符，CE 表示语法错误。TLE、MLE、RE 分别表示超时、超内存和运行错误。点击记录查看具体测试点。',
        ] },
      { title: '查看题解和参与讨论', steps: [
        '该题拿到满分后，可以在题目页打开题解和讨论。通用问题可在侧栏「讨论区」发帖。',
      ] },
    ] },
    { id: 'assignments', label: '作业', icon: 'clip', href: '#/assignments', action: '打开作业', sections: [
      { title: '从作业入口提交', image: 'student-assignment.webp',
        caption: '① 下发对象和截止时间　② 完成进度　③ 去做题', steps: [
          '从首页或「作业」打开教师下发的作业。左上角的 x/n 表示已完成题数和总题数，进度条显示剩余时间。',
          '用作业里的「去做题」打开题目并提交。完成后回到作业详情核对进度。系统在截止前确认所需题目全部通过时发放奖励。',
        ] },
    ] },
    { id: 'contests', label: '竞赛', icon: 'trophy', href: '#/contests', action: '打开竞赛', sections: [
      { title: '报名、提交与查看排名', image: 'student-contest.webp',
        caption: '① 报名参赛　② 题目列表与实时排名', steps: [
          '打开竞赛后点击「报名参赛」。如有报名密码，填写教师提供的密码。',
          '比赛开始后从「题目列表」进入赛题，并在比赛结束前提交。点击「实时排名」查看结果。ACM 按通过题数和罚时排序，IOI 按各题最高分的总和排序。',
        ] },
    ] },
    { id: 'resources', label: '学习资料', icon: 'book', href: '#/resources', action: '打开资料', sections: [
      { title: '查找讲义、课件和练习包', image: 'student-resources.webp',
        caption: '① 资料分类　② 标题搜索　③ 下载或打开资料', steps: [
          '打开「资料」，按分类筛选或输入关键词搜索。',
          '找到所需资料后，点击「下载文件」保存附件，或点击「打开链接」查看资料。',
        ] },
    ] },
    { id: 'points', label: '积分与商城', icon: 'coin', href: '#/points', action: '查看积分', sections: [
      { title: '查看积分来源与余额', image: 'student-points.webp',
        caption: '① 积分余额　② 积分明细和排行榜　③ 积分商城入口', steps: [
          '在「积分与排行」查看余额和积分明细。题目首通过、按时完成作业和竞赛通过奖励按教师设置发放。',
          '打开「积分商城」，在商品卡片发起兑换。在「个人中心 → 我的兑换」查看处理进度，驳回时系统会自动退分。',
        ] },
    ] },
  ];

  const adminTopics = [
    { id: 'users', label: '用户与班级', icon: 'layers', href: '#/admin?tab=users', action: '打开用户管理', sections: [
      { title: '批量导入学生', image: 'import-students.png',
        caption: '学生导入模板、文件、处理方式和导入按钮', steps: [
          '进入「管理后台 → 用户」，点击「批量导入学生」并下载模板。四列依次为 UID、姓名、密码、昵称。学生使用 UID 登录，昵称留空时自动生成。',
          'UID 推荐六位数字，按两位年级、两位班级、两位学号填写。例如七年级三班五号为 070305。',
          '上传表格，选择新账号状态并开始导入。UID 和姓名都匹配时跳过，UID 已存在但姓名不同会报告冲突。旧账号可在用户列表点击「补录 UID」。',
        ] },
      { title: '建班和管理成员', steps: [
        '在「班级 → 导入班级」填写班级名称，上传同一套学生名单。UID 和姓名匹配的账号直接加入，新账号创建后加入。',
        '在「班级」添加班级，点击「管理成员」搜索学生并勾选保存。回到「用户」后可按班级筛选。',
      ] },
    ] },
    { id: 'import', label: '题目与测试数据', icon: 'list', href: '#/problems', action: '打开题库', sections: [
      { title: '选择题型和导入方式', image: 'import-problems.png',
        caption: '单题和批量导入入口、题型选项、样板链接与文件选择', steps: [
          '在题库上方点击「导入题目」。单题可分开上传 Markdown 和 ZIP/RAR 数据包，也可以上传一个 ZIP/RAR 整包。可先下载对应题型的模板。',
          '测试点数据包根目录放 UTF-8 的 main.py 与成对的 .in、.out。标程通过题面样例和全部测试点后才能保存测试数据。',
          '按空计分的填空题在根目录放 1.txt、2.txt 等，每行一种可接受答案。批量导入时，题面和对应数据包放在同一目录，文件名主体相同。',
        ] },
      { title: '维护题库和标签', steps: [
        '题库列表每行提供「编辑」和「删除」。在编辑页可修改题面、补充测试数据和调整可见性。点击题库上方的「管理标签」维护标签及分类。',
      ] },
    ] },
    { id: 'teaching', label: '布置作业和竞赛', icon: 'trophy', href: '#/assignments', action: '打开作业', sections: [
      { title: '按班布置作业', image: 'assign-homework.png',
        caption: '作业起止时间、班级和题目搜索、题目顺序及保存按钮', steps: [
          '在「作业」点击「布置作业」，填写说明、开始和截止时间以及完成奖励。',
          '搜索选择下发班级和题目。可以从「最近常用」选择，也可以用拖动或箭头调整题序。打开作业详情可查看完成情况，作业卡片上可编辑、删除和导出成绩。',
        ] },
      { title: '创建竞赛', image: 'create-contest.png',
        caption: '竞赛赛制、起止时间、报名密码、题目顺序和保存按钮', steps: [
          '在「竞赛」创建比赛，选择 ACM 或 IOI，填写起止时间和可选的报名密码。',
          '搜索并选择题目，按比赛顺序排序后保存。赛中可在详情查看实时排名。竞赛卡片上可编辑、删除或导出排名。',
        ] },
    ] },
    { id: 'settings', label: '积分、成绩与设置', icon: 'shield', href: '#/admin?tab=settings', action: '打开后台设置', sections: [
      { title: '修改事件积分和评测设置', image: 'admin-rewards.webp',
        caption: '① 按题目难度设置积分　② 竞赛与作业奖励　③ 保存设置', steps: [
          '在「设置 → 积分与评测」修改五档首通过积分、竞赛通过奖励和新作业的默认完成奖励。填 0 可停发指定奖励。',
          '在同一区域可调整并行评测数、Python 解释器和默认查重阈值。修改后点击「保存积分与评测设置」。',
        ] },
      { title: '导出成绩和复核提交', image: 'plagiarism-review.png',
        caption: '代码查重的题目、阈值、开始查重和打开对比', steps: [
          '在「管理后台 → 用户」或「作业」「竞赛」的对应卡片点击导出按钮。需要复核代码时，可以在「评测记录」打开某次提交，或在后台「代码查重」查看相似结果。',
          '在后台「设置」管理站点、登录与公告，在「资料」上传、收藏和删除教学资料。进入侧栏「积分商城」维护商品，在「学生积分与兑换 → 学生兑换」查看并处理申请。',
        ] },
      ],
    },
  ];

  function renderSection(section) {
    const img = section.image ? '/help/' + section.image : '';
    return `<section class="help-section">
      <h3>${A.esc(section.title)}</h3>
      <ol>${section.steps.map((step) => `<li>${A.esc(step)}</li>`).join('')}</ol>
      ${img ? `<figure>
        <a href="${img}" target="_blank" rel="noopener" aria-label="查看大图 ${A.esc(section.caption)}">
          <img src="${img}" alt="${A.esc(section.caption)}" loading="lazy">
        </a>
        <figcaption>${A.esc(section.caption)}</figcaption>
      </figure>` : ''}
    </section>`;
  }

  window.V.help = function () {
    const isAdmin = A.isAdmin();
    const groups = [{ title: '学习使用', topics: isAdmin ? studentTopics.filter((topic) => topic.id !== 'points') : studentTopics }];
    if (isAdmin) groups.push({ title: '后台管理', topics: adminTopics });
    const active = groups.flatMap((group) => group.topics).find((topic) => topic.id === A.query.topic) || studentTopics[0];
    A.setCrumb([{ t: '使用说明' }]);
    document.getElementById('view').innerHTML = `
      <div class="page-head"><h1>使用说明</h1></div>
      <div class="help-layout">
        <nav class="card help-nav" aria-label="说明栏目">
          ${groups.map(({ title, topics }) => `<div class="help-nav-group">
            <h2>${title}</h2>
            <div class="help-topics">${topics.map((topic) => `<a href="#/help?topic=${topic.id}" class="help-topic"
              ${topic === active ? 'aria-current="page"' : ''}>${A.icon(topic.icon, 16)}<span>${topic.label}</span></a>`).join('')}</div>
          </div>`).join('')}
        </nav>
        <article class="card help-article" aria-labelledby="help-title">
          <header class="card-head">
            <h2 id="help-title" tabindex="-1">${A.esc(active.label)}</h2>
            <a class="btn btn-sm right" href="${active.href}">${active.action}</a>
          </header>
          <div class="card-body">${active.sections.map(renderSection).join('')}</div>
        </article>
      </div>`;
    if (A.query.topic) document.getElementById('help-title').focus({ preventScroll: true });
  };
})();
