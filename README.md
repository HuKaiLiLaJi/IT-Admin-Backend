# 内部 IT 行政工单业务后端

这是从旧企微机器人试验目录中独立出来的新工作目录，位于 `D:/IT-Admin-Backend`。后端为 Python + FastAPI + SQLite，前端网页端为 Vue 3 + TDesign，移动端（`/m/`，手机访问 `/` 时自动跳转）为 Vue 3 + Vant 4，源码都在 `frontend/`，构建产物在 `app/static/`。已完成首版人工工单闭环（建单、分派接单、改派、处理记录、结果确认、撤销、评价与统计），以及附件、IAM 人员资料、四档紧急度与 SLA、导出、老系统复刻界面、提单人指定工程师、工程师转交与管理者分派、企业微信网页登录（按工号关联 IAM）、企业微信消息通知与超期自动关单、移动端页面。当前数据库为 schema v13，启动时自动迁移已有数据库。最新状态见 [快速恢复](docs/quick-resume.md)。

## 腾讯云个人测试环境

本轮腾讯云部署统一标记为 **个人测试环境**，用于功能试玩和工单流程演练。公网地址任何人都能打开，但须用企业微信扫码登录（或使用单独发放的调试账号）才能操作工单；预置测试账号已于 2026-12-11 关闭，访客不能再选择测试身份。相关部署、启动、数据库和验证记录均按测试用途记载。正式运行平台、身份接入和生产验收安排另行确定。

个人测试版已部署，使用独立 SQLite 测试库。实际进度与证据见 [快速恢复](docs/quick-resume.md) 的个人云端测试记录。

个人测试环境开启了企业微信登录和 IAM 人员资料（经公网 ESB 入口查询，服务器无法访问 IAM 内网地址）。企业微信首次登录按工号关联 IAM 资料，IAM 不可用时只用企微身份建号。工号直调接口 `/api/test/v1` 已与测试账号同日关闭，调用返回 404，接口说明见[工单AI接口对接说明](docs/工单AI接口对接说明.md)。

### 访问云端测试版

公网入口为 [个人测试工作台](https://tibaen.solaxpower.com/)（域名 HTTPS，证书为 Let's Encrypt，certbot 自动续期；域名的 HTTP 请求 308 跳转到 HTTPS），原 IP 入口 http://101.43.60.219/ 继续可用。使用企业微信扫码登录，IP 入口不能扫码。Nginx 通过公网 80／443 端口转发到服务器本机的测试应用。当前访问范围为任何人。

原有 [SSH 转发入口](http://127.0.0.1:18000/) 也可使用。该入口通过当前电脑的 SSH 通道连接腾讯云。电脑重启或通道断开后，可在 PowerShell 执行以下命令重新连接，保留该窗口，按 Ctrl+C 关闭通道。

```powershell
$key = Join-Path ([Environment]::GetFolderPath('Desktop')) 'txy_pri.pem'
ssh -i $key -N -T -L 127.0.0.1:18000:127.0.0.1:8000 -o ExitOnForwardFailure=yes -o ServerAliveInterval=30 -o ServerAliveCountMax=3 ubuntu@101.43.60.219
```

服务器上的测试服务为 `it-admin-backend-test.service`，已启用开机启动和失败重启，监听 `127.0.0.1:8000`。项目目录为 `/opt/it-admin-backend`，解释器为 `.venv/bin/python`，数据库通过 `IT_ADMIN_DATABASE` 指向 `/opt/it-admin-backend/data/cloud-test.sqlite3`。

测试库保留预置测试账号（不能登录）和若干验收工单。到期自动评价由服务内的后台任务每分钟执行，需要时也可在服务器项目目录手动执行以下命令。

```bash
IT_ADMIN_DATABASE=/opt/it-admin-backend/data/cloud-test.sqlite3 .venv/bin/python -m app.evaluations
```

## IAM 人员资料接入

本地测试可直接双击 `启动服务.cmd`，启动器自动读取 `private/IAM系统授权信息工单系统.md`，并默认启用员工工号免密测试模式。本地未配置企业微信时登录页显示账号表单，输入工号即可进入。首次登录按工号查询 IAM，并建立提交人账号，姓名、部门、邮箱和 Base 地自动带入。测试模式按输入工号选择员工身份。

手动启动时，在项目目录的 PowerShell 窗口显式设置配置及测试模式。密钥由后端读取，授权文件已加入 Git 忽略规则。

```powershell
$env:IT_ADMIN_IAM_CONFIG = 'D:\IT-Admin-Backend\private\IAM系统授权信息工单系统.md'
$env:IT_ADMIN_IAM_PASSWORDLESS = '1'
.\.venv\Scripts\python.exe -m app.iam lookup --username 010591
.\.venv\Scripts\python.exe -m uvicorn app.main:create_app --factory --host 127.0.0.1 --port 8000
```

也可使用本地命令提前导入人员。该命令仍可设置12～256字符的本地密码，供关闭员工免密测试模式后使用。已有 IAM 人员再次导入会刷新资料，并保留原密码、角色和启停状态。新人员初始授予提交人角色。

```powershell
.\.venv\Scripts\python.exe -m app.iam import-user --username 010591 --database 'D:\IT-Admin-Backend\data\backend.sqlite3'
.\启动服务.cmd
```

“更新本人资料”可重新查询人员信息。也可用 `--qywx-id` 代替 `--username` 查询或导入，企微原始人员标识按原值匹配。直接使用 Uvicorn 时员工免密默认关闭，设置 `IT_ADMIN_IAM_PASSWORDLESS=1` 可开启；一键入口允许通过预先设置该变量为 `0` 关闭。

资料缓存在业务库，登录时超过一小时按需刷新。IAM 查询失败时显示提示并继续使用已保存资料，查无匹配不会自动停用账号。已有工单的部门、邮箱和地点保留建单时的数据。正式企微身份和机器人服务认证按后续接入推进。

IAM 接口地址从授权文件读取，保留 HTTPS 证书校验，单次请求超时8秒。本地使用内网地址直连，云端使用公网 ESB 入口，运行服务器须能访问所配置的地址。

## 企业微信登录

配置文件为 JSON，通过 `IT_ADMIN_WECOM_CONFIG` 指定，未设置时不启用。文件含应用凭证，只放在运行服务器上，不进入仓库。

```json
{"corp_id": "<企业ID>", "agent_id": "<应用AgentId>", "secret": "<应用Secret>", "base_url": "https://tibaen.solaxpower.com"}
```

`base_url` 必须与企业微信后台的可信域名、扫码登录回调域名一致，回调地址为 `<base_url>/api/v1/auth/wecom/callback`。服务器出口 IP 必须在该应用的企业可信 IP 中。首次登录优先使用 IAM 资料，IAM 不可用时仅用企业微信身份新建提交人账号，详见 [前端接口文档](docs/前端接口文档.md) 2.6。

### AI 自动分派与企业微信通知

服务进程内置后台任务（每5秒一轮），负责 AI 自动分派、企业微信消息发送、待确认超期提醒与自动关闭（提交解决方案满5天）、到期自动好评。设置 `IT_ADMIN_BACKGROUND_JOBS=0` 可关闭。企业微信消息复用上面的应用配置，未配置时消息标记为未发送。

AI 自动分派按 OpenAI 兼容的 `chat/completions` 格式调用模型，配置文件为 JSON，通过 `IT_ADMIN_AI_DISPATCH_CONFIG` 指定，未设置时未指定工程师的工单直接通知管理者人工分派。调用会把工单标题、描述、运维系统、Base地和候选工程师姓名发给该模型服务。

```json
{"base_url": "https://<模型服务>/v1", "api_key": "<密钥>", "model": "<模型名>", "timeout_seconds": 20}
```

预置测试账号可免密登录，默认停用；设置 `IT_ADMIN_TEST_ACCOUNTS=1` 才启用。一键本地启动默认启用，可预先设为 `0` 关闭。云端未设置该变量，测试入口为关闭状态。

## 本地启动

本地工作区已增加附件上传、建单绑定、原工单追加与鉴权下载，使用schema v6及新增python-multipart依赖。已有环境更新后执行下方依赖安装命令，启动应用时自动迁移。每次最多5个附件，单文件10 MiB。接口和验证范围见[附件开发契约](docs/development.md#2026-11-11-附件适配)。附件已纳入个人云端测试版本。

首次克隆项目后，在项目目录用 PowerShell 创建虚拟环境、安装依赖并初始化测试数据（当前开发使用 Python 3.14）：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m app.seed
.\.venv\Scripts\python.exe -m app.seed --sync-form-options
```

Git 仓库不包含本地虚拟环境、数据库、日志或 `.env` 配置。

页面有两个入口：网页端 `frontend/index.html`（TDesign）和移动端 `frontend/m/index.html`（Vant，源码在 `frontend/src/mobile/`），共用 `frontend/src/` 下的接口与会话模块。构建产物已提交到 `app/static/`，仅运行服务不需要 Node.js。修改页面后重新构建（两个入口一起构建）：

```powershell
cd frontend
npm install
npm run build
```
已有数据库无需重新复制到仓库。

紧急度有最紧急、高、中、低四档，默认中。SLA按24×7累计，接单响应／解决期限分别为15分钟／4小时、1小时／8小时、8小时／24小时、24小时／72小时。修改 `app/sla-policy.json` 并重启服务后，新单采用新时限，已有单使用建单时保存的时限。提交处理结果暂停解决计时，员工确认未解决后继续累计。详情页可刷新查看SLA，接口契约见 [调用说明](docs/工单接口调用说明.md)。

表单 Base 地已采用老系统观察到的13项地点。初始化后，运行 `.\.venv\Scripts\python.exe -m app.seed --sync-form-options` 可将27个运维系统导入当前测试库，全部归入测试 IT 组，并停用原来的两个测试分类。既有工单保留分类引用。指定独立测试库时追加 `--database 数据库路径`。重复同步保留已有系统配置。

在资源管理器中双击根目录的 `启动服务.cmd`，服务就绪后会自动打开服务台。保留启动窗口，按 Ctrl+C 停止服务。重复启动遇到端口占用会显示提示。入口使用项目现有虚拟环境，数据库沿用 `IT_ADMIN_DATABASE` 或默认库，窗口会显示实际路径。

也可在 PowerShell 中手动启动。

```powershell
Set-Location D:\IT-Admin-Backend
.\.venv\Scripts\python.exe -m app.seed
.\.venv\Scripts\python.exe -m app.seed --sync-form-options
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

打开 [服务台界面](http://127.0.0.1:8000/)，或使用 [接口文档](http://127.0.0.1:8000/docs)。初始化命令用于创建本地测试数据，重复执行会保留已有账号设置。本阶段使用已知测试密码和本机 HTTP，运行范围为本机测试。退出服务使用 Ctrl+C。

测试阶段在登录页的“选择测试账号登录”下拉框中选择账号即可免密码登录；服务配置了企业微信时登录页只显示扫码，账号表单在 `/#/login?account=1`。列表仅显示已初始化且启用的测试账号，停用账号会被拒绝。接口调用 `POST /api/v1/auth/login` 时提交 username 即可取得测试账号会话，角色和处理组范围从数据库读取。

| 用户名 | 演练用途 |
| --- | --- |
| submitter、submitter_other | 两名独立提交人，查看本人工单 |
| handler、handler_backup | 测试 IT 组处理人及备用处理人 |
| engineer_a、engineer_b、engineer_c | 测试 IT 组占位工程师（正式名单到位前供 AI 分派选择） |
| handler_other | 测试行政组处理人 |
| supervisor | 测试 IT 组管理者：人工分派、改派、评价统计、导出 |
| supervisor_admin | 测试行政组管理者 |
| config_admin | 配置管理员测试身份，当前可使用提交人界面 |

先用 submitter 选择“测试办公系统”建单（可直接指定工程师；未指定时由 AI 自动分派，未配置 AI 时由 supervisor 人工分派），由 handler 接单、提交处理结果，最后用 submitter 确认并评价。可在不同浏览器标签分别登录，令牌保存在页面内存中，刷新后重新登录。处理后按“刷新工作台”读取其他账号的最新动作。新报障按“开始新会话”，终态详情可按“关联此单再次报障”。同会话重试返回原单。收到版本冲突后核对自动刷新的详情，再重新填写并提交动作。

详细接口、账号权限及验证记录见 [开发说明](docs/development.md)。

服务运行时由后台任务每分钟执行到期自动好评，也可用以下命令手动执行，可重复调用。

```powershell
.\.venv\Scripts\python.exe -m app.evaluations
```

## 从哪里开始

你先阅读 [后端业务范围与决策说明](docs/后端业务范围与决策说明.md)，了解职责、原 PRD 问题及优先决定事项。

其他执行对话先读 [项目规则](AGENTS.md) 和 [快速恢复](docs/quick-resume.md)，再按需读 [后端业务执行交接](docs/后端业务执行交接.md)。新对话应以本目录作为工作目录，不继续在旧目录开发。

| 文档 | 用途 |
| --- | --- |
| [快速恢复](docs/quick-resume.md) | 当前状态、授权与下一步 |
| [需求说明](docs/requirements.md) | 已确认业务原则与待决边界 |
| [决策记录](docs/decisions.md) | 用户确认与候选方案的状态 |
| [开发状态](docs/development.md) | 按日期倒序的实现与验证记录 |
| [前端接口文档](docs/前端接口文档.md) | `/api/v1` 完整接口参考 |
| [工单接口调用说明](docs/工单接口调用说明.md) | 以登录身份调用 `/api/v1` 的接入要点 |
| [工单AI接口对接说明](docs/工单AI接口对接说明.md) | 机器人按工号直调的测试接口 `/api/test/v1` |
| [生产上线差距评估](docs/生产上线差距评估.md) | 正式上线前的差距与需公司决定的事项 |
| [架构设计](docs/architecture.md) | 开工前的模块化单体候选方案，开头注明已实现与仍为候选的部分 |
| [老工单系统正式观察记录](docs/老工单系统正式观察记录.md) | 老系统的只读观察事实 |
| [历史工单参考价值与候选方向](docs/历史工单参考价值与候选方向.md) | 历史工单抽样发现与候选用途 |
| [归档](docs/归档/README.md) | 已完成或被取代的文档 |
| [参考 PRD](docs/references/内部IT行政工单系统PRD_v1.1.docx) | 原文参考，不是无冲突的冻结需求 |

## 文档来源

2026-11-05 从 `D:/PRD` 复制两份业务文档及该目录保留的 PRD 副本；两份文档的恢复说明已适配新目录。新建本目录的规则、需求、决策和恢复入口，不搬入旧原型架构与运行历史。

旧目录本次未修改。机器人代码、查看器、依赖、凭证、数据库、原始回调及清理工具均未迁入。历史细节只有实际需要时才定向查阅旧目录，不默认整目录扫描。

## 工号测试 API

测试联调使用 `/api/test/v1`，每次请求在URL查询参数中传 `employee_no`，例如 `/api/test/v1/tickets?employee_no=010591`。首次使用通过IAM确认并保存人员，之后复用保存资料。工单读取和操作固定为该工号本人提交的范围。参数、响应和完整流程见 [工单AI接口对接说明](docs/工单AI接口对接说明.md)。

一键本地启动默认设置 `IT_ADMIN_TEST_EMPLOYEE_API=1`。手动Uvicorn启动时设置该变量即可开启，设为0关闭。IAM连接配置沿用 `IT_ADMIN_IAM_CONFIG`，已有人员映射可直接使用。该模式直接信任传入工号，用于测试联调。
