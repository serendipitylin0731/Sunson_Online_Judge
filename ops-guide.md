# 机房运维指南

部署、师生操作和题目格式见 [README](README.md)，图文手册可在根目录打开 [PDF](user-guide.pdf)。教师端验题工具的打包与报告见 [ProblemInspector](ProblemInspector/README.md)。

## 局域网诊断

日常用 `start.bat` 启动，首次配置机房网络或换端口时用 `setup-lan.bat`。学生访问地址保存在 `data/lan-access.txt`。`127.0.0.1` 是教师电脑的本机地址，学生应使用其中的局域网 IPv4 地址。

在项目根目录运行下列命令。

~~~powershell
python tools/lan_setup.py --port 8080
python tools/lan_setup.py --port 8080 --save
~~~

| 参数 | 用途 |
| --- | --- |
| `--apply` | 为指定端口配置允许本地子网访问的防火墙入站规则，需要管理员权限。 |
| `--remove-rule` | 移除脚本为指定端口配置的入站规则。 |
| `--fix-network` | 将符合条件的公用网络设为专用，需要管理员权限。 |
| `--save` | 刷新 `data/lan-access.txt`。 |
| `--open` | 打开浏览器访问地址。 |

学生电脑访问失败时，先核对教师电脑的局域网 IP、端口及服务是否正在运行，再检查学生与教师电脑之间的路由和防火墙。`169.254.x.x` 常见于没有获取到 DHCP 地址时。

## 评测排查

- 服务启动时会显示当前 HTTP 框架、服务解释器和评测解释器。在「管理后台 → 设置」左侧的「站点设置」可设置评测进程数和评测解释器，解释器留空时跟随服务。需要为学生安装第三方库时，用评测解释器执行 `-m pip install 包名`。
- 测试点计分时，评测器为每份提交创建临时目录，逐点运行 Python 子进程。输出比较忽略行尾空白和结尾的空行。Windows 使用 Job Object 限制进程组内存，Linux 对进程设置虚拟地址空间限额。解释器与导入的库也占用限额。
- 默认同时评测两份提交。检查队列时可从提交详情区分等待与评测中，重启会恢复未完成的提交。需要重跑已有记录时，管理员可在提交详情点击「重新评测」。
- 在后台「概览」选择近期评测状态分布的时段后，点击「最近提交」可查看同一范围的评测记录。定位单个作业或竞赛时，可从相应卡片或详情进入「评测记录」，列表会限定到该活动的关联提交。
- 查看报告时，先检查首个失败测试点和错误提示，再核对输入输出约定、耗时和内存。题目额定时限与内存可从题库列表或题目详情进入编辑。

## 题库维护

`tools/seed_classic_problems.py` 管理附带的经典题单。题目定义在 `tools/seed_classic/`，其中 `gen()` 生成输入，`solve()` 计算期望输出，`brute()` 可用于对拍。

~~~powershell
python tools/seed_classic_problems.py
python tools/seed_classic_problems.py --verify
python tools/seed_classic_problems.py --write
~~~

第一条生成和校验样例、数据。第二条额外用评测器跑标程。这两条都只验证本地内容。第三条在校验通过后将题目写入数据库，已有同名题目会跳过。要缩小范围可添加 `--only "题目关键词"`，端到端评测并行数可用 `--jobs` 调整。

## 登录保护

管理员可在「管理后台 → 设置」右上方的「登录保护」查看被锁定的登录标识或 IP，调节失败次数和锁定时长。点击「查看登录记录」进入独立的记录页面。机房学生共用出口 IP 时，需结合班级规模设置 IP 阈值。在服务器的项目根目录运行下列命令可查询与解锁。

~~~powershell
python tools/login_guard.py --list
python tools/login_guard.py --unlock admin
python tools/login_guard.py --unlock 070305
python tools/login_guard.py --unlock-ip 192.168.1.23
~~~

已经分配 UID 的学生用 UID 解锁。例如七年级三班五号的 UID 为 `070305` 时，必须保留开头的 `0`。管理员和未补录 UID 的旧学生账号使用当前的登录标识。

登录保护还可用 `--off` 暂停、`--on` 恢复。`--clear` 会清空失败登录记录，适合管理员确认需要统一解锁时使用。

## 公告显示

在「管理后台 → 概览」发布公告时，「在首页显示」默认勾选。取消勾选后，公告保留在概览的公告列表。「置顶」控制首页的展示顺序。对已发布的公告，可点击「从首页隐藏」或「在首页显示」切换。

## 数据库、备份与迁移

| 路径 | 内容 |
| --- | --- |
| `data/oj.db` | SQLite 数据库，保存账号、题目、作业、竞赛、提交、积分等。 |
| `data/uploads/` | 管理员上传的资料附件。 |
| `data/backup/` | SQLite 数据库快照。服务启动时按 24 小时间隔自动备份，最多保留 7 份。 |
| `data/lan-access.txt` | 本机和局域网访问地址。 |

| 主要数据表 | 用途 |
| --- | --- |
| `users` | 唯一的学生 UID、兼容旧账号的登录标识、密码哈希、昵称、真实姓名、姓名锁定标记、角色、账号状态和积分余额。 |
| `classes`、`class_members` | 班级与成员关系，学生可加入多个班级。 |
| `problems`、`testcases`、`submissions` | 题目、测试点和提交记录。 |
| `points_log`、`mall_items`、`redemptions` | 学生积分流水、商城商品，以及兑换申请的状态、备注和处理时间。 |
| `announcements` | 公告正文、置顶状态和首页显示状态。 |

~~~powershell
python db.py
python db.py --backup
python db.py --vacuum
python db.py --init
~~~

- `python db.py` 检查数据库完整性、表行数和积分余额等一致性指标。
- `--backup` 可立即创建数据库快照。迁移到另一台电脑时，先停止服务，再复制项目和整个 `data/`，这样附件也会一起迁移。
- `--vacuum` 用于大量删除数据后回收 SQLite 空间。需要补齐表结构时可用 `--init`，服务启动也会执行初始化。
- 升级后首次启动时会自动补齐表结构。未分配 UID 的旧学生账号可继续使用原登录标识。教师在「管理后台 → 用户」点击「补录 UID」后，学生用新 UID 和原密码登录，原有班级关系和提交记录仍归该账号。用名单导入班级时，系统按 UID 和姓名核对已有账号并追加成员。
