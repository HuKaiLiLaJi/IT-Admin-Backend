import fs from 'node:fs/promises';
import { createRequire } from 'node:module';
import { pathToFileURL } from 'node:url';
const require = createRequire('C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1105-1297-0_26.1105.1297.0_x64__3k8sg7r9htsxt/dependencies/node/node_modules/package.json');
const { FileBlob, SpreadsheetFile } = await import(pathToFileURL(require.resolve('@oai/artifact-tool')).href);
const dir = new URL('.', import.meta.url).pathname.replace(/^\/(\w:)/, '$1');
const wb = await SpreadsheetFile.importXlsx(await FileBlob.load('C:/Users/solax/Desktop/工单AI接口.xlsx'));
console.log((await wb.inspect({kind:'sheet',include:'id,name',maxChars:2000})).ndjson);
if (process.argv.includes('--preview')) {
  const image = await wb.render({sheetName:'接口清单',range:'A1:F4',scale:1,format:'png'});
  await fs.writeFile(`${dir}/before.png`, new Uint8Array(await image.arrayBuffer()));
  process.exit(0);
}
const apiRows = [
 ['后端核对状态（2026-11-11）','当前实现的方法与路径','后端差异及待确认事项','现有响应与调用规则'],
 ['部分具备，需适配','POST /api/v1/conversations，然后 POST /api/v1/conversations/{conversation_id}/ticket','当前使用员工 Bearer 登录身份。工号映射、机器人服务凭证、优先级和附件均待实现。工程师由分派人员后续指定。','建会话返回 201。建单首次 201、同会话重试 200 返回原单。会话 ID 需持久保存并复用。'],
 ['待实现','当前无上传接口','附件上传、存储、归属校验、绑定和下载权限均待设计实现，路径待双方定稿。','多文件数量、大小、类型、保留期限及部分失败处理待约定。'],
 ['部分具备，需适配','GET /api/v1/tickets','当前按登录人的角色权限并集返回可见工单。机器人本人查询需另行落实工号身份验证和仅本人过滤。','200 返回 items、total、limit、offset。支持 status、q、service_system_id。limit 默认20，上限100。'],
 ['部分具备，需适配','可复用 GET /api/v1/tickets 的单状态过滤','当前无独立待处理接口。当前状态另含待接单、待员工确认、已撤销。未结束集合需双方确认。','当前 status 仅接收单个英文枚举。多个状态合并与分页总数需适配。'],
 ['部分具备，需适配','GET /api/v1/tickets/{ticket_id}','当前按角色权限并集校验可见性。机器人仅本人限制及工号验证待实现。优先级、附件和工程师工号待补齐。','200 返回工单及 history、results 等。不可见或不存在统一 404 not_found。'],
 ['待实现','当前无员工补充接口','现有 POST /api/v1/tickets/{ticket_id}/notes 仅当前处理人在处理中可调用。员工补充、附件和补全判断待实现。','追加或更正、审计记录、并发版本和重试去重规则待约定。'],
 ['部分具备，需适配','POST /api/v1/tickets/{ticket_id}/confirmations','现有员工确认只允许待员工确认阶段。resolved 进入 closed，unresolved 返回 in_progress。通用 PATCH 状态及待补全流转待确认。','请求 expected_version、result_round、outcome。成功200，版本/轮次/状态冲突409。note 不在当前请求中。'],
];
const fieldRows = [
 ['后端支持情况','当前字段或接口','后端填写说明（2026-11-11）'],
 ['待实现','当前从 Bearer 身份取得 submitter_id','无 submitter_employee_no 入参。企微身份与工号可信映射、服务凭证下的员工身份验证待落实。'],
 ['待实现','后续 assignments 接收 assignee_id','建单不接受工程师字段，按运维系统确定处理组，再由分派人员选择处理人。工号映射待补。'],
 ['需映射','service_system_id','必填，去空白后1～128字符。GET /api/v1/service-systems 取得 id、name、group_id。正式分类及名称映射待确认。'],
 ['已支持','title','必填，去首尾空白后1～200字符，空值拒绝。'],
 ['已支持','description','必填，去首尾空白后1～10000字符。'],
 ['待实现','当前无 priority 字段','P1/P3 及判定规则为来表约定，需双方确认后补充模型、存储、校验和响应。'],
 ['待实现','当前无 file_ids 字段','建单严格拒绝额外字段，当前传 file_ids 会返回422。上传与文件绑定待实现。'],
 ['部分具备','department、email、location','部门、邮箱取账号资料快照。location 可选，最多200字符，空值沿用账号地点。按工号回填待身份主数据接入。'],
 ['需映射','id','返回 UUID 字符串。机器人需把 id 映射为 ticket_id 并完整保存。'],
 ['需确认状态','status','新建为 pending_assignment。现有完整状态见本表第28行后端说明。'],
 ['待实现','当前无 priority 字段','当前响应不包含优先级，无法回显P1/P3。'],
 ['需映射','service_system_id','返回系统ID。名称可由 service-systems 字典映射。'],
 ['已支持','title','返回保存后的标题。'],
 ['待实现','当前无附件上传接口','员工工号身份验证和文件归属校验待实现。'],
 ['待实现','当前无 files 上传字段','multipart 格式、批量上限、大小和媒体类型待约定。'],
 ['待实现','当前无 file_id','编号生成和返回结构待约定。'],
 ['待实现','当前无 file_name','原始文件名保存及安全处理待实现。'],
 ['待实现','当前无 size','字节数由服务端计算，具体响应待实现。'],
 ['待实现','当前无 content_type','媒体类型识别和校验待实现。'],
 ['待实现','当前按 Bearer 登录身份授权','列表无工号查询参数。多角色可能看到经办或授权组工单，机器人仅本人契约需单独落实。'],
 ['需映射','status 查询参数','可选，接收单个英文状态。中文到英文映射需双方确认。'],
 ['部分支持','q 查询参数','最多200字符。当前匹配标题大小写不敏感子串，或完整工单ID。描述和系统名称检索待扩展。'],
 ['需映射','items[].id','UUID 字符串，需映射为 ticket_id。'],
 ['已支持','items[].title','列表返回标题。'],
 ['需映射','items[].service_system_id','系统名称由 service-systems 字典映射。'],
 ['待实现','当前无 priority 字段','列表当前无优先级。'],
 ['需确认状态','items[].status','当前六态为 pending_assignment 待分派、pending_acceptance 待接单、in_progress 处理中、awaiting_confirmation 待员工确认、closed 已关闭、cancelled 已撤销。来表待补全和已解决需确认。'],
 ['需转换','items[].created_at','当前为Unix秒级整数。带时区ISO8601字符串需适配转换，展示时区待约定。'],
 ['待实现','当前按 Bearer 登录身份授权','工号参数及机器人仅本人校验待实现。'],
 ['部分具备','GET /api/v1/tickets 返回 items','未结束范围需确认是否包含待接单和待员工确认。当前无待补全状态，无多状态查询参数。'],
 ['需映射','路径参数 ticket_id','值使用建单响应 id（UUID）。'],
 ['待实现','当前按 Bearer 登录身份授权','当前详情无工号参数。不可见或不存在统一返回404，避免泄露记录存在性。'],
 ['已支持','description','返回建单描述，当前员工补充尚未实现。'],
 ['需映射','assignee_id','当前返回内部处理人ID，未分派为null。工程师工号映射待接入。'],
 ['待实现','当前无 files','文件上传、绑定和读取接口待实现。'],
 ['部分具备','department','返回建单时账号资料快照，可能为null。按工号主数据回填待接入。'],
 ['部分具备','email','返回建单时账号资料快照，可能为null。'],
 ['需映射','location','返回建单地点快照。建单允许可选location覆盖，空值沿用账号地点。'],
 ['待实现','当前无员工补充接口','路径和补充请求待定。'],
 ['待实现','当前无员工补充接口','需校验真实员工身份及工单归属，凭工号字符串不足以证明本人。'],
 ['待实现','当前无员工补充接口','追加与更正语义、文本上限、审计及至少一项非空的校验待约定。'],
 ['待实现','当前无 file_ids','需要上传归属校验、绑定去重和事务处理。'],
 ['待实现','当前无员工补充响应','响应结构待定，可与其他接口统一 ticket_id 映射。'],
 ['待实现','当前无待补全状态','补充充分的判断责任与待补全到待分派规则待确认。'],
 ['部分具备','confirmations 路径参数 ticket_id','可复用处理结果确认流程，尚无通用 PATCH 状态接口。'],
 ['待实现','当前按 Bearer 身份校验 submitter_id','仅当前提单人可确认，工号身份适配待接入。'],
 ['需确认状态','outcome = resolved / unresolved','只允许 awaiting_confirmation。resolved 关闭为closed，unresolved 返回in_progress。必填 expected_version≥1、result_round≥1。'],
 ['待实现','当前确认请求无 note','确认会记入流转记录。自由文本note入参及存储需补齐。'],
 ['需映射','确认成功响应 id','当前确认成功返回更新工单，ID为UUID。'],
 ['需确认状态','确认成功响应 status','当前确认已解决后返回closed。来表独立已解决状态待双方裁定。'],
];
const planRows = [
 ['后端当前进度（2026-11-11）','需双方确认的事项','建议分工（待确认）'],
 ['已有人工工单API。七类机器人契约尚有缺口，未定稿。','工号可信来源、服务凭证与员工身份绑定、仅本人授权、状态映射、错误格式和重试规则。','后端与机器人负责人共同定稿'],
 ['附件功能待实现。','上传格式、数量/大小/类型上限、存储、归属、保留期限、批量部分失败和下载权限。','后端实现附件能力，机器人实现上传调用'],
 ['已有会话后建单和同会话重试去重。工号、优先级、附件待补齐。','正式系统字典、工程师指定是否允许、P1/P3规则、人员主数据和建单幂等标识。','后端负责业务API，机器人负责确认及入参转换'],
 ['已有列表和详情，按角色权限并集过滤。机器人本人查询契约待实现。','工号身份校验、仅本人范围、未结束状态集合、多状态分页及q检索范围。','后端负责权限与查询，机器人负责本人身份上下文'],
 ['已有员工确认处理结果。员工补充、通用状态回写待实现。','待补全/已解决与现有六态的关系、补充规则、确认前置条件、版本/轮次。','双方确认状态规则后由后端实现，机器人接入'],
 ['机器人联调待开展。现有个人测试环境使用测试账号与测试分类。','工号测试身份、正式分类映射、优先级、附件及机器人鉴权具备后再验收PLM样例。','双方共同联调'],
 ['已有人工流程权限验证记录，机器人服务+工号路径尚待验证。','除A/B工号外，增加多角色员工、伪造工号、工号与身份不匹配及不可见记录测试。','后端验证权限，机器人验证调用身份'],
 ['后端已有同会话重试返回原单。机器人确认前置与跨服务去重待联调。','同一会话ID持久保存、超时后恢复与查单、机器人重复确认的幂等处理。','机器人负责人负责对话确认，双方联调去重'],
 ['来表各项机器人专项测试待执行。','接口实现后按风险执行字段、权限、附件、状态冲突与重试测试。','后端接口测试与机器人集成测试分别负责'],
 ['机器人对话验收待执行。','知识库命中与未命中、旧上下文隔离、确认前后、工号身份和本人查询样例。','机器人负责人主测，后端配合核对落单'],
 ['当前为个人测试部署，生产切换待安排。','生产环境、正式鉴权、人员/分类主数据、监控、重试/回滚及切换时间待确认。','双方与生产运维共同安排'],
 ['真实工单上线观察待安排。','明确上线时间、值班人、观察窗口、工号授权抽查与状态一致性核对。','业务验收人员、后端与机器人负责人共同跟进'],
];
const changes = [
 {name:'接口清单',range:'G1:J8',rows:apiRows,widths:[28,64,76,72]},
 {name:'字段说明',range:'J1:L51',rows:fieldRows,widths:[23,48,88]},
 {name:'开发测试上线计划',range:'G1:I13',rows:planRows,widths:[64,82,48]},
];
for (const item of changes) {
 const sheet = wb.worksheets.getItem(item.name);
 const range = sheet.getRange(item.range);
 range.values = item.rows;
 range.format.font.name = 'Microsoft YaHei';
 range.format.font.size = 11;
 range.format.wrapText = true;
 range.format.verticalAlignment = 'center';
 range.format.fill = '#F2F7FB';
 const firstCol = item.range.charCodeAt(0);
 item.widths.forEach((width, i) => {
   sheet.getRange(`${String.fromCharCode(firstCol+i)}1:${String.fromCharCode(firstCol+i)}${item.rows.length}`).format.columnWidth = width;
 });
 const header = sheet.getRange(`${String.fromCharCode(firstCol)}1:${String.fromCharCode(firstCol+item.widths.length-1)}1`);
 header.format.fill = '#1F4E78';
 header.format.font.color = '#FFFFFF';
 header.format.font.bold = true;
 // Retain supplied row sizes unless the added content needs more room.
 for (let r=2; r<=item.rows.length; r++) {
   const rowRange = sheet.getRange(`A${r}:${String.fromCharCode(firstCol+item.widths.length-1)}${r}`);
   const currentHeight = rowRange.format.rowHeight;
   rowRange.format.rowHeight = Math.max(Number(currentHeight)||0, item.name==='字段说明'?64:108);
 }
}
wb.recalculate();
for (const item of changes) {
 console.log((await wb.inspect({kind:'table',range:`'${item.name}'!${item.range}`,include:'values,formulas',tableMaxRows:3,tableMaxCols:4,maxChars:2000})).ndjson);
 const range = item.name==='字段说明'?'J1:L9':item.name==='接口清单'?'G1:J8':'G1:I7';
 const preview = await wb.render({sheetName:item.name,range,scale:1,format:'png'});
 await fs.writeFile(`${dir}/${item.name}.png`,new Uint8Array(await preview.arrayBuffer()));
}
await (await SpreadsheetFile.exportXlsx(wb)).save(`${dir}/工单AI接口_后端填写版.xlsx`);
console.log('EXPORTED');
