# 企微自建应用连通检测：只读调用，不打印 Secret 和 access_token。
# 用法：双击同目录的“企微连通检测.cmd”；或 powershell -ExecutionPolicy Bypass -File 企微连通检测.ps1 [-ConfigPath 凭证文件]
param([string]$ConfigPath)

$ErrorActionPreference = "Stop"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

if (-not $ConfigPath) {
    $candidates = @((Join-Path $PSScriptRoot "给Claude的回复.txt"), (Join-Path (Split-Path $PSScriptRoot -Parent) "private\给Claude的回复.txt"))
    $ConfigPath = $candidates | Where-Object { Test-Path $_ } | Select-Object -First 1
}
if (-not $ConfigPath -or -not (Test-Path $ConfigPath)) {
    Write-Host "找不到凭证文件“给Claude的回复.txt”。请把它放在脚本同目录或项目的 private 目录，或用 -ConfigPath 指定。" -ForegroundColor Red
    exit 1
}

$text = Get-Content -Raw -Encoding UTF8 $ConfigPath
$corp = [regex]::Match($text, "ww[0-9a-f]{16}")
$agent = [regex]::Match($text, "agent\s*id\s*[:：]\s*(\d+)", "IgnoreCase")
$secret = [regex]::Match($text, "Secret\s*[:：]\s*(\S+)", "IgnoreCase")
if (-not ($corp.Success -and $agent.Success -and $secret.Success)) {
    Write-Host "凭证文件里没找到企业ID、AgentId 或 Secret。" -ForegroundColor Red
    exit 1
}
$corpId = $corp.Value; $agentId = $agent.Groups[1].Value; $corpSecret = $secret.Groups[1].Value
Write-Host "企业ID ${corpId}，AgentId ${agentId}（Secret 已读取，不显示）"

try {
    $ip = (Invoke-RestMethod -Uri "https://api.ipify.org?format=json" -TimeoutSec 8).ip
    Write-Host "本机公网出口 IP（第三方服务查询）：${ip}"
} catch { Write-Host "本机公网出口 IP 查询失败，以下以企微返回的 from ip 为准。" }

function Call-WeCom([string]$path, [hashtable]$query) {
    $qs = ($query.GetEnumerator() | ForEach-Object { "$($_.Key)=$([uri]::EscapeDataString([string]$_.Value))" }) -join "&"
    return Invoke-RestMethod -Uri "https://qyapi.weixin.qq.com/cgi-bin/$path`?$qs" -TimeoutSec 10
}
function Count-Of($x) { if ($null -eq $x) { 0 } else { @($x).Count } }
function Show([string]$label, $r) {
    $fromIp = [regex]::Match([string]$r.errmsg, "from ip:\s*([0-9.]+)")
    if ($r.errcode -eq 0) { Write-Host "[通过] ${label}" -ForegroundColor Green }
    elseif ($r.errcode -eq 60020) { Write-Host "[IP 未授权] ${label}：企微看到的来源 IP 是 $($fromIp.Groups[1].Value)" -ForegroundColor Yellow }
    else { Write-Host "[失败] ${label}：errcode=$($r.errcode) $(([string]$r.errmsg).Split(',')[0])" -ForegroundColor Yellow }
}

Write-Host ""
$token = Call-WeCom "gettoken" @{ corpid = $corpId; corpsecret = $corpSecret }
Show "1. 换取 access_token（不受可信 IP 限制）" $token
if ($token.errcode -ne 0) { exit 1 }
$t = $token.access_token

$app = Call-WeCom "agent/get" @{ access_token = $t; agentid = $agentId }
Show "2. 读取应用信息 agent/get" $app
if ($app.errcode -eq 0) {
    Write-Host "     应用名称：$($app.name)"
    Write-Host "     可信域名 redirect_domain：$($app.redirect_domain)"
    Write-Host "     主页 home_url：$($app.home_url)"
    Write-Host ("     可见范围：成员 {0} 个，部门 {1} 个，标签 {2} 个" -f (Count-Of $app.allow_userinfos.user), (Count-Of $app.allow_partys.partyid), (Count-Of $app.allow_tags.tagid))
}

$who = Call-WeCom "auth/getuserinfo" @{ access_token = $t; code = "probe-invalid-code" }
if ($who.errcode -eq 40029) { Write-Host "[通过] 3. 登录换身份接口 auth/getuserinfo：已放行（测试用的假 code 被判无效，属正常）" -ForegroundColor Green }
else { Show "3. 登录换身份接口 auth/getuserinfo" $who }

Write-Host ""
Write-Host "把上面的输出整段截图或复制给 Claude 即可（不含 Secret 和令牌）。"
