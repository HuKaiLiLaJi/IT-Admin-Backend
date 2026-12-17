# 开发与验证状态

## 2026-12-17 工单中心与运维中心分工（N59）

本地完成，未提交，未部署云端。schema 不变（v13）。

- 后端：工单列表和详情的 `scope` 增加 `handling`，即 `visible` 去掉“本人提交”这一条，只含分派给本人和本人管理授权组的工单；没有处理人或管理者身份时返回空列表。默认值和其他取值不变。
- 前端：TicketList.vue 增加必填的 scope 属性，工单中心传 `mine`，运维中心传 `handling`，列表和左侧计数都按它查询。“待我处理”在工单中心查待确认的单，在运维中心查 `todo` 加未解决状态。没有提交人身份的账号在工单中心显示空列表，不请求接口。HomeView.vue 增加“运维中心”卡片，去掉 `/tickets?view=todo`。
- 验证：test_tickets 新增 1 项，全量 140 项通过（Linux 临时 venv，Python 3.13）；之后只改了首页卡片文案并重建前端，重跑 test_interface 3 项通过。无头 Chrome 用提交人、处理人、主管账号实测首页卡片、两边列表与计数、“待我处理”和从运维中心打开详情，均符合预期，页面无脚本错误。

## 2026-12-15 登录后统一进首页（N58）

本地完成；2026-12-15 经用户同意发布个人云端测试环境（见本节末），用户公网验收六项全部通过，已提交并推送 ed962bb。只改前端，接口和 schema 不变（v13）。

- router.js：`/` 和登录后的默认页统一为 `/home`，删除按身份分流的 landing；工程师误开仅管理者可用的统计、导出页时仍退回 `/workspace`。LoginCard 去掉已无差别的 landing 参数。
- HomeView.vue：主区域增加“工单中心”卡片，工程师和管理者打开 `/tickets?view=todo`，其他人打开 `/tickets`。TicketCenterView.vue 识别 `view=todo`，默认选中“待我处理”。
- 验证：全量 139 项通过（Linux 临时 venv，Python 3.13）。无头 Chrome 用提交人、处理人、主管账号实测默认页、卡片、列表范围、工单操作按钮、刷新留在原页、通知链接直达、手机端首页，均通过，控制台无错误。
- 发布（2026-12-15）：
  - 发布前云端 app 目录 38 个文件与 9545f54 逐文件哈希一致。只替换 app/static 中有变化的文件，服务不重启，数据库不变。备份在 /opt/it-admin-backend/backups/release-n58-20261215162942/static.tgz（旧 app/static）。
  - 第一次发布因打包清单出错，包内缺页面文件，脚本在复制时失败并自动恢复旧版本，核对与 9545f54 一致后重新发布成功。
  - 发布后 app/static 与本地构建逐文件哈希一致；服务器本机经 Nginx 取 17 个资源（压缩与不压缩）全部一致；服务日志无错误；公网 health、手机跳转、二维码参数接口正常。开发环境连云端不稳定，公网页面由用户验收。

## 2026-12-15 登录页仿制（N57）

本地完成；2026-12-15 按用户要求发布个人云端测试环境（见本节末），未提交。schema 不变（v13）。

- 后端：
  - 新增 `GET /api/v1/auth/wecom/panel[?ui=m]`，返回内嵌二维码的参数（redirect_type=callback、panel_size=small）和有效秒数，同时写与 `start` 相同的 state Cookie。浏览器已有格式正确的 state 时沿用，多个标签页打开登录页互不作废。未配置企业微信时返回 404。
  - 页面 CSP 增加 `frame-src https://login.work.weixin.qq.com`，其他来源的 iframe 仍被拦截。
  - 回调、票据兑换和账号关联不变。
- 前端：
  - 新增 frontend/src/components/LoginCard.vue，两端 LoginView 只传入提示方式和默认落地页，原来两份重复的登录逻辑合并。
  - 扫码成功后由页面带 code 和 state 打开原回调地址。二维码在 state 到期前 1 分钟自动更新。
  - 新依赖 @wecom/jssdk 2.4.4，单独分包，只在显示二维码时加载。背景图由 705 KB 压缩为 112 KB。
- 测试：test_wecom 新增内嵌二维码 1 项，test_interface 增加 CSP 检查；Linux 临时 venv（Python 3.13）全量 139 项通过。
- 浏览器实测（无头 Chromium，企业微信页面和接口均为本地模拟）：网页端 1922×1055 与 1366×768、移动端 375×812 与 320×568 的扫码登录、回到原页面、登录被拒后返回、账号入口、企业微信内静默登录和退出后按钮均通过，控制台无错误。卡片与二维码的位置尺寸和采集值一致。
- 真实企业微信二维码的显示和扫码只能在 base_url 对应的域名上验证，结果见本节末。
- 已知限制：通过 IP 地址打开时不能扫码登录（state Cookie 和回调都绑定域名），与改动前相同。

2026-12-15 发布个人云端测试环境（用户要求“开始部署”）：
- 发布前核对：云端 app 目录 34 个文件、README 和三份接口说明与 15254e2 逐文件一致。
- 发布：只上传有变化的文件，脚本在服务器后台运行，健康检查不通过时自动恢复旧版本。备份在 /opt/it-admin-backend/backups/release-n57-20261215150420（数据库在线备份、旧 app 目录、README 和接口说明）。
- 发布后检查：schema 13、工单 10 张、账号 17 个不变，完整性和外键检查通过；服务日志无错误；服务器本机经 Nginx 取 20 个静态资源全部与文件一致；公网二维码参数接口、手机跳转正常。
- 从开发环境用浏览器打开公网登录页时连接被关闭（ERR_CONNECTION_CLOSED），没有看到真实二维码。
- 用户随后按清单自测（浏览器扫码、手机企业微信内自动登录、退出后的按钮、调试账号入口），反馈没问题。用户网络下访问正常，上一条更可能是开发环境的网络问题。

## 2026-12-14 移动端页面（N56）

本地完成；2026-12-15 按用户要求发布个人云端测试环境（见本节末），用户随后提交并推送 15254e2。schema 不变（v13）。

- 后端 app/main.py：
  - 新增 `GET /m/`，返回 app/static/m/index.html；`/m` 301 跳到 `/m/`。
  - `GET /`：Cookie `it_admin_ui` 为 web 或 m 时按它决定；否则 User-Agent 匹配 iPhone|iPod|Android|HarmonyOS|Mobile 的跳 `/m/`（302），响应带 `Vary: User-Agent, Cookie`。
  - `/m/` 与 `/` 使用相同的 no-cache 和页面 CSP。
  - 企微 `start` 新增 `ui` 参数：`ui=m` 写 HttpOnly Cookie `wecom_login_ui`（路径 /api/v1/auth/wecom，10 分钟），回调成功后跳 `/m/#/login?wecom_ticket=…`；不带时清除该 Cookie。回调结束和失败页都会清除它。
- 前端：
  - 新入口 frontend/m/index.html，源码在 frontend/src/mobile/（App、router、styles 和 views、components）。
  - 页面：登录（账号密码、企微内自动登录、扫码）、首页、工单列表（按身份分页签）、工单详情（全部动作）、提报表单（下拉、指定工程师、附件）、消息、我的、服务目录、工单搜索（按关键字查可见工单）、知识中心（仅入口）。
  - 详情动作：管理者分派、改派，工程师开始处理（即接单）、回复、转交、提交解决方案；提单人补充、确认可关闭、驳回、撤销或申请撤销、评价、再次报障；处理人审批撤销。“暂挂”只有入口。
  - 移动端路由兼容网页端地址：`/workspace/tickets/:id` 转到详情，`/catalog/it-service` 转到提报，从通知或 `/` 跳转过来都能落到对应页面。
  - 共用 api.js、session.js 和 labels。session.js 的 `soon` 改为由各端注入提示方式（`setNotice`），新增 `chooseUi`、`clearUiChoice`。
  - 网页端 HeaderTools 头像菜单新增“切换到手机版”。
- 构建：
  - vite 双入口（web、mobile），分包改为 vue、vant、tdesign 三组，移动端只加载 vue 和 vant。
  - Vant 4.10.2。它自带的图标字体用 data: 地址并以 CDN 兜底，都被页面 CSP 拦截，所以构建时删除其 @font-face，改用本站的 src/mobile/vant-icon.woff2。
  - 在 D 盘安装依赖需加 `npm install --no-bin-links`，构建用 `node node_modules/vite/bin/vite.js build`。
  - 旧的 index/vendor 包已删除，换成 web、mobile、vue、vant、tdesign 等新包。
- 测试：
  - test_interface 新增 `/m/` 与设备跳转 1 项：手机 UA 跳转、企微桌面端和 web Cookie 留在 `/`、m Cookie 跳转、`/m` 补斜杠、`/m/` 缓存与 CSP、移动端不加载 TDesign 且包含主要接口调用。
  - test_wecom 新增移动端发起登录后回到 `/m/` 1 项。
  - 原有页面资源用例改为同时识别入口脚本和预加载分包。
  - Linux 临时 venv（Python 3.13）改动前 136 项，改动后全量 138 项通过。
- 浏览器实测（本地，无头 Chrome 375×812）：提单、分派、开始处理、转交弹窗、提交解决方案、确认关闭、评价、网页端与移动端互切均正常，控制台无错误。企微登录回到 `/m/` 只做了模拟测试，没有在真实企微里验证。
- 2026-12-15 按处理中补采对齐（移动端 M43～M47，网页端 43、45～51）：
  - 两端转交弹窗：标题“请选择您要转交到的对象”，字段“当前处理人”和“转交说明”，去掉说明文字；工程师走 transfers，管理者走 reassignments。
  - 两端提交解决方案弹窗：标题“请确认是否要提交解决方案？”，确定按钮为“确定”。不做问题分类。
  - 手机端处理中操作栏顺序改为 暂挂、转交、提交解决方案（另有原有的“回复”）。网页端去掉“转需求单”入口。
  - 网页端 ActionDialog 改为老系统样式：标签在左（96px 右对齐）、可按动作设宽度（转交 1200px、解决方案 800px）、底部按钮“确定”在前、描边“取消”在后，下拉可搜索。影响所有动作弹窗。
  - 网页端描述框下列出附件（类型色块、文件名、大小）；附件清单改为全选和逐项勾选，每项显示大小、“附件”、上传人（提单人）和上传时间，下载按钮下载所选，未选时下载全部。
  - labels.js 新增 fileKind：按扩展名给出色块字母和颜色（表格绿 X、文档蓝 W、演示橙 P、PDF 红 P、图片紫、压缩包黄，其余灰），两端共用。
  - 两端动作成功后如果重新加载返回 404（工程师转交后失去可见范围），不再显示“单据不存在”：网页端关闭该单页签回到下一个页签或工作台首页，手机端回到工单列表。
  - 验证：重新构建；全量 138 项通过（Linux 临时 venv，Python 3.13.5），重建后再跑 test_interface 与 test_wecom 17 项通过。无头 Chrome 在临时库上建 4 张处理中测试单：网页端（1600×900）截图核对处理中详情、附件清单、转交和解决方案弹窗，界面提交解决方案后单据进入待确认，界面转交给占位工程师乙后回到工作台并提示转交成功；手机端（375×812）核对操作栏和两个弹层，界面转交给甲、丙成功并回到列表。控制台无错误，服务日志无错误。
- 未做：
  - 采集缺口：提单人视角的评价区未用 IT202612070001 核实；工单列表第 6 个页签漏记；待确认状态的页面没有采集。
  - 暂挂、转需求单、问题分类没有后端功能。
  - 真实手机和企业微信内验收。

2026-12-15 发布个人云端测试环境（用户要求“先同步到云端”）：
- 发布前核对：服务器 17 个 app/*.py 与 a8bfddb 逐文件哈希一致。本次只替换 app/main.py 和整个 app/static（删除旧的 index、vendor 包），同步 README 和三份接口说明；依赖、schema、drop-in 均不变。
- 发布：停服务后备份到 /opt/it-admin-backend/backups/release-n56-20261215102340（SQLite 在线备份，旧 main.py、static、README、三份接口说明打包），解压发布包后启动。发布包上传前后 sha256 一致，main.py 与本地一致。
- 发布后检查：服务 active，schema 13，完整性检查 ok、外键检查无问题，工单 10 张不变，启动日志无错误。公网 health 200；桌面访问 / 为 200；iPhone 企微 UA 访问 / 302 到 /m/，带 it_admin_ui=web 时 200；/m 301 到 /m/；企微 start 带 ui=m 时写入 wecom_login_ui Cookie；IP 直连 /m/ 200。在服务器本机经 Nginx 取 13 个资源全部 200 且字节数与文件一致。
- 从开发环境经公网取较大资源时多次超时或截断，同一时段 SSH 也两次在握手时断开；服务器本机取全部正常，判断为开发环境到服务器的网络问题，员工网络下的加载速度待真机验收确认。
- 观察：Nginx 原来只压缩 HTML（gzip_types 注释掉、反向代理响应默认不压缩），JS 和 CSS 未压缩传输。
- 同日经用户同意开启静态资源压缩：备份 /etc/nginx 到 backups/nginx-before-gzip-20261215103608.tgz，新增 /etc/nginx/conf.d/it-admin-gzip.conf（gzip_vary、gzip_proxied any、级别 5、最小 1024 字节，只压缩 text/css、application/javascript、text/javascript、image/svg+xml；接口 JSON 含登录令牌，有意不压缩），未改动原有文件；nginx -t 通过后 reload。服务器本机核对：10 个 JS/CSS 均为 gzip，解压后与文件逐字节一致；woff2 不压缩；Vary: Accept-Encoding，长期缓存头不变；接口 JSON 未压缩；health 200。手机端首屏传输约 560 KB 降到约 190 KB（含图标字体），网页端约 2 MB 降到约 450 KB。恢复方法：删除该文件并 reload。

## 2026-12-11 企微账号按工号关联 IAM（N55）

本地完成并发布个人云端测试环境，用户已提交为 a8bfddb。

- schema v13：新增 `wecom_employee_numbers`（企微 userid → 工号，两列均唯一）。
- `app/wecom_numbers.py`：`employee_number_for` 先查对应表，查不到且 userid 为纯数字时返回 userid 本身；`python -m app.wecom_numbers <xlsx> [--database]` 读取第一张表前两列，跳过表头和第二列不是工号的行，整体替换旧数据，重复时不修改数据库。
- 企微回调：未关联 IAM 的账号按上述规则得到工号后，用 `lookup(username=…)` 查 IAM；IAM 返回的企微 ID 非空且与登录 userid 不同时不关联。没有工号的全拼账号不查 IAM，仍建企微账号。
- `IAMClient.lookup`：HTTP 5xx 最多请求 3 次，间隔 0.2s、0.4s，每次重新签名；401/403 等不重试。按企微 ID 查询保留给命令行，不再用于登录。
- 测试：新增对应表映射与核对、xlsx 导入与整体替换、网关重试 3 项；旧版本迁移用例同步删除新表。Linux 临时 venv（Python 3.13.5）改动前基线 133 项通过，改动后全量 136 项通过。本地 Windows .venv（Python 3.14.7，a8bfddb）同口径全量 136 项通过；在 DSH 沙箱中运行需放宽临时目录权限（0o700 目录沙箱进程不可写）。真实导出试导入临时库：1666 条，跳过 3 行表头，dingjian→005809。
- 实测（云端，只读）：dingjian→005809→丁坚、wuzimin→201892→吴自民，企微 ID 核对通过；xurusong→201865 在 IAM 为离职，按在职查询查不到，符合预期；同一请求偶发 502、重试成功。
- 发布：服务器上 database.py、iam.py、main.py 与 e99bd8b 哈希一致，仅替换这 3 个文件并新增 wecom_numbers.py；停服务后备份到 backups/release-wecom-numbers-20261211191221（数据库在线备份和 3 个旧文件）。启动后 schema 13，完整性和外键检查通过，日志无错误，公网 health 200。对应表在本地读出两列后经 SSH 写入云端库，共 1666 条，xlsx 未上传。
- 发布后实测：丁坚本人重新企微登录，原企微账号（同一 id）关联 IAM，用户名变为 005809，部门、地点带出，企微 ID 为 dingjian，仍只有提单人身份，没有产生重复账号。

## 2026-12-11 通知、超期关单、AI 分派与取消分派人员（N54）

本地完成；同日按用户要求部署个人云端测试环境（见本节末），用户已提交为 e99bd8b。

- schema v12：
  - 新增系统账号 `system`（显示名“系统”，停用，不能登录），作为自动动作的操作人。
  - 新增 notifications（通知队列，dedupe_key 去重）和 ai_dispatches（每张未指定工程师的新单一条）。
  - 删除 dispatcher 角色及其授权和处理组范围。
- 新模块：
  - app/notifications.py：按动作入队、文本卡片排版（转义、512 字节截断）、发送和失败分类。服务异常按 60 秒起指数退避，最多 5 次；企微拒收（如 81013）直接失败；无企微身份记 no_recipient；未配置企微记 disabled。
  - app/ai_dispatch.py：OpenAI 兼容 chat/completions 客户端，配置 IT_ADMIN_AI_DISPATCH_CONFIG。响应取最外层花括号解析 JSON，所选人须在候选名单内；429 和 5xx 可重试，其余错误不重试。
  - app/jobs.py：AI 分派、超期提醒与关闭、到期好评、消息发送，以及服务进程内的 Worker 线程（5 秒一轮，扫描每 60 秒），IT_ADMIN_BACKGROUND_JOBS=0 可关闭。模型调用和企微调用都在写锁外进行，写入前重新核对工单状态和版本。
- 接口变化：
  - 新增 `POST /tickets/{id}/transfers`（当前处理人转交给任意有效处理人）和 `GET /api/v1/handlers`（handler 或 manager）。
  - 删除 `POST /tickets/{id}/returns`。
  - assignments、reassignments、support-groups 系列改为 manager 授权组。
  - 列表可见范围中的分派组改为管理者授权组；scope=todo 中管理者只看 AI 已放弃或未尝试的待分派单。
  - 工单响应新增 auto_close_at。
  - save_action 统一入队通知，提交结果的通知带解决方案正文。
- 前端：
  - 分派、改派入口改由管理者使用；工程师的“转交”调用 transfers，可选全体工程师。
  - 处理信息显示自动关闭时间，动态记录支持“转交”“自动关闭”，角色名去掉分派人员。
  - 已重新构建，vendor 包哈希不变。
- 测试数据：
  - 新增 engineer_a／b／c（占位工程师甲乙丙，测试 IT 组）和 supervisor_admin（测试行政组管理者），移除 dispatcher、dispatcher_admin。
  - 已有库重复执行 seed 只补新账号。
- 验证：Linux 临时环境（Python 3.13.5）全量 133 项通过。
  - 原用例改用管理者分派。迁移用例补充 v12 的降级步骤。
  - 新增 tests/test_jobs.py 共 7 项：动作入队、发送与失败分类、AI 分派成功／越权选择／人工已处理、重试与未配置、超期提醒一次后关闭（撤销申请作废、评价可用）、Worker 启停、配置文件校验。
  - 转交和遗留退回单撤销的用例在 test_ticket_actions。
  - 企业微信和模型接口均用本地模拟，未连真实服务。
- 部署注意：
  - 云端测试库会迁移到 v12，测试分派人员账号失去分派权限；需要重新执行 `python -m app.seed` 补建占位工程师和行政组管理者。
  - 服务器上的企微配置已在，消息会真实发出，但只有在应用可见范围内且已绑定企微身份的人能收到。

2026-12-11 部署个人云端测试环境（用户要求“部署到云端”）：
- 迁移演练：在数据库快照上演练 v11 到 v12 并执行 seed，原有 6 张工单、6 个附件、23 条历史和 2 条 IAM 映射保留；补建 4 个测试账号，重复执行无变化；完整性检查和外键检查通过。依赖不变。
- 发布：停服务后备份到 /opt/it-admin-backend/backups/release-n54-20261211095330（SQLite 在线备份、旧 app／README／docs 打包、两个 drop-in）。整体替换 app 目录，同步 README 和三份接口说明。
- 新增 drop-in 40-test-accounts.conf 设置 IT_ADMIN_TEST_ACCOUNTS=1，保留测试账号。启动后执行 `python -m app.seed`，补建 engineer_a／b／c 和 supervisor_admin。
- 发布后检查：
  - 服务 active，schema v12，完整性检查和外键检查通过，日志无错误。
  - 账号共 15 个（含系统账号），工单、附件、历史数量不变。
  - 后台任务首轮按规则给两张关闭超过 7 天、未评价的旧测试单记了自动好评。
  - 公网 health 200，首页加载 index-Cgm8qEaH.js；login-options 中 test_accounts=true、wecom=true。
- 公网验收（测试账号）：
  - 建 IT202612110001 不指定工程师：未配置 AI，记为 skipped，管理者待办出现该单。
  - supervisor 分派给占位工程师甲，甲转交给 test-handler，原退回接口返回 404，提单人直接撤销。
  - 三条通知均入队，接收人没有企微身份，记为 no_recipient。
  - 该单保留为已撤销。
- 未验证：真实企微消息送达（需要把有企微身份的账号设为处理人或管理者）、浏览器界面。

## 2026-12-10 审视后修复：资料忽略、测试账号默认关闭、退回单撤销

用户在项目审视后要求“先修前三条缺陷”，本地完成；2026-12-11 随 N54 部署云端。

- `.gitignore` 增加 `docs/references/*.xlsx`、`*.xls`、`*.csv`。用户放入的两份老系统导出与 `data/history-source/` 中原件内容相同，含真实姓名和部分明文凭证，仓库公开，仅忽略不删除。已跟踪的 PRD docx 不受影响。
- IT_ADMIN_TEST_ACCOUNTS 改为显式开启：只有值为 `1` 时启用预置测试账号，未设置、`0` 或其他值均停用。app/launcher.py 一键本地启动 setdefault 为 `1`，本地体验不变。测试基类在建应用后显式启用测试账号。
- 修复退回后无法撤销：工单接过单后被退回到待分派时，原逻辑直接撤销返回 cancellation_approval_required，申请撤销又因状态不在待接单／处理中／待确认而返回 invalid_ticket_state，且此时没有处理人可审批。计算字段 cancellation_requires_approval 增加“当前有处理人”条件，退回后的待分派工单由提单人直接撤销；重新分派后恢复为申请审批。前端按该字段显示入口，无需改动。
- 验证：Linux 临时环境（Python 3.13.5，按 requirements.txt 安装依赖）修改前基线 124 项通过；新增默认开关、一键启动开关和退回后撤销 3 处检查，其中退回后撤销用例在原代码上失败、修复后通过；全量 126 项通过。
- 部署注意：云端 systemd 未设置 IT_ADMIN_TEST_ACCOUNTS。发布本版本时，如仍需测试账号，须先加 drop-in 设置 `IT_ADMIN_TEST_ACCOUNTS=1`，否则测试账号随发布关闭。

## 2026-12-10 企业微信网页登录

按 N52 实施，本地完成，未部署。

- 后端：
  - 新增 app/wecom.py：配置读取（IT_ADMIN_WECOM_CONFIG，JSON）；access_token 缓存，提前 5 分钟续期，令牌失效时自动重取一次；用 code 换 userid；按需读取姓名；生成网页授权和扫码登录地址；账号对应规则。
  - 区分错误类型：-1、限流、60020、令牌和凭证类错误码归为服务异常（503）；其余错误码以及只返回 OpenId 的情况，归为身份未确认（404）。
  - app/main.py 新增 wecom/start、wecom/callback、wecom/exchange 三个接口；把登录收尾逻辑抽成 complete_login，供原登录接口和企微票据兑换共用；login-options 新增 test_accounts 和 wecom 两个字段；新增 IT_ADMIN_TEST_ACCOUNTS 开关（当时默认启用，设为 0 时测试账号列表为空、免密和密码登录均拒绝；2026-12-10 审视后改为须设为 1 才启用，见文首）。
  - state 不入库，用 HttpOnly、SameSite=Lax 的 Cookie 绑定到发起登录的浏览器；回调时比对，比对后清除 Cookie。
  - 回调在写锁外先完成企微和 IAM 查询，写锁内重新核对绑定关系后再建号，防止并发重复建号。
- 数据库：schema v11 新增 wecom_identities（企微 userid 与账号一一对应）和 login_tickets（只存票据哈希，60 秒有效，单次使用）。save_profile 新增 attach_to 参数，把 IAM 人员挂到尚未关联 IAM 的企微账号上；在已有账号上补全资料时用 SAVEPOINT 包裹，补全失败不影响登录。
- 前端：
  - 登录页加“企业微信登录”按钮，后面是“其他登录方式”；测试账号页签按开关显示。
  - 在企业微信客户端内打开时自动走网页授权；带 signed_out 或 wecom=failed 时不自动跳转。
  - 从企微回来时用票据换令牌；登录前要去的页面经 sessionStorage 带过企微往返。
  - 令牌保存在 sessionStorage，启动时先恢复会话，再交给路由处理。
  - 退出后跳到 /login?signed_out=1。构建产物为 index-DNr1B0Vi.js 和 index-DExFQOKe.css，第三方库文件不变。
- 测试：新增 tests/test_wecom.py 共 11 项，覆盖客户端令牌缓存与续期、错误分类、凭证不出现在错误信息中、授权地址、配置校验、state 伪造、身份未确认、服务异常、首次建号、票据单次使用和过期、姓名更新、IAM 优先和事后补全、已有 IAM 账号、停用账号、用户名冲突、6 路并发首登、测试账号开关。6 个旧版本迁移测试的夹具补充删除 v11 新表。

验证：
- Linux 临时 venv（Python 3.13）全量 124 项通过。去掉 state 校验后，对应测试确实失败。
- 端到端：用模拟企微服务（模拟扫码和网页授权跳转，以及 gettoken、getuserinfo、user/get 接口）、临时库和 Playwright 驱动的系统 Chrome，11 项检查全部通过：扫码登录进入门户、地址不残留票据、刷新保持登录、退出后不自动登录、企微内静默授权、企微内退出后停在登录页、身份未识别显示 404 页面、返回登录页后不自动重试、无脚本错误、两轮登录只建一个账号。截图在 data/wecom-e2e-20261210/。
- 未经真实企业微信验证：真实扫码、企微客户端、姓名接口的权限、回调域名，需部署腾讯云后联调。

2026-12-10 部署个人云端测试环境（用户同意“现在部署”）：
- 迁移演练：先在数据库快照上演练 v10 到 v11，数据完全保留（9 个账号、6 张工单、6 个附件、2 条 IAM 映射、23 条历史、1 条评价），完整性检查和外键检查通过，重复执行迁移无影响。
- 发布：停服务后备份到 /opt/it-admin-backend/backups/release-wecom-20261210151538（SQLite 在线备份、旧 app／README／docs 打包、systemd drop-in）；整体替换 app 目录，同步 README 和三份接口说明（前端接口文档、工单AI接口对接说明、工单接口调用说明）。
- 企微配置：凭证写入 /opt/it-admin-backend/config/wecom.json（目录权限 700、文件权限 600，属主 ubuntu），新增 drop-in 30-wecom-login.conf 设置 IT_ADMIN_WECOM_CONFIG。依赖不变。
- 发布后检查：服务 active，schema v11，数据数量不变，完整性检查和外键检查通过，日志无错误。
- 公网验证：health 200；首页加载 index-DNr1B0Vi.js；login-options 返回 wecom=true、test_accounts=true；wecom/start 在普通浏览器跳转到扫码地址、带 wxwork 的 User-Agent 跳转到网页授权地址，appid、agentid 和回调地址都正确，Cookie 为 HttpOnly、Secure、SameSite=Lax；回调缺 Cookie 返回 400，无效票据返回 401；IP 入口仍可用。
- 真实企微扫码页：用无头 Chrome 打开，正常显示“流程对接”应用的二维码，说明企微接受了凭证和回调地址。截图为 data/wecom-e2e-20261210/4-real-qr-page.png。
- 真人扫码：用户 15:18 扫码登录成功，企微通知显示已授权。系统新建了 wecom:010591 账号，企微 userid 为 010591（与该用户工号一致），姓名“刘雨芃”取自企微 user/get，说明该应用能读到姓名；云端没有 IAM，所以按约定只有提单人权限、部门为空、没有 IAM 关联。票据已用掉，没有残留。企微客户端内打开待用户验证。

## 2026-12-09 待决事项裁定实施

按 N50 实施第 2、4、7、8 条，其余维持现状。

- 后端（app/tickets.py，无 schema 变更）：TicketRequest 新增可选 assignee_id，经 check_assignee 校验系统所属处理组，有效时建单即为 pending_acceptance 并追加提单人的 assigned 历史；新增 GET /api/v1/service-systems/{system_id}/handlers（submitter 角色）；新增 POST /api/v1/tickets/{id}/returns（当前处理人，待接单／处理中 → 待分派，原因必填，有待审批撤销申请时 409 cancellation_pending）。契约见 [工单接口调用说明](工单接口调用说明.md) 首节。
- 前端：提报表单 IT工程师改为按运维系统加载的可清空下拉；详情页非分派人员的处理人按钮由“转交”提示改为“退回”弹窗，动态记录新增“退回”；状态显示 新建（待分派）／新建（待接单），状态筛选增加两个细分项，列表状态列加宽至 132；新增 src/paste.js，建单描述及员工回复弹窗粘贴图片时自动生成“截图-时间.png”附件（混合文本时保留文本），超过 5 个提示。重新构建 app/static。
- 测试：新增 SubmitterAssignmentAndReturnTests 两项；test_validation_and_ownership 原把 assignee_id 视为禁止字段，改为验证其他组处理人被拒。

验证：Linux 临时 venv（Python 3.13）全量 113 项通过。临时库 8790 服务下用无头 Chromium（CDP 脚本）走通：提单人未选系统时工程师禁用、选系统后列出同组两名处理人、粘贴图片生成截图附件并随单保存、指定工程师后列表显示“新建（待接单）”；处理人看到“开始处理／退回”并退回成功；分派人员看到“新建（待分派）”、分派按钮及含退回原因的动态记录，页面无脚本错误。临时服务与浏览器已停止。2026-12-09 已部署个人云端测试环境，随后由用户提交推送为 ced66dd。

## 2026-12-08 复刻界面比例校正

用户在另一终端按 [样式采集提示词](归档/老系统样式采集提示词.md) 从老系统采集计算样式（网页截图/样式采集/，19 页，视口 1922×1055、DPR 1、缩放 100%；该目录含个人信息和第三方样式，已加入 .gitignore）。对比发现原截图比例不一：处理人视角截图为 1.5 倍（工作台图标栏 96＝64×1.5、顶栏 72＝48×1.5），门户截图约 1.2 倍，复刻尺寸因此整体偏大。

- styles.css 按采集数值重写尺寸与颜色：主色 #2979ff，正文 #12274d 及 .65／.45 透明度，正文 14px；门户顶栏 48px、导航 16px；页签栏 40px；工作台图标栏 64px、顶栏 48px；筛选器 240px、条目 32px；列表表头 46px、行 45px、偶数行 #f8faff；详情操作栏 48px、按钮 32px；步骤条圆点 24px、文字 12px；字段高 32px、标签 124px＋17px、行距 10px；分区标题 16px/500 带 4×16 色条；右侧图标栏 62px、面板 676px；SLA、动态记录、消息中心（890px）、提报表单（页脚 70px、按钮 46px）、首页横幅 373px、服务面板 1280px 均按采集值。字体栈与老系统一致。
- 组件调整：列表增加“创建时间”列与当前页码，编号显示为蓝色链接，列宽按老系统；空列表显示“0-0”；紧急度、提单人列筛选宽度单列；首页补“推荐服务项”区块；消息中心抽屉 890px；详情提单时间值改为正文色。
- 采集未覆盖提交解决方案、转交弹窗（老系统无处理中单据）及工作台状态列筛选（老系统不存在该下拉，状态为文本框），弹窗与状态筛选维持现状。

验证：全量 111 项测试通过（Linux 临时 venv）；8776 临时服务以 1922×1055 视口截取门户首页、服务目录、提报表单、工单中心、门户详情、消息中心、工作台列表、详情及 SLA／动态记录／评价面板，与采集截图逐页对照，控制台无错误；临时服务已停止。

## 2026-12-07 老系统前端复刻

按 N49 以 网页截图/ 为准重写 frontend/src，构建产物覆盖 app/static/（N47 页面不再保留）。

- 布局：门户 PortalLayout（首页、服务目录、工单中心、[运维中心]、知识中心）与服务工作台 WorkspaceLayout（左侧图标栏、页签、服务门户切换）。登录后员工进 /home，分派／处理／主管进 /workspace。
- 页面：首页搜索与服务卡片；服务目录常用／草稿／收藏；IT服务提报表单（同会话重试、附件先传后绑）与提交成功页；工单中心与工作台共用 TicketList（左侧筛选器计数、列头筛选、老式分页）；单据详情（步骤条、解决方案、提单人信息、提报信息、回复，右侧事件详情／参与人／关联单据／SLA／工时／附件／动态记录／评价／智能推荐面板）；消息中心抽屉；评价统计（新增员工平均星级）与工单导出。
- 主要文件：src/labels.js（老系统状态名、时间格式）、session.js、router.js、messages.js、components/*、views/*、styles.css；logo 由截图裁切为 src/assets/logo-solax.png、logo-mark.png。vite.config.js 设 assetsInlineLimit: 0，避免小图内联为 data: 被 CSP 拦截。
- 后端：schema v10（ticket_evaluations、evaluation_history 增加 stars 并按 good 5／neutral 3／bad 1 回填）；评价请求改为 stars，三星及以下必填留言（422 evaluation_reason_required）；统计 average_stars；列表 scope=todo、多值 status、urgency、ticket_no、title、assignee、submitter。
- 基底修整：未预期的 sqlite OperationalError 仍返回 503 契约但记录 error 日志；其余未捕获异常返回 JSON 500 internal_error；运维系统错误提示去掉“测试”；删除 auth.py 未用导入；employee_test_api 复用 TicketStatus。
- 测试调整：评价相关用例改为星级并新增四星免留言与 v9 回填；新增列筛选／多状态／todo 用例；各降级迁移用例先删除 stars 列；界面测试标记改为新标题“IT服务平台”与新表单字段，导出路由断言改为 meta 形式。

验证（Linux 临时 venv，Python 3.13）：全量 111 项通过，pyflakes 对 app 无告警。独立库 data/legacy-ui-20261207.sqlite3（9 账号、27 系统）在 8776 临时服务用 Playwright + Chrome 走通：提交人填表提交 → 成功页 → 门户详情；分派人员进工作台待我处理并分派；处理人从消息中心进入、开始处理、添加回复、提交解决方案并查看 SLA／动态记录／附件；提交人确认可关闭并四星评价；主管评价统计与导出。控制台无错误，截图逐页与老系统对照。库内保留 IT202612070001（早期失败流程遗留，新建状态）与 IT202612070002（已关闭）。Windows 一键启动与人工验收未执行，未提交、未发布。

## 2026-12-02 后端冗余防御清理

按 N48 修改 app/tickets.py、main.py、iam.py、employee_test_api.py、evaluations.py、sla.py、attachments.py，后端 2279 → 2205 行，接口路径和成功响应不变。

- 写操作仍在 `BEGIN IMMEDIATE` 内完成鉴权与 `check_action` 版本比对，`save_action`／`save_evaluation` 不再做第二次 `WHERE version = ?` 与 rowcount 检查。
- 删除写锁内重新解析员工身份、登录插入会话前重读并比对账号与密码哈希、IAM 刷新时重查账号停用与会话、上传附件读完请求体后第二次鉴权。上传仍在读请求体前鉴权。
- `cancellation_requires_approval` 只看历史是否进入过处理中／待确认（2026-12-10 增加“当前有处理人”条件，见文首）。
- IAM 客户端只保留无结果、结果不唯一和必要字段缺失三类响应错误，删除构造参数与响应字段的类型、长度、状态、标识回比对校验。
- `save_profile` 无密码时写入空 salt／hash。
- Cache-Control：`/static/assets/` 成功响应 `public, max-age=31536000, immutable`；`/` 与其他 `/static/` 为 `no-cache`；其余为 `no-store`。

测试：删除仅验证被删检查的 4 项（编号用尽、上传后撤权、IAM 刷新中停用、刷新中撤会话及登录中停用），员工写入回滚测试保留回滚部分，IAM 查询测试保留无结果与不唯一，SLA 422 用例去掉紧急度冲突；新增“首次工号建号无可用密码、登录 401、API no-store”1 项，界面测试改为校验新缓存头。Linux 临时 venv（Python 3.13.5）全量 109 项通过；pyflakes 仅剩既有的 auth.py 未用 secrets 与 test_evaluations 未用变量。工作区 app/seed.py 及 5 个测试文件此前已为 CRLF，本轮未改动。未在 Windows .venv 运行，未提交发布。

## 2026-12-02 前端 Vue 3 + TDesign 重写

按 N47 用新前端整体替换 app/static/ 中原手写 index.html、app.js、app.css（覆盖前副本仅留在本次会话临时目录，不作为项目依赖）。

- 源码：frontend/（Vue 3.5、vue-router 5 hash 路由、TDesign Vue Next 1.20、Vite 8）。构建：`cd frontend && npm install && npm run build`，产物写入 app/static/index.html 与 app/static/assets/。挂载在 Windows 盘符的 Linux 环境不支持符号链接，需 `npm install --no-bin-links` 并用 `node node_modules/vite/bin/vite.js build`。frontend/node_modules 已加入 .gitignore。
- 页面：登录（工号／测试账号两页签）、工作台（四个进行中状态计数与最近更新）、工单中心（状态页签计数、关键词与运维系统筛选、分页、URL 保留筛选）、工单详情（头部操作栏、问题描述与补充、附件、处理结果、评价、动态记录、基本信息、SLA 进度）、评价统计与工单导出（仅 manager）、新建工单抽屉（保留同会话重试、关联旧单、附件先上传后绑定语义）。全部原有动作保留：分派、改派、接单、备注、提交结果、确认、撤销、申请撤销、审批撤销、补充、评价、再次报障，均带 expected_version，409 时提示并刷新。
- 后端增量（只读、向后兼容）：列表／详情／动作响应新增 submitter_name、assignee_name、group_name；详情新增 people（工单涉及人员 id→显示名）。无 schema 变更。
- CSP：style-src 改为 `'self' 'unsafe-inline'`，否则 TDesign 的宽度、进度条等内联样式被拦截；script-src 不变。
- 测试调整：test_interface 改为从构建后的 index.html 解析 bundle 并检查表单标记；test_ticket_export 改为检查导出路由的 manager 限制。

验证（Linux 临时 venv，Python 3.13.5 安装同一 requirements.txt；项目 Windows .venv 为 3.14 未在本环境运行）：全部 112 项测试通过。独立库 data/ui-vue-20261202.sqlite3（9 账号、27 系统）在 8775 临时服务上用 headless Chrome（DevTools 协议脚本）验证：提交人工作台／列表／详情／确认弹窗／新建抽屉，分派人员分派弹窗，处理人经界面接单并提交结果，提交人经界面确认解决并好评，数据库核对为 closed、版本 6、好评；主管评价统计与导出请求返回 200；390px 窄屏列表与详情布局；修复 CSP 后控制台无错误。该库保留 4 张测试单。Windows 一键启动及真实浏览器人工验收未执行，GitHub／云端未发布。

## 2026-11-13 工单导出浏览器补验

按用户重试要求恢复独立8774服务。Chrome扩展连接当前未列出，采用内置浏览器登录测试主管，进入评价统计页，点击导出并成功捕获下载完成事件。实际文件C:/Users/solax/Downloads/工单导出 (1).csv已读取检查，482字节、21列、1行，仅有IT202611130001（测试IT组），行政组IT202611130002被范围过滤，中文标题和处理组通过断言。切换测试提交人后评价统计与导出按钮均不可见，浏览器错误日志为空。截图data/export-browser-20261113.png。补验覆盖前轮待确认的下载落盘和普通账号页面入口。8774临时服务已停止，应用实现沿用前轮版本，业务测试沿用前轮结果，Excel应用打开验收及完整回归仍待按需安排。

## 2026-11-13 工单导出

按N46新增GET /api/v1/tickets/export。使用既有Bearer会话，在同一读取事务内校验manager角色、有效manager处理组范围、数量及数据。多角色账号的提交人和dispatcher范围独立于本次导出范围。显式选择未授权或停用组返回403，无有效范围时返回仅表头文件。角色、范围撤销及账号停用对后续请求生效。

关键词、状态和运维系统条件与列表共用ticket_filters，新增可选group_id；导出全部匹配工单，按创建时间与编号倒序。默认最多10000张，超限422，避免返回截断文件。文件使用UTF-8 BOM CSV、中文列名和北京时间ISO时间，包含编号、标题、描述、状态、紧急度、系统、组、提单人及工号、部门、邮箱、Base地、当前处理人及工号和关键动作时间。可能作为公式识别的文本与工号增加单引号前缀。生成过程使用内存，无新增依赖或schema变更。

评价统计页追加授权组导出表单，复用现有Bearer下载与忙碌反馈。新tests/test_ticket_export.py的8项检查及7项相关列表、评价统计和静态资源检查取得通过结果，共15项。专项初轮旧UUID夹具缺少显式事务导致外键失败，修正夹具后该项通过。覆盖未登录、角色限制、跨组和多角色隔离、权限变更、筛选、全量跨页、边界上限、空结果、CSV中文与换行、公式文本、工号前导零和旧UUID。Python编译、JS语法及diff格式检查通过。

独立data/export-test-20261113.sqlite3保留两张测试单IT202611130001（test-it）和IT202611130002（test-admin）。Chrome确认主管统计页显示导出表单并触发GET /api/v1/tickets/export，服务日志记录200。浏览器等待下载完成事件超时，重置连接后仍超时，文件实际落盘和普通账号页面隐藏入口未完成浏览器验证。接口的普通角色拒绝及CSV响应内容已通过真实回环HTTP检查。完整回归、Excel应用打开验收本轮未执行。8774临时服务验收后停止，既有本地服务需重启加载当前Python代码。GitHub及云端沿用此前发布状态。

## 2026-11-12 四档紧急度与 SLA

按N44新增urgency四档，与老系统编码一致。旧priority=P1/P3调用兼容映射为最紧急／中，响应保留旧字段并增加urgency，两者同时提交须一致。默认中档。schema v9追加urgency及ticket_sla表，迁移原P1为最紧急、其余为中，已有业务工单保留，SLA从新建工单开始应用。

app/sla-policy.json集中配置四档接单响应和解决时限，当前依次为15分钟／4小时、1小时／8小时、8小时／24小时、24小时／72小时。加载校验四档及正整数期限，修改并重启后对新单生效，每张单保存时限快照。app/sla.py计算24×7累计。响应从建单到首次接单，解决从建单累计到提交结果暂停，未解决退回时继续累计，确认解决结束，撤销冻结，改派保留首次响应及累计时间。计时与业务动作在既有写锁事务中共同提交和回滚，读取和重启根据持久化状态继续计算。

新增GET /api/v1/tickets/{ticket_id}/sla及工号测试对应路径，沿现有权限校验。响应对象与暂停截止时间含义见工单接口调用说明。详情页展示响应／解决的期限、耗时、剩余、状态、超时及截止时间，通过刷新取最新数据。新表单使用四档紧急度。

90项相关检查分批取得通过结果，覆盖SLA、工单、分派与结果、工号API、基础权限、附件、评价、启动器、页面及IAM迁移。初轮工号流程因新增测试身份影响旧的IAM调用次数断言而失败，拆开用例后复验通过。两项旧库迁移夹具因残留新增schema字段失败，按对应旧版本还原夹具后复验通过，另补验v6迁移。包含边界时刻、超时保留、暂停与多轮恢复、改派首次响应、取消冻结、重启、配置快照、访问隔离、失败回滚及v8→v9原子迁移。Python编译、JavaScript语法与差异格式检查通过，完整回归本轮未执行。

独立data/sla-test-20261112.sqlite3为schema v9，9账号、27项有效运维系统、4张SLA验收单IT202611120001～0004，分别为最紧急待分派、高待确认、中处理中、低已撤销。真实HTTP验证四档及对应状态。Chrome验证四档选项默认中、13个地点与27项系统、列表紧急度及高档1小时／8小时计时显示、接单达标和待确认暂停，页面错误日志为空。浏览器未重复完整多轮流程。8773服务以隐藏后台方式保留供用户测试，日志为data/sla-test-20261112.out.log及同名err.log。首轮沙箱服务外部访问超时，随后在沙箱外启动成功并验证可访问。其他本地库随应用启动迁移。

## 2026-11-12 表单下拉同步

按N42，提单表单Base地下拉替换为正式观察记录中的13项，按原接口保存地点名称。app/seed.py增加FORM_SYSTEMS常量及显式--sync-form-options命令，导入27项运维系统并归入现有测试IT组，编号为it-01至it-27，按编号保持观察顺序。事务内批量导入并停用匹配原始定义的两个测试分类，重复执行保留已有名称、处理组和启停设置。README补充操作方式，默认测试账号初始化继续使用现有命令。

已应用于data/backend.sqlite3及data/employee-api-test-20261111.sqlite3，两库均核实27项有效系统全部属于test-it，工单数分别为2和0。五项针对性HTTP／数据库检查通过，覆盖页面资源、静态路径保护、地点保存与重试、系统导入与失败回滚、27项建单、分派及原测试数据初始化。另通过HTML解析核对13项地点的名称及顺序、Python编译和git diff --check。首次地点检查因用例名称写错未执行，随后使用正确名称执行通过。完整回归和浏览器交互本轮未执行。

## 2026-11-11 工号API云端发布

按N41发布bc490b4的18个应用、相关测试及通用说明文件，GitHub main与远端一致，仓库改为public并经CLI及连接器确认。云端部署同提交应用和说明，数据库v7→v8迁移演练与实际迁移均保留原工单编号。systemd通过独立drop-in开启IT_ADMIN_TEST_EMPLOYEE_API=1。测试工号900001与900002绑定现有两个测试提交人，真实员工首次IAM建档继续依赖内网及授权配置。备份、运行状态及数据计数见快速恢复。

公网发布专项验证通过，包括工号直调、建单去重、本人范围、双附件上传下载及他人拒绝、文字补充、版本冲突、旧UUID兼容、既有工作人员处理及工号确认关闭。保留验收单IT202611110001，已关闭、版本6、P1和两个附件。本轮沿用此前本地验证，未重跑完整回归或公网浏览器交互。


## 2026-11-11 工号直调测试API

按N40在app/employee_test_api.py提供十项独立路由，前缀/api/test/v1，共同必填Query为employee_no。覆盖运维系统、创建/查询会话、建单、本人列表/详情、上传/下载附件、补充及确认。路由复用现有tickets业务函数和上传保存逻辑，列表/详情固定mine；身份构造只授予本次调用提交人范围，多角色员工同样限定本人。每次使用本地IAM映射，未建档时通过IAM精确查询并事务内建号，并发首次请求复查映射，唯一冲突回滚。停用及缺少提交人角色返回403。写动作及上传在写锁内重验映射和账号。直接工号调用不生成sessions记录。

IT_ADMIN_TEST_EMPLOYEE_API=1启用，默认create_app关闭，一键本地启动默认设置为1。关闭时返回404及test_api_disabled。复用现有IAM配置，已保存映射可在无IAM连接时使用。schema及依赖保持现行版本。当前完整调用契约和所有示例均已同步至工单AI接口对接说明，使用employee_no查询参数。

49项相关检查分批通过，包含8项工号接口专项及41项附件、身份、IAM、免密和启动器检查。专项首轮7项中6项通过，流程夹具将现有accept路径误写为acceptance，修正后该项及新增身份冲突用例通过。覆盖无token调用、原接口鉴权、多人隔离、版本和事务回滚、并发建号、上传下载、真实HTTP处理结果确认及OpenAPI字段。Python编译通过。实际8772服务健康、真实工号010591首次IAM建档及本人空列表、有效运维系统和十项OpenAPI路径均验证成功。独立库及服务状态见快速恢复。完整回归与本轮浏览器验收未执行。


## 2026-11-11 历史工单编号格式

按N39，新建工单ID改为ITYYYYMMDDNNNN，例如IT202611110001。北京时间日期与created_at使用同一秒时间戳，同库所有处理组共用四位流水，每日0001起。在已有BEGIN IMMEDIATE建单事务内查当日最大有效编号并加一，工单、历史及附件绑定共同提交或回滚。同会话重试先返回原单，跨日也保持原编号。单日流水9999耗尽时返回409及ticket_number_exhausted。已有UUID记录继续支持读取、搜索、动作、重试与旧单关联，无schema或依赖变更。页面已有工单编号展示和完整编号搜索可直接使用新值。接口说明及前端、AI对接Markdown示例已同步，原始历史Excel保留。


## 2026-11-11 员工补充与优先级选项

按N38完成本地增量。schema v8给tickets追加可空priority列，数据库约束仅接受P1/P3或null。建单可选priority，省略及null保持为空，历史数据迁移后为空。同会话重试返回首次创建的原单及优先级。建单、列表、详情及动作统一返回priority。页面提供可选P1/P3并展示保存值，优先级判定和处理规则暂缓。

POST /api/v1/tickets/{ticket_id}/supplements接受expected_version、可选description及file_ids。仅当前提单人可在附件追加已有的四个未结束阶段调用。说明去首尾空白后最多10000字符，文件最多5项，文字或文件至少一项非空。原描述保留，说明以supplement_added历史保存人员、时间及原文。绑定、版本与历史同事务提交，实际补充增加一次版本，状态保持当前值。旧版本409，重复绑定同单已有附件且无文字时保持当前版本。重试恢复以详情历史、附件和版本为准。原附件追加接口继续可用。

界面原追加附件表单扩展为文字和附件补充，基本信息展示补充记录，流转记录展示补充历史。契约和示例见[调用说明](工单接口调用说明.md)。验证证据及发布边界见quick-resume.md本轮增量。

## 2026-11-11 云端发布

本地提交cf0fbe1已部署个人云端测试环境，兼容迁移到schema v7，新增python-multipart依赖。云端快照迁移演练及实际迁移、pip check、服务重启与公网专项流程验证通过。公网验收包含三附件绑定/追加/下载、本人范围、搜索、响应字段和带备注确认，详情及备份见quick-resume.md。

发布前将IAM地址从源码默认值改为授权文件中必填的HTTPS地址，已核实现有本地配置兼容。相应配置测试及IAM、基础身份、免密和启动器29项测试通过。云端连接IAM内网8443超时，当前工号登录待网络打通及云端授权配置。cf0fbe1已推送GitHub，仓库随后按用户要求改为private并已核实，详细记录见快速恢复。

## 2026-11-11 接口适配增量

按用户“先把能推进的推进了吧”实施当前可独立推进的六项。列表和详情新增 `scope=mine`，要求提交人角色，严格只查当前登录人提交的工单。默认 `visible` 沿用角色权限并集。`q` 扩展为标题、描述、系统名称子串或完整工单UUID，权限与筛选共同参与列表和总数读取。

工单响应增加 `ticket_id`、`system`、可空 `engineer_employee_no`、`created_at_iso`、`updated_at_iso`，覆盖建单、重试、列表、详情和动作。原字段继续可用。ISO时间采用北京时间+08:00，工程师工号读取已有IAM关联并保留前导零，无关联时为空。当前处理人与系统名称按查询时资料读取。

确认请求新增可选 `note`，去空白后最多10000字符，空白保存为null，与动作、历史、版本和处理结果确认原子提交。本轮无schema或依赖变化。时间展示时区、可选备注上限及查询参数名称为工程选择，接口与恢复示例见 [工单接口调用说明](工单接口调用说明.md)。验证结果见快速恢复中的本轮记录。

## 2026-11-11 员工工号免密测试登录

按 N36 改为员工测试阶段仅输入工号登录。通过 IT_ADMIN_IAM_PASSWORDLESS=1 启用，一键启动入口默认开启，并按已知文件名读取项目根目录授权文件。直接运行 Uvicorn 时默认关闭该选项。GET /api/v1/auth/login-options 提供 employee_passwordless，前端按服务模式隐藏并禁用密码字段，明确展示免密测试提示。

POST /api/v1/auth/login 在模式启用且不带密码时，允许已关联 IAM 的启用人员登录；首次工号登录通过 IAM 精确查询、校验唯一结果并在事务内创建提交人账号及映射，再签发原有 Bearer 会话。自动创建时生成随机内部密码材料，页面测试登录使用工号。任意已有自定义账号、停用账号仍须满足既有身份规则；角色、处理组及业务范围仍从数据库读取。IAM 查无匹配或异常时保留明确错误，新建失败事务回滚。无需 schema 变更。

30项 IAM、基础身份、预置免密、启动器及静态界面测试通过，含首次工号登录、已有人员复用、模式关闭、停用及失败不建账号。实际本地8770已启用该模式，浏览器仅输入010591成功进入刘雨芃的工作台并显示原验收工单。用户此前密码登录失败的具体输入和页面地址未重现，当前工号登录路径已实测。手动复核登录参数只含username。使用原独立验收库，服务继续运行供用户测试。云端版本按后续发布范围推进。

## 2026-11-11 IAM 人员资料接入

按 N35 完成本地人员资料接入。schema v7 新增 iam_profiles，保存内部账号、IAM 用户 ID、工号、企微 ID、部门编码、职位和刷新时间。人员标识设唯一约束，绑定冲突整体回滚，更新资料保留账号角色、处理组权限、密码和启停状态。新建 IAM 人员初始只有提交人角色。

`python -m app.iam lookup --username 工号` 查询资料，`import-user` 导入或刷新账号。也支持互斥的 `--qywx-id`。通过 `--config` 或 IT_ADMIN_IAM_CONFIG 指定授权 Markdown 文件，通过 `--database` 指定导入目标库。新账号交互输入两遍密码，复用已有密码登录接口，页面增加员工账号登录表单。任意人员查询及导入通过本地命令执行。授权文件列入 .gitignore。

IAM 使用 GET、status=1 及精确工号或企微标识筛选，签名 path 固定为已核实的 /v1/users。SM3 仅用于接口鉴权。直连内网、验证 HTTPS 证书、拒绝重定向，8秒超时及1 MiB响应上限。只接收唯一结果，并核对状态、必要字段和查询标识，区分无法连接、无匹配、多匹配、身份冲突和无效响应，错误响应不回显上游正文或凭证。

GET /api/v1/me 增加 iam_profile 元数据，包括工号、更新时间、缓存是否超时和能否刷新。POST /api/v1/me/profile/refresh 只刷新当前会话所绑定的人员，查询结束后在写锁内复核账号及会话。登录时超过一小时按需刷新，失败提示使用已保存资料；无匹配不推定离职或自动停用。姓名、部门、邮箱和地点沿现有 Principal 进入表单，建单继续保存部门、邮箱、地点快照。新账号密码长度、缓存时长及本地命令维护入口为本轮工程默认值。

验证结果为9项IAM专项及63项既有测试通过。首次测试受沙箱默认临时目录的 SQLite 访问限制影响，改用项目 data/test-temp 后执行通过。登录期间状态复核补强后，IAM、基础身份及免密登录共24项再次通过。覆盖真实回环HTTP、导入并发和回滚、v6迁移、账号冲突、本人刷新隔离、缓存失败、查询中停用及退出、资料更新后旧单快照。Python编译及JavaScript语法检查通过。

新模块已真实查询工号010591并导入独立 data/iam-browser-20261111.sqlite3。浏览器在本地8770验证员工密码登录、姓名部门邮箱和桐庐Base地带入、实际IAM刷新及建单。保留一张待分派验收工单 ec5d7d4f-05e8-4cea-9216-2c5b5f8465d2，截图为 data/iam-profile-preview-20261111.png。默认业务库未用于本轮验证，临时验收服务收尾停止状态见快速恢复。云端连通性、云端发布及正式企微服务身份接入继续待后续安排。

## 2026-11-11 附件适配

按 N34 实施本地测试版附件能力。新增 python-multipart 0.0.33，固定版本在 requirements.txt。schema v6 新增 attachments，内容以 BLOB 与文件元数据一同保存在当前业务 SQLite 中。应用启动自动兼容迁移 v0～v5，迁移事务失败整体回滚，重复启动保留数据。实际验证使用独立临时库。

### 调用契约

全部接口使用现有员工 Bearer 会话，上传者从可信登录身份取得。机器人服务凭证及工号身份接入继续按真实身份阶段落实。

| 接口 | 请求及结果 |
| --- | --- |
| POST /api/v1/attachments | multipart/form-data，重复使用 files 字段。成功201返回 items，每项含 file_id、file_name、size、content_type、created_at。上传成功即保存文件，建单由后续显式调用触发 |
| POST /api/v1/conversations/{id}/ticket | 原 JSON 新增可选 file_ids，默认空数组，每次最多5项。只能绑定当前提交人上传且尚未绑定其他工单的文件。首次201，同会话重试200返回原单及其当前 files |
| POST /api/v1/tickets/{id}/attachments | JSON 必填 expected_version 和1～5个 file_ids。当前提单人可在待分派、待接单、处理中、待员工确认时追加。首次新增文件增加工单版本和 attachments_added 历史。成功200返回更新工单及 files |
| GET /api/v1/tickets/{id} | 增加 files 元数据数组，旧工单返回空数组 |
| GET /api/v1/attachments/{file_id} | 未绑定文件仅上传者可下载，绑定后按工单当前查看权限校验。成功200返回二进制，application/octet-stream、attachment 下载和 nosniff。不可访问或不存在统一404 |

每次上传1～5个非空文件，单文件最多10 MiB，请求体最多50 MiB加64 KiB协议开销。文件类型按通用附件接收，content_type 是上传声明的元数据，下载统一采用二进制。文件名移除路径和控制字符，清理后长度1～255字符。整批校验通过后一次事务保存，任一文件无效或写入失败整批回滚。解析临时文件在完成和失败时关闭。

建单、绑定和初始历史同事务提交。追加复用写锁内身份重验、工单版本检查及历史原子提交，同一文件只能归属一张工单。相同文件ID在同单重复绑定不重复新增，旧版本请求仍返回409。建单重试沿用原会话返回原单的语义，新 file_ids 不追加到已存在工单。追加响应丢失后先读取详情核对 files 与版本。

上传返回丢失后重新上传会生成新的文件编号，来源请求去重和记录窗口继续由跨系统契约确定。已上传但未绑定的文件保留在数据库中，自动清理、删除和正式留存期限待明确。当前数量、大小、SQLite存储方式和未结束阶段追加范围为本轮工程默认值。

### 页面及验证

新建表单支持多文件选择，提交时上传并以 file_ids 建单。上传成功后在当前页暂存编号，建单失败可复用。新会话或退出清空当前页附件编号。详情基本信息显示下载入口，处理区向未结束工单的当前提单人提供追加入口。草稿随当前页面保留文件选择，刷新后重新选择。

8项附件 HTTP／数据库专项测试通过，覆盖多文件建单和重试、下载与重启持久化、大小边界和整批失败、他人文件拒绝、改派后权限收回、追加版本及终态限制、故障回滚、并发争用、上传期间身份收回及v5迁移失败回滚。另55项既有身份、工单、动作、结果、评价、静态资源、启动器和免密登录测试通过，pip check及Python编译检查通过。JavaScript语法检查通过，文件名换行样式调整后再次执行语法和静态资源检查。

页面真实浏览器交互验证受阻。内置浏览器报告本地连接拒绝及超时，本机Chrome启动工具返回窗口事件未就绪，窗口清单未出现浏览器。多文件选择、页面下载及窄屏视觉效果的浏览器验收待完成。独立 data/attachments-browser-20261111.sqlite3 已初始化九个测试账号，临时8768服务在本轮结束前停止。当前交付位于本地工作区，云端发布按后续任务安排。

### 2026-11-11 浏览器复验增量

用户调整运行权限后要求重试。内置浏览器成功连接独立8768测试服务，实际通过文件选择器选择两个文本文件和一个PNG，存为草稿并重开仍显示三个文件，提交生成工单5889b220-34a0-4770-b7fe-df21d2ca27ba，详情列出三个附件。通过处理区追加一个长文件名文本文件，原单版本从1变为2，详情共四个附件，历史增加attachments_added且工单保持待分派。

浏览器下载报错说明.txt和截图.png成功，实际下载文件的文本内容和图片字节与测试样例断言一致。切换submitter_other列表为零工单，新建表单无原账号文件选择，重新登录submitter可读取原工单和四个附件。418×900视口下长文件名自动换行，documentElement的clientWidth与scrollWidth均为418。页面控制台error记录为空。

本轮使用同一独立data/attachments-browser-20261111.sqlite3，核对一张工单、四个绑定附件和两条流转历史。样例文件保存在data/attachment-browser-files，下载文件位于用户Downloads。截图为data/attachments-browser-desktop-20261111.png及data/attachments-browser-mobile-20261111.png。临时8768服务已停止。本轮补齐附件浏览器验收，验证范围为本地测试版，云端发布继续按后续任务安排。

## 2026-11-10 截图提单表单测试版

同步增量。提交 47256aa 已推送 GitHub main，云端测试服务已更新本次四个应用文件并重启。公网资源标记、健康状态、可选 location 参数、九账号列表及登录退出检查通过。携带 location 对不存在的会话提交返回 404，本轮云端验证未新增工单。首次部署收尾换行问题已触发自动恢复，修正后重新发布成功。公网浏览器及完整业务回归沿用后续按需验证，备份和发布证据见快速恢复。

按用户本轮授权先完成截图中的输入位置，正式下拉内容待用户与同事确认。新建抽屉包含提单人信息和提报信息两个区域。提单人、部门和邮箱从当前账号只读带入。Base 地提供测试基地 A／B，空选项使用账号已有地点。运维系统沿用现有测试分类。工程师、附件为标明用途的禁用占位。描述沿用现行必填规则及纯文本输入。“存为草稿”关闭抽屉并在当前页保留字段和会话，刷新或退出清除，未增加持久化草稿。

POST /api/v1/conversations/{id}/ticket 新增可选 location，支持字符串或 null，字符串去首尾空白且最长 200 字符。省略、null 或空白沿用账号地点，非空值保存至已有 tickets.location，账号资料仍由既有人员配置维护。部门、邮箱及提单人继续取可信账号资料。工单详情显示“提单人 Base 地”，原有同会话重试返回首次工单的规则继续生效，无数据库迁移。

4 项针对性 HTTP／数据库与资源测试通过，覆盖 Base 地保存、空值兼容、长度和类型校验、账号资料保留、重复请求返回原单、建单字段与权限验证及静态资源。JavaScript 语法检查通过。独立 data/intake-form-test-20261110.sqlite3 浏览器验证人员带入、Base 地保存并在详情展示、草稿重开、切换账号后清空，以及 418px 窄屏单列布局且无横向溢出。保留 1 张测试单，预览位于 data/intake-form-preview-20261110.jpg。验证覆盖本次调整，完整回归和公网部署仍按后续任务范围执行。

2026-11-06 已完成第一步本地环境准备及 T01 至 T06，实施授权见 [决策记录](decisions.md) 的 N18～N23、N27～N28。首版业务基线见 [需求说明](requirements.md)，动态授权和接续点见 [快速恢复](quick-resume.md)。最新界面与联验证据见 T06，评价契约及 schema v5 见 T05。下文各阶段验证结果为各自交付时记录。

## 本地环境

| 组件 | 实际版本或路径 |
| --- | --- |
| Python | 3.14.7，Windows AMD64 |
| 基础解释器 | C:/Users/solax/AppData/Local/Python/pythoncore-3.14-64/python.exe |
| 虚拟环境解释器 | D:/IT-Admin-Backend/.venv/Scripts/python.exe |
| pip | 26.2.1，由 venv 自带 ensurepip 初始化 |
| FastAPI | 0.162.0 |
| Uvicorn | 0.54.0 |
| SQLite | 3.50.4，由 Python 标准库 sqlite3 提供 |

采用 FastAPI、Uvicorn 基础包及其必需依赖，完整固定版本见根目录 requirements.txt。SQLite 无需单独 pip 安装。本次沿用本机解释器，正式部署平台及版本策略后续确定。

## 安装与使用

当前 .venv 已可直接使用。在项目根目录通过 PowerShell 执行以下命令可检查环境，无需激活虚拟环境或修改执行策略。

```powershell
Set-Location D:\IT-Admin-Backend
.\.venv\Scripts\python.exe --version
.\.venv\Scripts\python.exe -m pip check
```

在同平台、同 Python 版本的新工作副本中初始化环境时使用以下命令。已有 .venv 无需重复创建。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --index-url https://pypi.org/simple -r requirements.txt
```

本次首次安装使用 `pip install --index-url https://pypi.org/simple fastapi uvicorn`，安装成功后按 `pip freeze` 输出保存版本清单。尚未在第二个全新环境重装验证 requirements.txt。

## 第一步环境准备的验证记录

- `pip check` 返回 `No broken requirements found.`。
- FastAPI、Uvicorn 导入成功，sys.prefix 指向本项目 .venv，且不同于基础解释器目录。
- SQLite 内存连接执行 `SELECT 1` 成功，连接已关闭。
- 通过临时内存 FastAPI 应用和 Uvicorn 在 127.0.0.1 的系统分配端口启动服务，`/health` 与 `/openapi.json` 均返回 HTTP 200，并校对响应内容。
- 临时服务检查后正常关闭，未保留应用源码或常驻服务。

安装期间 pip 提示检查自身最新版本失败，依赖下载及安装仍成功，后续 pip check 与运行检查通过。未因此修改 pip 配置或升级全局工具。

以上仅验证环境可运行。业务流程、权限、数据库持久化、并发事务及部署尚未验证。本次未连接企微或访问旧目录数据及凭证。

后续实施遵守 [项目规则](../AGENTS.md) 及当前全局规则，按实际风险进行最小充分验证。正常安装与工具自带校验按 N17 执行。

## T01 启动与测试账号

在项目根目录执行以下命令。测试数据创建与服务启动分开，正常启动只初始化表结构。

```powershell
.\.venv\Scripts\python.exe -m app.seed
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

默认数据库为 `D:/IT-Admin-Backend/data/backend.sqlite3`，测试数据已创建。可通过 `IT_ADMIN_DATABASE` 环境变量指定其他数据库文件，相对路径按项目根目录解析。运行数据目录已加入 .gitignore。正常退出使用 Ctrl+C。

所有新建测试账号的密码为 `LocalTest-2026!`。已有账号再次初始化时保留密码、显示名称、启停、角色和范围设置。主管暂用 manager 角色表示授权统计能力，具体撤销审批权限留待 T04 收敛。

| 用户名 | 角色 | 处理组范围 |
| --- | --- | --- |
| submitter | submitter | 本人提交范围 |
| submitter_other | submitter | 本人提交范围 |
| dispatcher | submitter、dispatcher | dispatcher 的 test-it |
| handler | submitter、handler | handler 的 test-it 成员范围 |
| handler_backup | submitter、handler | handler 的 test-it 成员范围，T03 新增 |
| handler_other | submitter、handler | handler 的 test-admin 成员范围 |
| supervisor | submitter、manager | manager 的 test-it |
| config_admin | submitter、config_admin | config_admin 的 test-it |

以上为本地测试配置。测试运维系统为 test-office 和 test-facility，分别关联 test-it 和 test-admin。该配置用于后续分派测试，具体受理和分派行为由后续任务实施。

## T01 接口与身份契约

| 方法与路径 | 用途及权限 |
| --- | --- |
| GET /health | 无需登录，检查数据库可连接并执行查询 |
| POST /api/v1/auth/login | JSON username、password，返回 access_token、token_type 和 expires_in |
| POST /api/v1/auth/logout | 当前登录会话退出，成功返回 204 |
| GET /api/v1/me | 当前身份、角色及按角色分组的 group_scopes |
| GET /api/v1/service-systems | 登录后读取有效测试运维系统 |
| GET /api/v1/support-groups | dispatcher 角色在授权范围内的有效处理组 |
| GET /api/v1/support-groups/{group_id} | dispatcher 角色访问单个授权处理组 |

接口文档位于 `http://127.0.0.1:8000/docs`。先调用 login，再在 Authorize 中输入返回的 access_token。后续调用使用 `Authorization: Bearer <access_token>`。密码只通过请求体提交，避免写入 URL。身份、角色及范围从数据库读取，客户端提供的用户或角色字段不能代替认证。

会话采用随机令牌，数据库保存令牌派生值，固定有效期为八小时。密码使用独立随机盐及 PBKDF2-HMAC-SHA256、600000 次迭代派生保存，参数见 app/auth.py。这些机制用于业务登录凭证与会话认证。每次受保护请求重新查询账号启停、角色和有效处理组范围，退出只撤销当前会话，过期会话在后续登录时清理。

错误响应的 detail 内含 code 和 message。未认证、无效凭证或过期返回 401，角色或处理组范围不足返回 403，字段无效返回 422，数据库操作暂不可用返回 503。422 响应过滤输入值，避免回显密码，响应设置 Cache-Control no-store。

本阶段采用已知测试密码与本机 HTTP，供本机人工流程开发使用。正式认证、限流、网络访问与部署验证后续安排。

## T01 数据与后续复用

- app/database.py 提供 `connect(path)` 和 `initialize_database(path)`。连接启用外键和五秒锁等待，在 finally 中关闭。请求中的写入必须使用 `with connection` 在返回成功前提交，失败回滚。
- 表包括 users、roles、user_roles、support_groups、user_group_scopes、service_systems、sessions。用户角色支持叠加，范围通过 `(user_id, role, group_id)` 保存，外键要求范围对应有效的用户角色。
- T01 交付时 schema 为 `PRAGMA user_version = 1`，T02 已迁移至 v2，见下文。初始化在单个写事务内执行，已有版本重复启动保留数据，高于应用支持的版本拒绝启动。后续增加表或字段时添加明确的向前迁移并提高版本，保留已有数据，避免直接重建数据库。
- app/auth.py 中的 `Database` 依赖提供请求连接，`CurrentUser` 返回可信 Principal，`require_role(role)` 用于角色检查，`require_group_scope(user, role, group_id)` 用于角色对应的处理组检查。
- T02 需另外实现工单级权限及列表过滤。handler 的组成员范围用于处理人配置，工单查看须按当前分配校验。manager 与 config_admin 的范围分别服务统计和配置，不能据此赋予全量工单访问权。
- 当前 `create_app(path)` 支持独立测试数据库，模块入口为 app.main:app。测试初始化遇到新增数据冲突时整体回滚，已有账号按用户名跳过，不覆盖人工修改。

## T01 验证证据

2026-11-06 执行以下命令，12 项针对性测试全部通过。测试使用临时 SQLite 文件与真实回环 HTTP 服务，无额外测试依赖。

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

覆盖登录、退出、会话隔离和过期、伪造身份、登录注入与额外角色字段、凭证回显过滤、角色与处理组范围、账号停用与权限即时收回、初始化重复执行、种子事务回滚与设置保留、外键与事务回滚、服务重启后的会话及配置保留、数据库不可用和新版本保护。

随后调整数据库连接初始化异常时的关闭范围，单独重跑 database_unavailable 用例通过，并通过真实 CLI 完成以下检查。

- 使用 `uvicorn app.main:app` 启动时，空库账号数为 0。
- 执行 `python -m app.seed` 首次创建 7 个账号，再次创建 0 个。
- 重启 CLI 服务后，健康检查、测试登录、读取身份和退出成功。
- 验证服务与临时测试服务均已关闭。

T01 验证覆盖应用和身份基础。工单级权限、会话建单、工单状态、评价、实际界面及正式部署由后续任务实现和验证。

## T02 会话、建单与权限查询

2026-11-06 按用户“开始t02”实施，授权见 N20。沿用 T01 的启动方式、测试账号和认证依赖。默认库已通过实际 CLI 启动从 v1 迁移至 v2，保留原有 7 个账号，当前工单数为 0。验证临时服务已关闭。

### 接口与调用顺序

所有下列接口均需要 Bearer 登录令牌。业务会话保存在 conversations，登录会话继续保存在 sessions，两者编号独立。

| 方法与路径 | 请求及响应 |
| --- | --- |
| POST /api/v1/conversations | JSON `{}` 创建本人业务会话，或传 `previous_ticket_id` 关联本人已关闭／已撤销旧单。201 返回后端生成的 id、submitter_id、previous_ticket_id、created_at 和空 ticket_id |
| GET /api/v1/conversations/{id} | 仅会话所有者可读取，含已关联 ticket_id，便于恢复后续操作 |
| POST /api/v1/conversations/{id}/ticket | JSON 必填 service_system_id、title、description。首次成功为 201，重复提交为 200 并返回原单 |
| GET /api/v1/tickets | 返回 items、total、limit、offset。limit 默认 20，上限 100，offset 默认 0。按创建时间及 id 倒序稳定分页，列表及总数使用相同权限过滤和数据库读快照 |
| GET /api/v1/tickets/{id} | 返回可访问工单及 history，历史按递增 id 排序 |

最小建单请求示例。

```json
{
  "service_system_id": "test-office",
  "title": "打印机故障",
  "description": "无法打印，请协助"
}
```

工程选择为 UUID 字符串编号。标题限制 1～200 字符，描述限制 1～10000 字符，两者去掉首尾空白后仍须非空。编号输入上限 128 字符。创建请求拒绝额外字段，提交人从当前身份取得，部门／邮箱／地点取可信账号资料的建单时快照。测试分类和所属处理组均须启用。客户端不能指定提交人、角色、处理组、处理人、状态或问题编号。

重复建单以会话编号为准。请求仍须通过字段结构校验，随后返回原工单，不用新请求覆盖标题、分类等字段，也不重新要求原分类仍有效。工单已关闭或撤销时，旧会话重试仍返回旧单。再次报障调用新会话接口并传旧单编号，再对新会话建单。只允许关联本人终态旧单，非终态返回 409，外部调用方请求编号与消息去重仍后置。

### 数据、事务与后续契约

- app/tickets.py 实现 APIRouter，由 create_app 挂载。错误沿用 detail.code、detail.message 格式，未登录 401，缺少提交角色 403，无效分类或字段 422，旧单非终态 409。不存在和不可访问记录统一返回相同 404，存储暂不可用沿用 503。
- schema v2 增加 conversations、tickets、ticket_history 及查询索引。v0 建库先建立原 v1 表，再迁移至 v2。v1 向前迁移、表结构及版本号在同一事务内完成，重复启动保留数据，失败整体回滚，高于 v2 的库拒绝启动。
- conversations 保存所有者、旧单关联和创建时间。tickets.conversation_id 为 UNIQUE，并通过 `(conversation_id, submitter_id)` 复合外键保证工单归属会话所有者。旧单关联保存在 conversations.previous_ticket_id，列表和详情均返回该字段。
- tickets 保存分类、建单时处理组、标题描述、提交人资料快照、状态、当前 assignee_id、version、created_at、updated_at 和 closed_at。状态值为 pending_assignment、pending_acceptance、in_progress、awaiting_confirmation、closed、cancelled。初始 pending_assignment、version 为 1、处理人和 closed_at 为空。时间使用 UTC Unix 秒。
- issue_id 是可空扩展字段，T02 不接受调用方写入。问题模块接入时另行迁移并建立实际关联约束。
- 建单在 `BEGIN IMMEDIATE` 内检查本人会话、已有工单、旧单终态和分类，再保存工单与初始历史，提交成功后返回。写锁序列化同一库内并发请求，UNIQUE 约束兜底。失败保留原先已单独成功创建的空会话，回滚本次工单和历史，允许原会话重试。
- ticket_history 保存 action、actor_id、from_status、to_status、created_at，初始 action 为 created，from_status 为空。初始历史和工单时间相同。后续阶段扩展动作、处理记录和结果字段时使用兼容迁移。T03 起每个状态动作须同步更新 version、updated_at 与历史，并自行落实条件更新及并发冲突处理。
- `ticket_visibility(user)` 返回 SQL 条件与绑定参数，列表、总数和详情共用。submitter 查看本人提交，handler 查看当前分配，dispatcher 查看自身授权的有效处理组，叠加角色取并集。manager、config_admin 只因其另有 submitter 角色可看本人单，不因统计或配置范围扩大工单访问。handler 的组成员范围用于后续分派资格，查看权限按当前分配判断。
- 工单详情历史对所有有工单查看权限者公开。当前不提供通用状态修改、分派或关闭接口。T03 沿用上述查看规则，改派后原处理人只在还满足其他有效角色权限时可继续访问。

### T02 验证证据与边界

2026-11-06 执行以下命令，共 20 项通过，耗时约 12.5 秒。数据库迁移和共享应用入口影响基础功能，因此本次同时执行既有 12 项基础测试与新增 8 项 T02 测试。基础测试仅适配 schema 版本预期并抽取已有 HTTP 夹具，没有增加测试依赖。

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

新增验证使用独立临时 SQLite 库及真实回环 HTTP，覆盖以下内容。

- 本人会话、可信提交人和资料快照、初始状态与历史、重启保留、旧分类失效后重复返回原单。
- 必填缺失、空白、超长、伪造身份及任意状态字段拒绝，分类不存在／停用、处理组停用和会话越权拒绝。失败后工单及历史为零。
- 全部新入口未登录拒绝，提交角色被收回后禁止创建会话。
- 两员工隔离，分派组权限，处理人仅看当前分配，主管和配置管理员无额外内容权限，叠加本人权限、分页总数与详情一致、授权范围即时收回、不可访问与不存在响应一致。
- 8 路同时对一个会话提交，恰好一个 201、七个 200，全部返回同一工单，库中恰好一单和一条初始历史。
- 测试触发器使历史写入失败，接口返回 503，工单和历史整体回滚，删除触发器后原会话重试成功。
- v1 原有账号、登录会话、角色、组、分类及范围保留，重复初始化可用，迁移中途表名冲突回滚新增表及版本号。
- closed 与 cancelled 旧单通过明确测试夹具设置，验证新会话新单保留旧单关联，跨人关联拒绝，旧会话仍返回原单。处理人分配及改派同样通过测试夹具设置，仅验证查询权限。

另通过真实命令行 `python -m uvicorn app.main:app --host 127.0.0.1 --port <临时端口>` 启动默认库，验证健康检查、OpenAPI、新接口挂载、测试账号登录、权限过滤列表和退出。确认默认库实际 v1 → v2、7 个账号编号／用户名／启停状态保留，未生成业务测试单，验证进程已停止。

终态与分派夹具不代表 T03／T04 动作入口已完成，T06 须补真实入口流程。正式身份、企微接入、通知、问题记录模块、界面与部署尚未验证。当前接续 T03。


## T03 分派、接单、改派与公开处理记录

2026-11-06 按用户“开启t03”实施，见 N21。用户确认 N22 改派规则。继续采用既有启动方式、认证、错误格式和工单查询权限。默认库已由实际 CLI 从 schema v2 迁移至 v3，新增一个 handler_backup 本地测试账号，现有账号共 8 个，工单数仍为 0。

### 运行与动作契约

已有目录执行 `python -m app.seed` 可迁移数据库并补齐新增测试账号，已有账号及人工配置保留。实际命令使用 `.\.venv\Scripts\python.exe`。正常服务启动同样自动迁移表结构，但不会创建账号。新增 handler_backup 与 handler 同属 test-it，初始密码沿用上文测试密码。可用 test-office 工单在两者之间演练改派，handler_other 继续属于 test-admin。

以下动作均需要登录，JSON 请求拒绝额外字段。每个动作必填正整数 expected_version，使用最近读取工单的 version。成功返回 200 及更新后的工单，详情 history 继续由 GET 接口读取。

| 方法与路径 | 请求字段与权限 |
| --- | --- |
| GET /api/v1/support-groups/{group_id}/handlers | 授权组内分派人员读取有效处理人 id、display_name |
| POST /api/v1/tickets/{id}/assignments | expected_version、assignee_id。授权组内分派人员，待分派 → 待接单 |
| POST /api/v1/tickets/{id}/accept | expected_version。当前指定且仍有 handler 角色的处理人，待接单 → 处理中 |
| POST /api/v1/tickets/{id}/reassignments | expected_version、assignee_id、reason。授权组内分派人员，待接单或处理中 → 待接单 |
| POST /api/v1/tickets/{id}/notes | expected_version、note。当前处理人，仅处理中可添加公开进展备注 |

分派与改派的目标必须为启用账号，具有本工单处理组内有效 handler 成员范围。首版保持工单原处理组，不提供跨组转移。改派目标须与当前处理人不同。reason、note 去除首尾空白后须为 1～10000 字符。备注由当前处理人填写，作为历史追加保存，每次追加也增加版本，不提供编辑删除入口。该限制为首版工程选择。

工单查看沿用 ticket_visibility 的角色并集。改派后原处理人立即失去当前分配带来的权限，若其同时是提交人或有有效分派范围，仍可按该独立角色访问。所有有工单查看权限者均可读取公开备注和分派、改派历史。

不可访问或不存在返回相同 404。可访问但动作角色不足返回 403。版本过期返回 409 version_conflict，状态不允许返回 409 invalid_ticket_state。无效处理人为 422 invalid_assignee，相同处理人为 422 same_assignee，字段错误沿用 422 invalid_request。调用方收到版本冲突后重新读取工单并由操作者决定是否重试，不能盲目递增版本重放。改派使原处理人失去访问权时，其竞争动作返回 404。锁等待超时等存储暂不可用沿用 503，可先重新读取状态。

### 数据与事务契约

- schema v3 在 tickets 追加可空 assigned_at、accepted_at，在 ticket_history 追加可空 from_assignee_id、to_assignee_id、note。迁移与 user_version 更新在同一写事务中，v0／v1／v2 均可向前初始化，已有数据保留。旧历史新增字段为空，旧单缺失的动作时间保留为空，不补造历史。
- assigned_at 表示最近一次分派或改派时间，accepted_at 表示本次分派周期的接单时间。改派更新 assigned_at 并清空 accepted_at，下一位处理人接单时重新记录。此前各次动作时间保留在 history.created_at，时间仍为 UTC Unix 秒。
- 动作通过函数级 mutation_user 依赖在 BEGIN IMMEDIATE 获得写锁后重新加载可信身份、启停和权限，在同一连接内校验当前状态与版本，再以 WHERE id = ? AND version = ? 条件更新。每次成功增加 version，更新 updated_at，同步写历史。依赖在 HTTP 成功响应发送前提交，失败整体回滚，连接随后关闭。
- 新历史 action 为 assigned、accepted、reassigned、note_added，均记录 actor_id、前后状态、前后处理人和时间。改派原因及备注使用 note 保存。初始 created 历史保持原契约。
- 并发动作共享同一版本时至多一个成功。第二个请求重新读取写锁内最新状态后返回可处理冲突或权限失效，不产生第二条成功历史。未新增客户端请求编号，响应丢失后用 GET 核对状态、版本与历史，旧版本重试不重复执行动作。
- T04 继续复用当前身份、查看权限、写事务、版本条件更新和历史原子提交。处理结果轮次、员工确认、撤销及其权限需要按 T04 范围扩展，不能用通用状态修改绕过业务动作。

### T03 验证证据与边界

2026-11-06 执行 `.\.venv\Scripts\python.exe -m unittest discover -s tests -v`，27 项通过，约 21.6 秒。涉及共享迁移与认证事务，因此包含既有 20 项及新增 7 项真实回环 HTTP 用例。新增测试覆盖以下内容。

- 分派、接单、公开备注、待接单与处理中改派、新处理人重新接单、重启保留、提交人查看完整历史和原处理人权限收回。
- 新入口未登录与越权拒绝，字段及版本校验，缺失／停用／无角色／跨组／成员范围缺失目标拒绝，非法状态、相同目标和空白内容拒绝。
- 同版本并发接单、接单与改派竞争、两次改派竞争只成功一次，状态、版本、负责人和历史一致。
- 分派、接单、备注、改派分别注入历史写入故障，返回 503，工单及历史整体回滚，同版本正常重试成功。首轮故障夹具曾以 IntegrityError 触发通用 500，随后改用项目既有的 OperationalError 故障注入方式，复验通过。
- 分派范围和处理角色收回后，已有令牌失去动作权限。
- v2 已有真实结构工单与历史保留、重复迁移可用，迁移中途字段冲突整体回滚，版本号保持 v2。既有测试继续覆盖 v1 迁移与新版本保护。

随后为本地手工演练新增默认种子账号 handler_backup，调整动作测试使用此账号，执行 `python -m unittest tests.test_ticket_actions tests.test_foundation.FoundationTests.test_test_seed_is_atomic_and_non_destructive tests.test_foundation.FoundationTests.test_newer_schema_is_rejected_without_rewriting -v`，9 项通过，约 9.7 秒。扩展既有种子用例验证七账号安装补齐一账号且保留人工修改后，单独重跑该用例通过，约 2 秒。以上命令均使用本项目 .venv 解释器。

另通过真实 `python -m app.seed` 初始化默认库和 `python -m uvicorn app.main:app` 临时回环 CLI 启动，验证健康检查、OpenAPI 新路由、分派人员登录、同组候选处理人列表及退出。默认库实测由 v2／7 账号／0 工单变为 v3／8 账号／0 工单，验证服务已关闭。

待确认、关闭、撤销状态的拒绝检查仍使用明确测试夹具，其真实动作属于 T04，T06 需补完整界面流程。正式身份、通知、跨组转移、界面与生产部署未验证。当前接续 T04。

## T04 处理结果、员工确认与撤销

2026-11-06 按用户“恢复任务状态并且开启4”实施，见 N23。用户明确选择当前处理人审批撤销申请，见 N24。默认库已通过实际 Uvicorn CLI 启动从 v3 迁移至 v4，8 个账号的编号、用户名及启停状态保留，工单数仍为 0。启动与账号使用方式沿用前文，临时验证服务已关闭。

### 动作接口

以下动作均需 Bearer 登录、正整数 expected_version，拒绝额外字段。成功返回 200 及更新工单。操作后使用 GET /api/v1/tickets/{id} 读取完整 history、按轮次排序的 results 和按持久化 sequence 排序的 cancellation_requests。动作本身返回的工单不包含这些明细数组。

| 方法与路径 | 请求字段与权限 |
| --- | --- |
| POST /api/v1/tickets/{id}/results | expected_version、result。当前处理人，仅处理中，提交结果进入待员工确认 |
| POST /api/v1/tickets/{id}/confirmations | expected_version、result_round、outcome。仅对应提交人，待员工确认时确认本轮结果，outcome 为 unresolved 则退回处理中，为 resolved 则关闭 |
| POST /api/v1/tickets/{id}/cancel | expected_version、reason。仅对应提交人，待分派或待接单且从未进入处理阶段时直接撤销 |
| POST /api/v1/tickets/{id}/cancellation-requests | expected_version、reason。仅对应提交人，进入过处理阶段后可申请撤销，包含改派后的待接单状态，保持原状态 |
| POST /api/v1/tickets/{id}/cancellation-requests/{request_id}/decision | expected_version、decision、reason。仅当前处理人，decision 为 approved 或 rejected。通过进入已撤销，驳回保持当前工单状态 |

result 和各类 reason 去掉首尾空白后须为 1～10000 字符。确认请求必须同时匹配工单版本和当前结果轮次。旧版本返回 409 version_conflict，当前版本带旧轮次返回 409 result_round_conflict。重复确认及重复审批不会追加成功历史。版本与状态检查沿用 T03，调用方收到冲突须先重新读取。

仅对应提交人且仍具有 submitter 角色可确认、撤销或申请。审批需要 handler 角色及当前 assignee_id。分派人员的组权限不会自动获得审批权。改派后原处理人失去当前分配带来的查看和审批权限，新处理人可在待接单、处理中或待员工确认时处理未决申请。角色叠加时，独立查看权限继续按原规则生效。

### 数据和工程选择

- schema v4 添加 tickets.result_round、result_submitted_at、confirmed_at、cancelled_at，沿用已有 closed_at。ticket_history 添加 result_round、cancellation_request_id。新增 ticket_results 与 cancellation_requests，迁移及版本号更新在同一事务中完成，失败回滚。v0～v3 可向前初始化，重复启动保留数据。
- 旧单 result_round 默认 0，新增时间为空，原历史追加字段为空。保留原有时间和历史，不补造结果或确认记录。
- ticket_results 以工单与 round 为复合主键，保存处理人、正文、提交时间、确认结果、确认人及确认时间。每次提交增加轮次，历史关联该轮次。员工未解决后继续处理，下一次提交结果形成新轮次。结果保存在详情 results 中，提交人可查看全部轮次。
- tickets.result_submitted_at 为最近一次结果提交时间，confirmed_at 为该轮确认时间，新轮次提交时清空 confirmed_at。只有 resolved 确认写入 closed_at，关闭不依赖评价。cancelled_at 用于直接撤销或审批通过，撤销不写 closed_at。时间均为 UTC Unix 秒，历史保存每次动作时间。T05 从 closed_at 计算评价窗口。
- 工程选择为每单最多一条 pending 撤销申请，通过部分唯一索引保证。再次申请返回 409 cancellation_pending，驳回后可重新申请。每条申请保存原因、申请人和时间，以及审批人、审批原因和时间。审批原因统一必填，已处理申请返回 409 cancellation_decided。
- 申请 pending 期间工单继续原业务流程。改派时申请保留并交由新当前处理人审批。确认关闭或直接撤销时，尚待处理的申请变为 superseded，并保存终态操作者、时间及“工单已结束”原因。approved 和 rejected 保留原结果。此处为首版工程选择，避免终态遗留可审批申请。
- 撤销申请使用 UUID 对外编号及整数 sequence 保存创建顺序，避免同秒多次申请因 UUID 排序颠倒。新历史动作为 result_submitted、confirmed_unresolved、confirmed_resolved、cancelled、cancellation_requested、cancellation_approved、cancellation_rejected，均沿用操作者、状态、负责人和时间契约。申请与审批历史通过 cancellation_request_id 关联具体记录。
- 所有新增写动作继续使用锁内身份重验、BEGIN IMMEDIATE、version 条件更新及发送响应前提交。结果、申请、确认或审批记录与工单和历史共用同一事务，失败整体回滚。同版本并发至多一次成功，另一次收到冲突。

### 验证证据与边界

2026-11-06 首轮执行 `.\.venv\Scripts\python.exe -m unittest tests.test_ticket_resolution -v`，7 项中 6 项通过，发现同秒申请排序导致测试取到旧申请。已增加持久化 sequence 并修复排序。随后执行以下命令，34 项全部通过，耗时约 45.1 秒。共享迁移及动作持久化函数变更影响既有身份和业务入口，因此同时验证已有 27 项用例及新增 7 项。

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

新增验证使用临时独立数据库与真实回环 HTTP，覆盖以下内容。

- 首轮未解决回退、第二轮结果、旧版本和旧轮次确认拒绝、重复确认、关闭时间与确认时间一致、全部结果及历史公开给提交人。重启后仍保持待确认，确认关闭后真实入口创建关联新会话和新单。
- 待分派与待接单直接撤销、处理中直接撤销拒绝、处理中与待确认申请、重复申请、驳回后再次申请、当前处理人批准、关闭时未决申请结束，终态动作拒绝。
- 未登录、其他员工、处理人与提交人互相越权、分派人员审批越权、正文与原因空白／超长、布尔版本／轮次、额外字段拒绝。改派后旧处理人审批拒绝，当前处理人角色收回立即失权。
- 同版本两次确认、确认关闭与撤销审批竞争、两次撤销申请竞争均恰好一次成功，版本、状态、历史和申请结果一致。
- 结果提交、未解决确认、申请、审批驳回／通过、解决关闭、直接撤销分别注入历史写入故障，返回 503，工单、结果、申请及历史整体回滚，同版本重试成功。另外在结果明细写入时注入故障，验证已执行的工单更新与历史同样回滚。
- v3 真实结构中的账号、会话、已接单工单及历史迁移后保留，新字段默认值正确，重复初始化可用。迁移中途字段冲突整体回滚，原库保持 v3。既有 v1／v2 迁移及高版本保护用例同步通过。

另使用实际 `python -m uvicorn app.main:app` 临时回环 CLI 启动默认库，验证健康检查、五个新路由 OpenAPI 挂载、测试登录、权限列表与退出，实测默认库 v3 → v4、8 个账号保留、0 工单。验证进程已停止。测试未引入新依赖。

T04 交付时已具备上述 API 能力，评价与统计由后续 T05 实现，界面全流程留待 T06。正式身份、通知、长期未确认的人工处置、生产部署未验证。2026-11-06 后续恢复对话中，用户确认 T05 评价截止口径及统计授权范围，见 N25～N26 和 requirements.md。该次规则确认仅更新文档，未运行测试。

## T05 评价与基础评价统计

2026-11-06 按用户“开始t05吧”实施，见 N27。截止时刻及统计权限按 N25～N26。默认库经真实 Uvicorn CLI 启动由 schema v4 迁移至 v5，8 个账号的编号、用户名与启停状态保留，工单数仍为 0。临时验证服务已停止。

### 接口与评价窗口

- `PUT /api/v1/tickets/{id}/evaluation` 创建或修改评价，请求为正整数 expected_version、rating 和可选 reason。rating 为 good、neutral、bad，分别对应好评、中评、差评。reason 去掉首尾空白后最多 10000 字符，中差评原因必填，好评空原因保存为空。拒绝额外字段、布尔版本及无效等级。
- 仅当前仍有 submitter 角色的对应提交人可评价，且工单必须为 closed。依次检查可见性、本人权限、版本、状态及窗口。旧版本返回 409 version_conflict，到期返回 409 evaluation_locked，中差评缺少原因返回 422 evaluation_reason_required。成功返回更新工单，调用方重新读取详情取得评价及历史。
- 从员工确认解决写入的 closed_at 开始可评价。按北京时间计算，关闭日不计，从次日起计算七天，第七天结束时到期。例如北京时间 11 月 6 日任意时刻关闭，11 月 14 日零时起锁定。实现使用标准库固定 UTC+8 时区，截止时间转换为 UTC Unix 秒，与已有时间字段一致。
- 到期锁定由服务端在持有写锁后检查，即使到期命令尚未执行也拒绝主动评价。自动结果始终锁定。已有主动评价到期保留原等级和原因。
- `GET /api/v1/tickets/{id}` 沿用既有可见性，追加 evaluation、evaluation_history、evaluation_deadline_at、evaluation_locked。未关闭或缺少关闭时间的历史工单无评价截止时间且锁定，自动处理跳过这类记录。提交人、当前处理人和授权分派人员可按原范围查看评价和全部修改记录。

### 到期执行与数据契约

在项目根目录执行以下命令。数据库选择沿用 IT_ADMIN_DATABASE 环境变量与默认 data/backend.sqlite3。

```powershell
.\.venv\Scripts\python.exe -m app.evaluations
```

- 首版采用本地一次性命令作为到期执行入口。每次处理当前已到期、已关闭且尚无评价的工单，为其生成 automatic 来源的 good。命令可定期调用，界面演练可手工调用。本次未配置操作系统计划任务或常驻定时执行器，日常到期写入依赖定期执行该命令。
- 每批最多 100 单，在 BEGIN IMMEDIATE 事务内重新采样时间并查找待处理记录，逐批提交直至无待处理记录。失败回滚当前批次，已提交批次保留，再次调用继续处理。重复或多进程并发执行不会重复评价。已有主动或自动结果均跳过。
- schema v5 新增 ticket_evaluations 和 evaluation_history，以及关闭时间和评价历史索引。每单只有一份当前评价，每次成功修改保留快照。自动 actor_id 为空，来源明确为 automatic。主动评价保存真实提交人，来源为 active。独立评价历史支持系统事件，详情通过 evaluation_history 返回。
- 主动入口复用 ActionUser 的锁内身份重验，主动与自动写入共享持久化函数，采用工单 version 条件更新。评价、版本递增、updated_at 及评价历史在同一事务中提交。保持 closed_at、确认结果、主状态及既有工单历史，评价动作记录在独立评价历史中。
- created_at 为首次评价实际执行时间，updated_at 为最近一次修改时间，自动评价时间为命令实际执行时间。evaluation_deadline_at 始终从 closed_at 推导。v0～v4 可向前迁移，迁移失败整体回滚，重复初始化保留数据。

### 统计契约与工程口径

- `GET /api/v1/evaluation-statistics` 仅 manager 角色访问。默认汇总当前 manager 授权的有效处理组，可使用 group_id 限定其中一组，越范围返回 403。无授权组时返回零计数。该角色的统计权限独立于工单详情查看权限。
- 首版采用授权组内全量已关闭且 closed_at 非空的工单为分母，含评价窗口内的工单。撤销、待确认及其他未关闭工单排除。每单以最新评价计数，修改记录不重复计入。
- 返回 active 和 automatic 各自的 good、neutral、bad 计数，active_total、automatic_total、closed_total、unevaluated_total、overdue_unevaluated、group_ids 和 as_of。overdue_unevaluated 单列已到期但命令尚未补写的数量，统计读取不会写入评价。
- participation_rate 为 active_total / closed_total，取值 0～1，分母为 0 时返回 null。分子为主动评价工单数。统计的两次查询使用同一读取事务，计数保持同一快照。此处为首版基础统计工程口径，后续时间筛选及高级报表按需求分期。

### T05 验证证据与边界

新增 tests/test_evaluations.py，沿用独立临时数据库和真实回环 HTTP 夹具，无新增依赖。首轮执行 `.\.venv\Scripts\python.exe -m unittest tests.test_evaluations -v`，9 项全部通过，约 19.8 秒。随后完善自动结果锁定保护与自动处理重试验证，并执行以下命令。共享迁移、权限接口和详情返回有变更，因此覆盖既有 T01～T04 用例及新增用例。

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

43 项全部通过，约 65.1 秒，覆盖以下内容。

- 真实流程关闭后创建、修改和重启读取评价，关闭时间保持原值，修改历史、等级、原因、来源及版本一致。
- 本人权限、处理人和其他员工越权、角色即时收回、未登录、非法状态、原因空白或超长、额外字段和布尔版本拒绝。
- 北京时间日初、日末、跨月、跨年、闰年截止计算。通过替换模块内时间对象控制测试时钟，验证截止前一秒可修改、截止瞬间锁定，自动评价同一边界生效，已有主动差评保持原结果。
- 两次同版本主动评价、主动评价与自动到期、两个到期执行者竞争。每单恰好一次成功持久化，版本及历史一致。主动作和到期命令在竞争测试中分别采样截止前一秒及截止瞬间，断言结果属于主动成功且自动跳过，或自动成功且主动版本冲突。
- 注入评价历史写入故障，HTTP 返回 503，主动和自动写入的当前评价及版本均回滚，解除故障后可重试。
- manager 授权组过滤、非管理角色和越组拒绝、组权限及角色收回立即生效，主动／自动分列、未评价与到期积压、参与率分母及零分母。
- v4 真实结构迁移保留账号、会话、已关闭工单及原历史，重复初始化成功，迁移表名冲突整体回滚。既有 v1～v3 迁移与高版本拒绝同步通过。
- 子进程通过实际 `python -m app.evaluations` 处理到期夹具，首次新增一条、再次零条，撤销工单排除。

随后为详情补齐“已生成自动评价在系统时钟回拨后仍显示锁定”的一致性保护，定向执行 `tests.test_evaluations.EvaluationTests.test_automatic_boundary_repeat_and_existing_result`，1 项通过，约 2.6 秒。

另以实际 `python -m uvicorn app.main:app` 临时回环 CLI 启动默认库，验证健康检查、新评价 PUT 与统计 GET 的 OpenAPI 挂载、主管登录、test-it 范围统计及退出。确认 schema v4 → v5，8 个账号与 0 工单保留。停止进程后实际运行到期命令，新增自动评价 0 条。临时服务已停止。

当前 T05 后端能力已完成。界面、界面端到端联验及运行中的定期到期调度留待后续安排。正式身份、通知、差评复核、生产部署和真实七天等待未验证。T06 可复用上述接口与 CLI，通过受控时间验证到期流程。

## T06 简易界面与首版流程联验

2026-11-06 按用户“开始执行吧”实施，见 N28。现有 FastAPI 同源提供 `GET /` 和 `/static/`，界面文件为 app/static/index.html、app.js、app.css。沿用前文启动命令，浏览器打开 http://127.0.0.1:8000/。本阶段无新增依赖和数据库迁移。账号及操作顺序见根目录 README。

### 界面和工程选择

- 使用原生 HTML、CSS、JavaScript，以现有真实 API 完成登录退出、工单列表与分页、建单重试、关联旧单、详情、分派改派、接单、公开备注、处理结果、员工确认、撤销申请审批、评价及主管授权组统计。
- 登录后从 `/api/v1/me` 读取可信角色和范围，结合工单状态、提交人和当前处理人展示动作，所有请求仍经过后端权限检查。配置管理员在本界面使用其已有提交人能力，配置维护能力按后续范围推进。
- Bearer 令牌、当前工单和建单会话仅保存在页面内存。退出及 401 清理页面会话与表单，页面刷新需重新登录。同一浏览器不同标签可分别登录不同账号。跨账号业务动作通过手工刷新工作台获取最新状态。
- 建单首次提交前创建会话，失败后保留已收到的会话编号以便重试，成功后继续提供同会话重试按钮。其他报障使用新会话，终态详情提供关联旧单建单入口。页面刷新会丢弃内存中的建单草稿及会话引用，已成功建单可从列表核对。
- 写动作携带当前详情的 expected_version，结果确认另带 result_round。409 后重新读取详情和列表、提示用户核对后重新填写动作，不自动重放旧操作。界面请求期间阻止重复交互，15 秒请求超时后提示刷新核对结果。详情读取失败时清除旧动作视图。
- 用户内容通过 textContent 展示。界面及静态资源启用同源 CSP、nosniff 和 no-store，保留 `/docs` 所需脚本加载行为。时间统一按北京时间显示。

### HTTP 和脚本验证

新增 tests/test_interface.py 的两项测试，验证页面与资源、响应头、Swagger 文档可用性、API 仍需认证和静态目录不能读取应用源码。复用既有真实回环 HTTP／独立数据库夹具，执行以下针对性验证。

```powershell
New-Item -ItemType Directory -Force data/t06-temp | Out-Null
$env:TEMP = (Resolve-Path data/t06-temp).Path
$env:TMP = $env:TEMP
.\.venv\Scripts\python.exe -m unittest tests.test_interface tests.test_ticket_actions tests.test_ticket_resolution tests.test_evaluations -v
node --check app/static/app.js
```

25 项测试通过，约 48.2 秒。覆盖新增界面资源以及既有分派处理、结果确认、撤销、评价的权限、版本、并发竞争、故障回滚及迁移检查。JavaScript 语法检查退出码为 0。首次测试因沙箱系统临时目录访问限制在 setUpClass 失败，没有形成通过结果；改用项目内临时目录后上述测试正常完成。本次未重跑完整 43 项业务回归。

### 真实浏览器联验

使用独立 `data/t06-browser.sqlite3` 创建 8 个测试账号，临时 Uvicorn 仅监听 127.0.0.1。初始沙箱服务的跨进程回环访问超时，改用经工具批准的本机临时服务及新浏览器标签后访问成功。通过浏览器表单完成以下流程。

- submitter 创建“测试办公系统”工单，同会话重试仍为 1 张工单。描述中的 HTML 标签按原文显示。
- dispatcher 分派，handler 接单、添加公开备注、提交第一轮结果，submitter 确认未解决退回，handler 再次提交，submitter 确认第二轮已解决并关闭。详情正确显示两轮结果、确认结果及操作历史。
- submitter 创建中评，空原因在界面被拒绝，填写原因后成功；随后修改为好评，详情保留两次评价记录。
- 已关闭工单关联新会话新单，直接撤销后再关联新会话新单。新单与旧单编号不同，详情保留 previous_ticket_id。
- 处理中申请撤销，dispatcher 改派回待接单并保留申请。原 handler 刷新后列表移除该单、详情返回不可访问。handler_backup 登录后驳回申请、接单，submitter 再次申请，由新当前处理人批准撤销。申请时间、审批原因及两次申请结果正确展示。
- dispatcher 使用旧版本改派收到 version_conflict，界面重新读取到待确认状态并提示核对，旧动作未被重放。
- 另一提交人登录可见 0 张工单，页面刷新回到登录入口，退出换账号后旧详情和草稿清除。最终重载最新脚本后登录、建单入口、列表及评价详情可操作，浏览器控制台未观察到 error 或 warn。
- 另从界面完成一张工单的建单、分派、接单、处理、确认关闭，保持未评价。仅在独立演练库将该单 closed_at 调整为当前时间前八天，作为到期夹具，随后通过实际 `python -m app.evaluations` 首次新增 1 条、重复执行新增 0 条。界面刷新显示“好评 · 到期自动好评”和“已锁定”，评价按钮消失。
- supervisor 统计显示 test-it 组已关闭 2 单、主动评价 1 单、自动好评 1 单、未评价 0 单、参与率 50.0%，主动与自动分列。越权和真正并发的代表性验证由上述 HTTP 测试完成。

演练库保留 4 张测试工单，其中 2 张关闭、2 张撤销。到期夹具只修改测试单 closed_at，故该单关闭时间早于其创建和操作历史，此记录仅用于受控到期联验。默认库已只读核实为 schema v5、8 个账号、0 工单。两次临时服务进程均已退出。

如需查看保留的演练结果，先在当前 PowerShell 设置 `$env:IT_ADMIN_DATABASE = 'data/t06-browser.sqlite3'` 再按正常命令启动。恢复默认库使用 `Remove-Item Env:IT_ADMIN_DATABASE -ErrorAction SilentlyContinue`。该环境变量也决定到期命令操作的数据库。

### 完成边界与后续

T01 至 T06 首版本地测试范围已完成。真实七天等待、正式身份／企微接入、通知、附件、配置维护、差评复核、复杂 SLA、生产部署及运行中的定期到期调度仍待后续安排。当前到期写入依赖定期调用已有命令。本次浏览器验证为桌面视口，移动端和其他浏览器未专项验证。当前目录未初始化 Git，变更由实际文件和以上执行证据交接。

## 一键启动入口

2026-11-06 按用户要求增加根目录 `启动服务.cmd`，使用当前目录旁的 .venv 运行 `python -m app.launcher`。入口自动切换项目工作目录，兼容路径中的空格，缺失虚拟环境或启动失败时显示信息并暂停窗口。启动器预先绑定本机 8000 端口并将同一 socket 交给 Uvicorn，端口占用时返回失败。服务启动就绪后调用默认浏览器打开首页；浏览器未打开时显示手动访问地址。控制台显示实际数据库路径，按 Ctrl+C 可停止服务。数据库选择沿用既有 IT_ADMIN_DATABASE 约定。

执行 `python -m unittest tests.test_launcher -v`，使用项目 .venv 和项目内 TEMP／TMP，2 项测试通过，约 2.2 秒。真实 Uvicorn 在独立临时库启动，就绪回调通过真实 HTTP 读取首页后正常关闭；浏览器打开调用用测试替身承接，未验证操作系统默认浏览器弹窗。另验证端口占用返回失败，以及通过真实 cmd.exe 从含空格目录执行批处理时正确提示虚拟环境缺失并返回 1。测试服务已退出。本次未重跑业务回归。

## 测试账号免密码登录

2026-11-06 按用户要求调整，见 N29。本节为当前本地测试登录契约。页面使用账号下拉框与“进入工作台”，从 `GET /api/v1/auth/test-accounts` 获取启用的测试账号用户名及显示名称。空库提示先初始化测试数据，初始化仍使用原 seed 命令。

`POST /api/v1/auth/login` 的 password 变为可选。只提交 username 时，账号必须启用，用户名属于 app/seed.py 的 USERS，且持久化编号为对应的 `test-{username}`。自建账号、编号不匹配账号、停用和不存在的账号均拒绝免密进入。显式提交 password 的已有调用继续校验密码。登录成功后仍签发八小时 Bearer 会话，退出撤销当前令牌，角色、范围和账号状态在业务请求中从数据库读取。数据库结构及存量账号密码字段沿用已有表示。

新增 tests/test_passwordless_login.py，覆盖八个测试账号选择登录及退出、列表字段与禁用过滤、自建及错配身份拒绝、额外角色字段拒绝和数据库权限收回。由于修改涉及认证入口，使用项目内 TEMP／TMP 执行完整 `python -m unittest discover -s tests -v`，50 项中 49 项通过，约 53.7 秒。唯一失败为启动器测试，原因是先前已导入 app.main 时 Uvicorn 复用模块级应用，未按测试中随后指定的数据库环境变量重新创建实例。启动器改用 `app.main:create_app` 工厂后，定向重跑 `python -m unittest tests.test_launcher -v`，2 项通过，约 1.9 秒。其余已通过业务用例未重复执行。`node --check app/static/app.js` 通过。

真实浏览器在独立演练库验证下拉框、提交人免密进入及退出、切换主管并读取授权统计，截图见本次交付。临时服务已退出。此身份选择方式用于当前本地测试阶段，正式身份接入仍按后续需求实施。


## 2026-11-06 调试修复增量

用户要求恢复并调试其通过独立临时库 HTTP 复现的三个问题，本次实施修复与必要验证。

- 种子新增 dispatcher_admin，具有 test-admin 的 dispatcher 范围。重新执行 `python -m app.seed` 会为已有八账号测试库补齐该账号，已有账号及人工配置继续保留。普通服务启动仍只迁移结构。README 已补充账号用途。默认库本次未读取或写入，使用默认库前需执行上述初始化命令以取得新账号。
- 撤销资格按是否进入过处理阶段判断。API 工单查询及动作响应新增计算字段 cancellation_requires_approval，综合当前状态、accepted_at、结果轮次及历史前后状态。改派清空本轮 accepted_at 后，历史仍保留审批要求，兼容既有 v5 工单，schema 保持 v5。直接撤销返回 409 cancellation_approval_required，改派后的待接单工单可新建撤销申请，由新当前处理人审批。未进入处理阶段的改派工单仍可直接撤销。页面入口同步使用该字段。
- 建会话及建单复用 mutation_user 的写事务，在 BEGIN IMMEDIATE 后读取当前会话、账号与角色，并在响应前提交。提交人角色检查、业务写入及历史保持同一锁内，避免锁前身份失效后仍然写入。

新增三项 HTTP 回归用例，分别覆盖行政建单到分派接单、结果确认关闭，处理前后改派的不同撤销资格及重启、新当前处理人审批，以及建会话／建单在锁前暂停后账号停用、角色收回、会话撤销的六组竞争场景。竞争场景确认 401／403 且会话、工单、历史数量无新增。既有种子用例增加从八账号补齐行政分派账号且保留人工配置的检查。

验证全部使用独立临时库。执行 `python -m unittest discover -s tests -v` 共 53 项，新增三项通过，49 项通过，4 项因新增账号数或 API 计算字段与持久化行对比断言需要适配。修订断言后，定向执行迁移、免密登录、种子等 7 项，6 项通过，剩余 v2 迁移用例在补齐计算字段排除项后单独复验通过。全部 53 项均已取得通过结果，最终断言调整后未重复整套执行。`node --check app/static/app.js` 通过。

浏览器使用独立 `data/debug-browser.sqlite3`，共九个测试账号、两张测试单。通过页面完成行政默认分类建单、退出切换 dispatcher_admin 并成功分派。另一张 IT 单通过真实 HTTP 准备接单与改派状态，再通过页面验证提交人显示申请撤销、成功申请、新当前处理人 handler_backup 在待接单状态批准，页面显示已撤销及已批准申请。浏览器未重复全部 T06 流程。首次沙箱回环连接超时，经批准以本机临时服务重试成功。临时服务已停止。


## 企业服务台界面改造

2026-11-09 用户明确授权按讨论方案动手改造。沿用现有原生前端，采用蓝灰配色、侧边导航、紧凑顶栏和表格布局。新建工单与详情使用原生 dialog 模态抽屉，支持键盘退出及关闭后保留当前建单草稿。详情分为基本信息、处理与评价、流转记录。导航按既有角色显示工单与主管评价汇总，工单页范围仍由后端既有可见性规则决定。

### 查询契约

GET /api/v1/tickets 保留原有分页参数及响应结构，新增以下可选条件。

- q 最长 200 字符，去除前后空白后匹配标题子串或完整工单编号。标题对 SQLite lower 支持的字符忽略大小写。百分号、下划线按普通字符匹配。
- status 仅接受现有六种工单状态。
- service_system_id 最长 128 字符，按运维系统编号精确匹配。
- 查询条件与原权限谓词通过 AND 组合，列表和筛选后总数在同一读取事务中计算，分页仍为创建时间倒序并以编号消除同秒歧义。省略查询条件时保持原有行为。

无新增依赖和 schema 迁移。页面仍通过 textContent 显示用户输入，使用现有 Bearer 会话、expected_version、result_round 和后端权限检查。成功提示六秒后隐藏，错误提示保留至下一次提示或关闭抽屉。

### 验证证据与边界

使用现有 .venv 和项目内 TEMP／TMP 执行以下命令。

```powershell
.\.venv\Scripts\python.exe -m unittest tests.test_interface tests.test_tickets tests.test_ticket_actions tests.test_ticket_resolution tests.test_evaluations -v
node --check app/static/app.js
```

37 项测试通过，约 73.4 秒。新增一个筛选回归用例，覆盖组合筛选、权限隔离、筛选后分页总数、完整编号、标题匹配、特殊字符与非法参数。页面格式整理后单独复验 tests.test_interface 的 2 项静态资源测试通过，最终 JavaScript 语法检查通过。未运行完整项目回归。

浏览器使用独立 data/ui-enterprise-check.sqlite3，通过真实页面完成提交人建单、分派人分派、处理人接单与提交结果、提交人确认解决并好评。另验证处理时间线、关联旧单入口、搜索空结果及重置、主管授权统计、Esc 关闭抽屉、草稿保留和初始描述为空。检查桌面 1280×800 及约 418px 窄屏布局，临时视口覆盖已恢复。浏览器未专项重走全部撤销分支、旧版本冲突及多页导航，这些业务权限与并发边界由本次针对性后端用例覆盖。

首次沙箱内服务无法从浏览器访问，改为本机回环临时服务后完成验证。8766 验证服务已停止，独立库保留九个账号、一张已关闭好评工单。本次未操作默认业务库。正常使用继续通过根目录启动服务.cmd 打开 http://127.0.0.1:8000/，已有运行实例需重启以加载新增查询参数。
