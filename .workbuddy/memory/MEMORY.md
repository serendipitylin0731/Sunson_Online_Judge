# Donkey OJ — 项目长期记忆

> 本目录是「星火 OJ（Python 局域网在线评测平台）」的**唯一指定工作区**（2026-11-26 起）。
> 所有代码改动、文档更新都在这里进行；旧位置 `C:\Users\...\WorkBuddy\2026-11-26-11-34-17\oj` 已删除。

## 硬约束（不要破坏）

1. **Flask 可选、标准库兜底**：`app.py` 里只有一个 `dispatch(method, target, headers, body) -> Resp` 核心，Flask 和 `http.server` 两条通道都调它；装了 Flask 就走 Werkzeug 多线程，没装自动回退。**新增接口只写进 `api.ROUTES`，不要碰这两条通道。**
2. **不要引重依赖**：本机 pip 默认源不通（代理 502），只能用阿里云镜像 + `--proxy ""`；路由、会话、multipart、XLSX 读写都是手写的，别为了小事引入框架。
3. **前端无框架无 CDN**：`static/` 是纯手写 hash 路由 SPA，双击即用、纯离线。
4. **`data/` 是真实教学数据**（用户 admin 与 test1~test4 的账号、提交、积分）。调试请建临时账号并在结束后清理，**不要清空数据库**；写清理 SQL 时不要用 `id > MAX(id)-N` 这类范围删除，曾经误删过 admin 的积分流水。
5. 路径全部基于 `__file__` 解析（`BASE_DIR`），整个文件夹可随意搬移。

## 环境（2026-11-26 定案）

| 用途 | 解释器 | 备注 |
|---|---|---|
| 服务 + 评测 | `D:\05_envs\anaconda3\python.exe`（conda base，3.10） | 已装 flask 3.1.3 / numpy / pandas / matplotlib / scipy / openpyxl / requests / bs4 / docx / pptx / sympy / jieba / pytest |
| 父目录 `.venv` | `02_备课核心文件py\.venv`（3.12.0a7 **alpha**） | **不可用**：C 扩展报 `unknown slot ID 3`，VSCode 里选它会导致 import 全崩 |

- VSCode 该工作区配的是 conda 环境管理器（`.vscode/settings.json`），实际用的就是 base，所以「接入这个环境」= 用 Anaconda base。
- 装包命令：`python.exe -m pip install 包名 -i https://mirrors.aliyun.com/pypi/simple/ --trusted-host mirrors.aliyun.com --proxy ""`（不加 `--proxy ""` 会被 502 代理挡）。
- 后台「设置 → 评测解释器」可随时换解释器（`judge_python` 设置项，留空=跟随服务），改完即时生效，无需重启。
- `启动OJ.bat` 顺序：项目自带 `.venv` → Anaconda 固定/常见路径 → `PATH`。故意不含父目录那个坏的 `.venv`。

## 架构速查

| 文件 | 职责 | 行数级 |
|---|---|---|
| `app.py` | 双后端（Flask / 标准库）+ `dispatch()` 核心 + 静态文件 + 启动横幅 | ~380 |
| `api.py` | 全部 REST 接口 + 权限校验 + 业务规则 | ~1700 |
| `judge.py` | 评测：独立子进程、超时强杀、逐测试点比对、输出规范化 | ~200 |
| `db.py` | 建表、默认设置、演示数据、`award_points`、`hash_password` | ~600 |
| `xlsx.py` | 纯标准库 XLSX 生成/解析（模板与批量导入用） | ~350 |
| `static/js/core.js` | 路由、`A.get/post`、Markdown、图标、Modal/Toast | |
| `static/js/views.js` / `views2.js` | 前台视图 / 后台视图 | |

## 关键坑（踩过的）

- `protocol_version = 'HTTP/1.1'` → 每个响应必须自己写 `Content-Length`，否则浏览器挂住。
- `db.hash_password` 是 PBKDF2 12 万轮 ≈ 47ms。**批量建号必须按密码缓存 hash**，否则 1000 人要 90 秒。
- 学生代码用启动服务的那个解释器执行 → `pip install` 过什么库学生就能 import 什么（matplotlib 需 `use('Agg')`）。
- 无头 Chrome 的最小视口是 512px，测不了更窄的移动端；截窄屏要用真实窗口宽度 + `--force-device-scale-factor=1`。
- `.bat` 必须 CRLF + UTF-8，否则中文标题乱码。

## 现有功能（已实现）

题库（7 级难度/标签/搜索/通过率）、竞赛（ACM 罚时 + IOI 总分、密码报名、实时排名、赛前隐藏他人代码）、作业（截止时间、完成奖励、管理员完成矩阵、逾期不计分）、资料（上传 ≤200MB / 外链）、积分（首杀按难度 5~60、流水、排行、等级）、积分商城（兑换 → 受理/驳回自动退分）、管理后台（概览/题目/用户/竞赛/作业/资料/商城/兑换/设置 9 页）、**Excel/CSV 批量导入学生**（模板下载 + 表头别名识别 + 行号级报错）。

## 题库内容（2026-11-26 扩容）

- **105 题 / 625 个测试点**：5 道演示题 + 100 道经典题，P6 起。难度：入门 24 / 普及- 26 / 普及提高- 22 / 普及+提高 16 / 提高省选- 9 / 省选 3；25 个预设标签全覆盖。
- 题面自写，`source` 只标「参考：洛谷 Pxxxx」这类出处，**不是原文照搬**；数据全部自造。
- 生产脚本 `tools/seed_classic_problems.py`：默认只校验（生成 + 对拍 + 报告），`--write` 写库，`--verify` 把标程当学生代码跑一遍评测。题目定义在 `tools/seed_classic/`，一题一个 `P(gen/solve/brute)`。
- 加题规矩：`gen` 造 5 组 + 样例 = 6 个测试点；`solve` 必须自包含（别依赖模块级私有函数，包装后会 RE）；`brute` 数据太大时返回 `None` 跳过对拍；写库前 100 题必须全 AC。

## 运行

```
双击 启动OJ.bat            # 端口 8000，自动开浏览器
# 等价于：
"D:\05_envs\anaconda3\python.exe" app.py 8000
```
管理员 `admin`（初始密码 admin123，用户已改过，不知道就别重置）。

## 版本管理

- 2026-11-26 已 `git init -b main`，首次提交 16 个文件；仓库身份仅本地：`user.name=Donkey` / `user.email=donkey@local`（未设全局）。
- `.gitignore`：`data/`、`__pycache__/`、`*.py[cod]`、`*.log`、`.venv/`、编辑器目录。**`data/` 是学生真实数据，故意不入库**，备份只能复制目录。
- `.gitattributes`：仓库内统一 LF，`*.bat` 检出为 CRLF（批处理不能变 LF）。
- 改动后习惯：`git add -A && git commit -m "..."`。
