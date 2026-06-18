@echo off
REM AI 技术洞察报告工具 - 手动运行
REM 运行后会在 output/ 目录生成 HTML 报告

set PYTHON_PATH=C:\Users\lukas\AppData\Local\Programs\Python\Python312\python.exe
set "PROJECT_DIR=%~dp0"

cd /d "%PROJECT_DIR%"
echo ========================================
echo   AI 技术洞察报告工具
echo ========================================
echo.
"%PYTHON_PATH%" "%PROJECT_DIR%\src\main.py"
echo.
echo ========================================
pause
