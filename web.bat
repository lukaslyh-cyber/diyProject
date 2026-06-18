@echo off
REM AI 技术洞察报告工具 - 本地网页

set "PYTHON_PATH=C:\Users\lukas\AppData\Local\Programs\Python\Python312\python.exe"
set "PROJECT_DIR=%~dp0"

cd /d "%PROJECT_DIR%"
echo ========================================
echo   AI 技术洞察报告工具
echo ========================================
echo.
echo 首次运行请先安装依赖:
echo   "%PYTHON_PATH%" -m pip install -r requirements.txt
echo.
echo 浏览器打开:
echo   http://127.0.0.1:5000
echo.
"%PYTHON_PATH%" -m flask --app src.web run --host 127.0.0.1 --port 5000
pause
