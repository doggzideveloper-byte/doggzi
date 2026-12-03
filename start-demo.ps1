# Doggzi demo launcher: starts Docker, the Doggzi stack and a private team link.
# Run:  powershell -ExecutionPolicy Bypass -File D:\Projects\doggzi\start-demo.ps1

# ---- edit these once ---------------------------------------------------------
$ProjectDir  = 'D:\Projects\doggzi\doggzi'
$DockerExe   = 'D:\Docker\Docker Desktop.exe'
$AllowedMail = @('vijay@doggzi.com', 'abhiyash@doggzi.com', 'ayush.mishra@techotsu.com', 'ayush@doggzi.com', 'abhiyashsingh.ksj@gmail.com')
# ------------------------------------------------------------------------------

$LogDir    = Join-Path $env:LOCALAPPDATA 'doggzi-demo'
$TunnelErr = Join-Path $LogDir 'tunnel.log'
$TunnelOut = Join-Path $LogDir 'tunnel.out.log'
$LinkFile  = Join-Path $LogDir 'demo-link.txt'
New-Item -ItemType Directory -Force $LogDir | Out-Null

function Step($msg) { Write-Host "`n==> $msg" -ForegroundColor Cyan }

if ($AllowedMail -contains 'you@example.com') {
    Write-Host "Edit `$AllowedMail at the top of this script first (your team's real emails)." -ForegroundColor Yellow
    Read-Host 'Press Enter to exit'; exit 1
}
if (-not (Get-Command cloudflared -ErrorAction SilentlyContinue)) {
    Write-Host 'cloudflared is missing. Run: winget install --id Cloudflare.cloudflared' -ForegroundColor Yellow
    Read-Host 'Press Enter to exit'; exit 1
}

Step 'Starting Docker Desktop'
if (-not (Get-Process 'Docker Desktop' -ErrorAction SilentlyContinue)) { Start-Process $DockerExe }
$deadline = (Get-Date).AddMinutes(5)
do { Start-Sleep 5; docker info *> $null } until ($LASTEXITCODE -eq 0 -or (Get-Date) -gt $deadline)
if ($LASTEXITCODE -ne 0) { Write-Host 'Docker did not start within 5 minutes.' -ForegroundColor Red; Read-Host 'Press Enter to exit'; exit 1 }

Step 'Starting Doggzi containers'
Push-Location $ProjectDir
docker compose up -d
Pop-Location

Step 'Waiting for the site on http://localhost:8080'
$deadline = (Get-Date).AddMinutes(3); $up = $false
do {
    try { $r = Invoke-WebRequest 'http://localhost:8080' -UseBasicParsing -TimeoutSec 5; $up = ($r.StatusCode -eq 200) } catch { Start-Sleep 5 }
} until ($up -or (Get-Date) -gt $deadline)
if (-not $up) { Write-Host 'Site did not respond. Check: docker compose ps' -ForegroundColor Red; Read-Host 'Press Enter to exit'; exit 1 }

Step 'Opening the team link (Cloudflare Quick Tunnel)'
Get-Process cloudflared -ErrorAction SilentlyContinue | Stop-Process -Force
Remove-Item $TunnelErr, $TunnelOut -ErrorAction SilentlyContinue
$cfArgs = @('tunnel', '--no-autoupdate', '--url', 'http://localhost:8080')
foreach ($m in $AllowedMail) { $cfArgs += @('--allowed-mail', $m) }
Start-Process cloudflared -ArgumentList $cfArgs -RedirectStandardError $TunnelErr -RedirectStandardOutput $TunnelOut -WindowStyle Hidden | Out-Null

$url = $null; $deadline = (Get-Date).AddSeconds(90)
do {
    Start-Sleep 2
    $log = (Get-Content $TunnelErr, $TunnelOut -Raw -ErrorAction SilentlyContinue) -join "`n"
    $m = [regex]::Match($log, 'https://[a-z0-9-]+\.trycloudflare\.com')
    if ($m.Success) { $url = $m.Value }
} until ($url -or (Get-Date) -gt $deadline)

if (-not $url) { Write-Host "No link yet. See $TunnelErr" -ForegroundColor Red; Read-Host 'Press Enter to exit'; exit 1 }

$msg = "Doggzi demo is live`nWebsite: $url`nConsole: $url/console`n(Open it, enter your email, then the code you receive.)"
$msg | Set-Content $LinkFile -Encoding UTF8
Set-Clipboard -Value $msg

Write-Host "`n$msg`n" -ForegroundColor Green
Write-Host "Copied to clipboard - paste it in the team WhatsApp group." -ForegroundColor Green
Write-Host "Keep this PC awake while the team is using it. Run stop-demo.ps1 to close the link." -ForegroundColor DarkGray
Read-Host 'Press Enter to close this window (the link keeps running)'
