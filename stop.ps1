$ErrorActionPreference = "Continue"

$Port = 8501
Write-Host ""
Write-Host "正在停止端口 $Port 上的 StudyMate AI..." -ForegroundColor Cyan

$Connections = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
if (-not $Connections) {
    Write-Host "当前没有进程监听端口 $Port。"
    exit 0
}

$ProcessIds = $Connections | Select-Object -ExpandProperty OwningProcess -Unique
foreach ($ProcessId in $ProcessIds) {
    $Process = Get-Process -Id $ProcessId -ErrorAction SilentlyContinue
    if ($Process) {
        Write-Host "正在停止进程 PID $ProcessId ($($Process.ProcessName))..."
        Stop-Process -Id $ProcessId -Force
    }
}

Start-Sleep -Seconds 1
$Remaining = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
if ($Remaining) {
    Write-Host "端口 $Port 仍被占用，请手动关闭相关进程。" -ForegroundColor Yellow
    exit 1
}

Write-Host "StudyMate AI 已停止。"