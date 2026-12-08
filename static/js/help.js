/* 使用说明 */
(function () {
  'use strict';
  const A = App;

  const studentTopics = [
    { id: 'start', label: '首页与账号', icon: 'home', href: '#/', action: '打开首页', sections: [
      { title: '登录后查看学习安排', image: 'student-home.png',
        caption: '首页的题库入口、正在进行、即将开始和公告', steps: [
          '使用教师分配的 UID 和密码登录。仍未补录 UID 的旧账号可暂用原登录标识，补录后用新 UID 和原密码。',
          '教师开放注册时，填写分配的 UID、真实姓名和至少 6 位的密码。昵称和邮箱可选。如果站点要求审核，等待教师通过后再登录。',
          '在首页查看下发给你所在班级或全体学生的作业、已报名且正在进行的竞赛，以及未来 24 小时内的安排。启用首页显示的公告在右侧，窄屏时在下方。',
          '侧栏「编程」分组包含作业、竞赛、题库、资料和讨论区。「我的」分组包含个人中心和积分商城。',
        ] },
      { title: '修改个人资料和密码', image: 'student-profile.png',
        caption: '① 只读 UID　② 只读真实姓名　③ 可修改的昵称', steps: [
          '打开侧栏「个人中心」或点击右上角的昵称。在「账号设置」查看只读的 UID 和真实姓名，修改昵称等资料后点击「保存资料」。',
          '点击「修改密码」，输入原密码和新密码，再确认一次新密码。右上角的主题按钮可切换浅色和深色模式。',
        ] },
    ] },
    { id: 'problems', label: '题库与答题', icon: 'list', href: '#/problems', action: '打开题库', sections: [
      { title: '按题号、难度或标签找题', image: 'problem-library.png',
        caption: '题库的搜索框、难度筛选和分组标签', steps: [
          '在题库输入题号或标题，也可以组合难度、标签筛选。列表底部可逐页翻看、输入页码跳转，或点击「首页」「尾页」直达当前筛选结果的两端。',
          '点击题目标题。题面始终在左侧，编辑器始终在右侧。导航侧栏会自动收起，可单独展开。',
        ] },
      { title: '在 IDE 中编写 Python 代码', image: 'problem-ide.png',
        caption: '① 题面　② 代码编辑器　③ 提交评测　④ 运行样例测评', steps: [
          '在左栏阅读题目描述、输入输出格式和样例，在右栏编写代码。两栏可独立滚动。',
          '点击「运行样例测评」试跑右栏代码，每组公开样例旁会显示判定和失败提示。试跑只生成当前页面的临时结果，提交记录、草稿和积分不受影响。',
          '程序用标准输入读取数据，将答案写到标准输出。完成后点击「提交评测」，或在编辑器中按 Ctrl + Enter。',
        ] },
      { title: '完成代码填空', image: 'fill-in-ide.png',
        caption: '① 可编辑的填空　② 恢复起始代码　③ 提交评测', steps: [
          '在填空框中填写一行表达式，按 ↑ 或 ↓ 可切换到上一空或下一空。输入框会随答案加宽，较长的内容可以横向滚动查看。遇到自由编辑区时，按题目要求编写多行代码。',
          '需要重来时点击「恢复起始代码」。按空计分接受答案文件中的写法，也能识别冗余空格、括号及可确定等价的有限整数运算。单行填空出现半角或全角分号时判为 VOID（违规）。',
        ] },
    ] },
    { id: 'grading', label: '评测与讨论', icon: 'chat', href: '#/submissions', action: '打开评测记录', sections: [
      { title: '看懂评测结果', image: 'grading-result.png',
        caption: '① 判定与总分　② 分项判定及得分　③ 源代码', steps: [
          '提交后等候队列评测。可以在「评测记录」切换「我的」，或在「个人中心 → 我的提交」查看自己的记录。',
          '点开记录查看总分、各测试点或各空得分和源代码。所有计分项通过才判 AC。分值为 0 的项也要通过。',
          'WA 表示答案错误，CE 表示语法错误。TLE、MLE、RE 分别表示超时、超内存和运行错误。VOID 表示单行填空违规。',
        ] },
      { title: '查看题解和参与讨论', steps: [
        '评测判定为 AC 后，可以在题目页打开题解和讨论。通用问题可在侧栏「讨论区」发帖。',
      ] },
    ] },
    { id: 'assignments', label: '作业', icon: 'clip', href: '#/assignments', action: '打开作业', sections: [
      { title: '从作业入口提交', image: 'student-assignment.webp',
        caption: '作业详情示意　① 已完成题数／总题数　② 时间进度条　③ 去做题', steps: [
          '从首页或「作业」打开教师下发的作业。列表和详情用 x/n 显示已完成题数和总题数。详情的标题卡顶部是时间进度条，同一卡片还展示作业说明。作业进行中，进度条随剩余时间递减，截止时归零。',
          '用作业里的「去做题」打开题目并提交。完成后回到作业详情核对进度。系统在截止前确认所需题目全部通过时发放奖励。',
          '在作业卡片或详情点击「评测记录」，查看从这份作业入口提交的记录。在题目页或评测记录页点击顶部的「返回作业」即可回到原作业。学生端「完成情况」以昵称显示学生身份。',
        ] },
    ] },
    { id: 'contests', label: '竞赛', icon: 'trophy', href: '#/contests', action: '打开竞赛', sections: [
      { title: '报名、提交与查看排名', image: 'student-contest.webp',
        caption: '① 报名参赛　② 题目列表与实时排名', steps: [
          '打开竞赛，在标题卡顶部查看时间进度条，卡片内还有竞赛说明。点击「报名参赛」。如有报名密码，填写教师提供的密码。',
          '比赛开始后从「题目列表」进入赛题，并在比赛结束前提交。「实时排名」中，ACM 按通过题数和罚时排名，IOI 累加每题最高分，OI 累加每题最后一次有效评测的得分。仍在等待或评测中的提交以及违规提交不计入排名。',
          '公开竞赛开始后，在竞赛卡片或详情点击「评测记录」，查看通过本场竞赛提交的记录。题目页和评测记录页顶部都有「返回竞赛」。',
        ] },
    ] },
    { id: 'resources', label: '学习资料', icon: 'book', href: '#/resources', action: '打开资料', sections: [
      { title: '查找讲义、课件和练习包', image: 'student-resources.webp',
        caption: '① 资料分类　② 标题搜索　③ 下载或打开资料', steps: [
          '打开「资料」，按分类筛选或输入关键词搜索。',
          '找到所需资料后，点击「下载文件」保存附件，或点击「打开链接」查看资料。',
        ] },
    ] },
    { id: 'points', label: '积分商城', icon: 'coin', href: '#/mall', action: '打开积分商城', sections: [
      { title: '查看积分来源与余额', image: 'student-points.webp', caption: '积分明细中的余额、累计获得、累计消耗和流水', steps: [
          '从侧栏「我的」进入「积分商城」。点击「积分明细」查看积分余额及变动，点击「积分排行」可查看排名。积分来自题目首通过、按时完成作业和竞赛通过奖励，每场竞赛的通过奖励最多领一次。',
          '在商城商品页选商品，确认所需积分和库存，点击「兑换」。提交时扣分，驳回时系统自动退分。可在商城下方或「个人中心 → 我的兑换」查看处理结果。',
        ] },
    ] },
  ];

  const adminTopics = [
    { id: 'users', label: '用户与班级', icon: 'layers', href: '#/admin?tab=users', action: '打开用户管理', sections: [
      { title: '批量导入学生', image: 'import-students.png',
        caption: '① 下载模板　② 选择文件　③ 新账号状态　④ 开始导入', steps: [
          '进入「管理后台 → 用户」，点击「批量导入学生」并下载 Excel 模板。四列依次为 UID、姓名、密码、昵称。新账号的密码至少 6 位，昵称可选。留空时由姓名和 UID 生成 12 位字母数字昵称。',
          'UID 推荐用两位年级、两位班级、两位学号组成，例如七年级三班五号为 070305。模板已把 UID 和密码列设为文本，可保留前导零。学生换班时沿用原 UID。',
          '上传不超过 8 MB 的 Excel（.xlsx）或 CSV，一次最多 1000 行。选择新账号状态并开始导入。UID 和姓名都匹配时跳过，姓名冲突会在结果中报告。旧账号可在「全部用户」中点击所在行的「操作 → 补录 UID」。',
        ] },
      { title: '建班和管理成员', image: 'import-class.png',
        caption: '① 班级名称　② 选择名单　③ 开始导入', steps: [
          '在「管理后台 → 班级」点击「导入班级」，输入班级名称并上传同一套学生名单。UID 和姓名匹配的已有账号直接加入，密码可留空。新账号须填写密码，创建后自动加入。已有同名班级时追加新成员。',
          '也可点击「新建班级」，再通过「成员管理」搜索并勾选学生。回到「用户」后可按班级筛选。',
        ] },
      { title: '处理单个账号', image: 'admin-user-actions.png',
        caption: '① 当前选中的账号　② 该账号可用的操作', steps: [
          '在「全部用户」找到账号，点击该行的「操作」。可用操作随角色和账号状态变化，例如调积分、重置密码、补录 UID、封禁或解封。',
          '需要处理多个学生时勾选名单，再使用批量操作栏。注册申请在「待审核注册申请」中处理。',
        ] },
    ] },
    { id: 'import', label: '题目与测试数据', icon: 'list', href: '#/problems', action: '打开题库', sections: [
      { title: '选择题型和导入方式', image: 'import-problems.png',
        caption: '单题和批量导入入口、题型选项、样板链接与文件选择', steps: [
          '在题库上方点击「导入题目」，选择单题或批量导入。单题可分开上传 Markdown 和 ZIP/RAR 数据包，也可以上传一个 ZIP/RAR 整包。页面可下载对应题型的模板。',
          '测试点数据包根目录放 UTF-8 的 main.py 与成对的 .in、.out。标程通过题面样例和全部测试点后才能保存测试数据。',
          '按空计分的填空题在根目录放 1.txt、2.txt 等，每行一种可接受答案。批量导入时，题面和对应数据包放在同一目录，文件名主体相同。',
        ] },
      { title: '配置每个测试点或填空的分值', image: 'problem-points.png',
        caption: '① 分项分值输入　② 当前满分　③ 指定总分与平均分配', steps: [
          '在题库点击题目所在行的「编辑」，到表单底部找到「分项分值」。每项填写零或正整数，满分等于各项之和。导入后默认把 100 分尽量均分。',
          '可填写「指定总分」后点「平均分配」，再编辑个别分值。点击「恢复 100 分均分」可以回到默认配分。',
          '点击题库上方的「管理标签」可维护标签及分类。',
      ] },
      { title: '导入前离线验题', steps: [
        '解压完整的 ProblemInspector Windows 发行包，双击 ProblemInspector.exe。选取题面和配套数据包，或直接选取单题整包、批量包。',
        '点击「开始检查」，从列表打开详情或复制报告。测试点计分的题目会用包内 main.py 验证样例和测试点。按空计分的题目会检查代码模板和编号答案。',
      ] },
    ] },
    { id: 'teaching', label: '布置作业和竞赛', icon: 'trophy', href: '#/assignments', action: '打开作业', sections: [
      { title: '按班布置作业', image: 'assign-homework.png',
        caption: '作业起止时间、班级和题目搜索、题目顺序及保存按钮', steps: [
          '在「作业」点击「布置作业」，填写说明、开始和截止时间以及完成奖励。',
          '搜索选择下发班级和题目。可以从「最近常用」选择，也可以用拖动或箭头调整题序。作业卡片上可编辑、删除和导出成绩。',
        ] },
      { title: '查看班级完成情况', image: 'admin-assignment-progress.png',
        caption: '① UID、昵称、姓名　② 完成题数和每题通过情况', steps: [
          '在作业详情找到「完成情况」。教师可以核对下发范围内的学生、已完成题数和逐题通过状态。学生只看到昵称及完成情况。',
          '查看从这份作业提交的记录时，点「评测记录」。需要留档时，在作业卡片点「导出成绩」。',
        ] },
      { title: '创建竞赛', image: 'create-contest.png',
        caption: '① 赛制与计分规则　② 起止时间　③ 报名密码　④ 题目顺序　⑤ 保存', steps: [
          '在「竞赛」创建比赛，选择 ACM、IOI 或 OI。赛制选择下方显示对应计分规则。设置精确到分钟的起止时间，并按需填写报名密码。',
          '搜索并选择题目，按比赛顺序排序后保存。赛中可在详情查看实时排名。竞赛卡片上可编辑、删除或导出排名。',
        ] },
    ] },
    { id: 'redemptions', label: '商城管理与学生兑换', icon: 'gift', href: '#/mall?tab=redemptions', action: '打开学生兑换', sections: [
      { title: '查看学生积分排行', image: 'admin-rank.png',
        caption: '① 积分排行标签　② 教师可见的学生姓名及积分', steps: [
          '从侧栏进入「积分商城」，切换到「积分排行」。教师端显示学生姓名，学生端展示昵称。管理员账号不参与排名。',
        ] },
      { title: '处理兑换申请', image: 'admin-redemption.png',
        caption: '兑换详情中的学生、商品、积分、状态、时间和备注', steps: [
          '在「积分商城」切换到「学生兑换」，或从后台概览点击「待处理兑换」直达申请列表。',
          '点击「查看」可以核对申请人、商品、数量、积分、状态、时间和备注。点击「受理」，交付后点击「标记已领取」。若无法交付，点击「驳回退分」并填写原因。',
        ] },
      { title: '维护商城商品与积分规则', image: 'admin-rewards.webp',
        caption: '积分规则中的五档题目奖励、竞赛通过奖励和作业默认奖励', steps: [
          '从侧栏进入「积分商城」，默认打开商城商品页。点击「添加商品」或在现有商品旁点击「编辑」，可设置名称、积分价格、库存及是否在学生端显示，库存设为 -1 时不限量。',
          '管理员可在「积分商城」打开「积分规则」，设置五档首通过积分、竞赛通过奖励和新作业的默认完成奖励。填 0 可停发指定奖励。',
      ] },
    ] },
    { id: 'settings', label: '后台设置与成绩', icon: 'shield', href: '#/admin?tab=settings', action: '打开后台设置', sections: [
      { title: '查看后台概览', image: 'admin-overview.png',
        caption: '① 后台栏目　② 近期评测、时间筛选与最近提交　③ 待处理兑换', steps: [
          '「管理后台」的栏目包括概览、用户、班级、代码查重和设置。题库、竞赛、作业和资料的管理入口在各自页面。',
          '「概览」的「近期评测状态分布」可选最近 1 小时、2 小时、24 小时、3 天或 7 天，默认 24 小时。点「最近提交」可打开同一时间范围内的评测记录。',
        ] },
      { title: '站点设置和登录保护', image: 'admin-settings.png',
        caption: '① 评测进程数　② 评测解释器　③ 登录保护　④ 登录记录', steps: [
          '在「管理后台 → 设置」左侧的「站点设置」可管理站点和注册，并调整评测进程数与评测解释器。',
          '在设置页右上方的「登录保护」可调整锁定条件并解锁账号或 IP。点击「查看登录记录」进入独立的登录记录页面。',
        ] },
      { title: '导出成绩和复核提交', image: 'plagiarism-review.png',
        caption: '代码查重的题目、阈值、开始查重和打开对比', steps: [
          '在「管理后台 → 用户」或「作业」「竞赛」的对应卡片点击导出按钮。需要复核代码时，可以在「评测记录」打开某次提交，或在后台「代码查重」查看相似结果。',
          '在「代码查重」保存默认查重阈值。执行一次具体的查重前，也可单独调整该次的相似度阈值。',
          '在「资料」上传文件或收藏链接，单个文件最大 200 MB。资料卡片显示下载次数，管理员可点「删除」移除过期资料。',
        ] },
      { title: '发布与管理公告', image: 'announcement-visibility.png',
        caption: '发布公告时分别设置 ① 在首页显示　② 置顶', steps: [
          '在「管理后台 → 概览」发布公告，填写标题及 Markdown 内容。可以分别勾选「在首页显示」和「置顶」。',
          '「在首页显示」默认勾选。已发布公告可在概览中的公告列表点「从首页隐藏」或「在首页显示」。置顶只影响可见公告的顺序。',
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
    if (isAdmin) groups.push({ title: '教师使用', topics: adminTopics });
    const active = groups.flatMap((group) => group.topics).find((topic) => topic.id === A.query.topic) || studentTopics[0];
    const view = document.getElementById('view');
    if (!view.querySelector('.help-layout')) {
      A.setCrumb([{ t: '使用说明' }]);
      view.innerHTML = `
      <div class="page-head"><h1>使用说明</h1></div>
      <div class="help-layout">
        <nav class="card help-nav" aria-label="说明栏目">
          ${groups.map(({ title, topics }) => `<div class="help-nav-group">
            <h2>${title}</h2>
            <div class="help-topics">${topics.map((topic) => `<a href="#/help?topic=${topic.id}" class="help-topic"
              data-topic="${topic.id}">${A.icon(topic.icon, 16)}<span>${topic.label}</span></a>`).join('')}</div>
          </div>`).join('')}
        </nav>
        <article class="card help-article" aria-labelledby="help-title">
          <header class="card-head">
            <h2 id="help-title" tabindex="-1"></h2>
            <a class="btn btn-sm right"></a>
          </header>
          <div class="card-body"></div>
        </article>
      </div>`;
    }
    const article = view.querySelector('.help-article');
    if (article.dataset.topic === active.id) return;
    view.querySelectorAll('.help-topic').forEach((link) => {
      if (link.dataset.topic === active.id) link.setAttribute('aria-current', 'page');
      else link.removeAttribute('aria-current');
    });
    const heading = article.querySelector('#help-title');
    const action = article.querySelector('.card-head a');
    heading.textContent = active.label;
    action.href = active.href;
    action.textContent = active.action;
    article.querySelector('.card-body').innerHTML = active.sections.map(renderSection).join('');
    article.dataset.topic = active.id;
    if (A.query.topic) heading.focus({ preventScroll: true });
  };
})();
