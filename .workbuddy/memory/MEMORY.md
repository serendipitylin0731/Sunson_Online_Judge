# Donkey OJ — 项目长期记忆

> 本目录是「星火 OJ（Python 局域网在线评测平台）」的**唯一指定工作区**（2026-11-26 起）。
> 所有代码改动、文档更新都在这里进行；旧位置 `C:\Users\...\WorkBuddy\2026-11-26-11-34-17\oj` 已删除。

## 硬约束（不要破坏）

1. **零依赖**：只用 Python 标准库（`http.server` / `sqlite3` / `zipfile` / `subprocess`）。本机 pip 无外网，装不了 Flask/openpyxl 到运行解释器里，所以路由、会话、multipart、XLSX 读写都是手写的。新增功能请沿用。
2. **前端无框架无 CDN**：`static/` 是纯手写 hash 路由 SPA，双击即用、纯离线。
3. **`data/` 是真实教学数据**（用户 admin 与 test1~test4 的账号、提交、积分）。调试请建临时账号并在结束后清理，**不要清空数据库**。
4. 路径全部基于 `__file__` 解析（`BASE_DIR`），整个文件夹可随意搬移。

## 架构速查

| 文件 | 职责 | 行数级 |
|---|---|---|
| `app.py` | ThreadingHTTPServer、路由分发、会话 Cookie、静态文件、multipart 解析、启动横幅 | ~300 |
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
