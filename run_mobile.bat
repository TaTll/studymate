@echo off
setlocal

set "PROJECT_DIR=%~dp0"

cd /d "%PROJECT_DIR%" || (
  echo Cannot enter project directory.
  pause
  exit /b 1
)

echo.
echo StudyMate AI mobile launcher
echo Project: %PROJECT_DIR%
echo.
echo Keep this window open while testing on your phone.
echo Your phone and computer must be connected to the same Wi-Fi.
echo.

powershell -ExecutionPolicy Bypass -File "%PROJECT_DIR%start_mobile.ps1"

echo.
echo StudyMate AI stopped.
pause
