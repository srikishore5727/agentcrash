@echo off
set "FOLDER=%~dp0"
set "FOLDER=%FOLDER:~0,-1%"
cd /d "%FOLDER%"
set PYTHONPATH=C:\Users\sriki\agentcrash\sdk
python -m agentcrash.cli run "%FOLDER%" BlogUpdateAgent
pause
