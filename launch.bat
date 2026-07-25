@echo off
setlocal

set "PROJECT_DIR=D:\studymate AI"
set "STREAMLIT_EXE=%PROJECT_DIR%\.venv\Scripts\streamlit.exe"
set "APP_FILE=%PROJECT_DIR%\app.py"

cd /d "%PROJECT_DIR%" || (
  echo Cannot enter project directory:
  echo   %PROJECT_DIR%
  pause
  exit /b 1
)

echo.
echo StudyMate AI launcher
echo Project: %PROJECT_DIR%
echo.

if not exist "%STREAMLIT_EXE%" (
  echo Cannot find Streamlit:
  echo   %STREAMLIT_EXE%
  echo.
  echo Please install dependencies first:
  echo   python -m venv .venv
  echo   .venv\Scripts\python.exe -m pip install -r requirements.txt
  echo.
  pause
  exit /b 1
)

echo Starting StudyMate AI...
echo Keep this window open while using the app.
echo Open this address after Streamlit starts:
echo   http://localhost:8501
echo.

"%STREAMLIT_EXE%" run "%APP_FILE%" --server.port 8501 --server.headless true --server.fileWatcherType none

echo.
echo StudyMate AI stopped.
pause
