$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$StreamlitExe = Join-Path $ProjectRoot ".venv\Scripts\streamlit.exe"
$Port = 8501

Set-Location $ProjectRoot

Write-Host ""
Write-Host "StudyMate AI 本地启动器" -ForegroundColor Cyan
Write-Host "项目目录：$ProjectRoot"
Write-Host ""

if (-not (Test-Path $StreamlitExe)) {
    Write-Host "找不到 Streamlit 启动程序：" -ForegroundColor Red
    Write-Host "  $StreamlitExe"
    Write-Host ""
    Write-Host "请先安装依赖："
    Write-Host "  python -m venv .venv"
    Write-Host "  .\.venv\Scripts\python.exe -m pip install -r requirements.txt"
    Write-Host ""
    Read-Host "按回车关闭"
    exit 1
}

$ExistingPort = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
if ($ExistingPort) {
    Write-Host "端口 $Port 已被占用。" -ForegroundColor Yellow
    Write-Host "请先运行 .\stop.ps1，或关闭已有进程。"
    Write-Host ""
    Read-Host "按回车关闭"
    exit 1
}

Write-Host "正在启动 StudyMate AI..."
Write-Host "看到 'Local URL: http://localhost:$Port' 后，请在浏览器中打开。"
Write-Host "使用期间请保持此窗口打开。按 Ctrl+C 可停止服务。"
Write-Host ""

& $StreamlitExe run app.py --server.port $Port --server.headless true --server.fileWatcherType none
