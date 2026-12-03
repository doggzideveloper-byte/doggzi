# Doggzi demo: close the team link and stop the containers (your data is kept).
$ProjectDir = 'D:\Projects\doggzi\doggzi'

Get-Process cloudflared -ErrorAction SilentlyContinue | Stop-Process -Force
Write-Host 'Team link closed.' -ForegroundColor Green

Push-Location $ProjectDir
docker compose stop
Pop-Location
Write-Host 'Doggzi containers stopped (data kept). Start again with start-demo.ps1.' -ForegroundColor Green
Read-Host 'Press Enter to close'
