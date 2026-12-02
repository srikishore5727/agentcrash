@echo off
echo.
echo   AgentCrash 2.0 - local-first agent debugger
echo   http://localhost:8000
echo.
cd /d "%~dp0"
python backend\run.py
pause
