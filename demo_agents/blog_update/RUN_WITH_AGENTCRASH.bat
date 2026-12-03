@echo off
cd /d "%~dp0"
set PYTHONPATH=C:\Users\sriki\agentcrash\sdk
python -m agentcrash.cli run "%~dp0" BlogUpdateAgent
pause
