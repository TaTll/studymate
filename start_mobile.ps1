$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$StreamlitExe = Join-Path $ProjectRoot ".venv\Scripts\streamlit.exe"
$Port = 8501
$HostAddress = "0.0.0.0"

Set-Location $ProjectRoot

Write-Host ""
Write-Host "StudyMate AI mobile launcher" -ForegroundColor Cyan
Write-Host "Project: $ProjectRoot"
Write-Host ""

if (-not (Test-Path $StreamlitExe)) {
    Write-Host "Cannot find Streamlit:" -ForegroundColor Red
    Write-Host "  $StreamlitExe"
    Write-Host ""
    Write-Host "Please install dependencies first:"
    Write-Host "  python -m venv .venv"
    Write-Host "  .\.venv\Scripts\python.exe -m pip install -r requirements.txt"
    Write-Host ""
    Read-Host "Press Enter to close"
    exit 1
}

$ExistingPort = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
if ($ExistingPort) {
    Write-Host "Port $Port is already in use." -ForegroundColor Yellow
    Write-Host "Run .\stop.ps1 first, or close the existing StudyMate AI window."
    Write-Host ""
    Read-Host "Press Enter to close"
    exit 1
}

$IpLines = ipconfig | Select-String "IPv4"
Write-Host "Starting StudyMate AI..."
Write-Host "Your phone and computer must be on the same Wi-Fi."
Write-Host ""
Write-Host "Open the WLAN IPv4 address below on your phone:" -ForegroundColor Yellow
foreach ($Line in $IpLines) {
    Write-Host "  $Line"
}
Write-Host ""
Write-Host "Example: if your PC IPv4 is 10.28.172.206, open http://10.28.172.206:$Port"
Write-Host "Keep this window open while testing. Press Ctrl+C to stop."
Write-Host ""

& $StreamlitExe run app.py --server.address $HostAddress --server.port $Port --server.headless true
