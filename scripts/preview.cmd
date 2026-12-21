@echo off
setlocal
cd /d "%~dp0.."
if not exist ".venv\Scripts\python.exe" (
    py -3.12 -m venv .venv || goto fail
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto fail
cd frontend
call npm.cmd ci --no-audit --no-fund || goto fail
call npm.cmd run build || goto fail
cd ..\backend
"..\.venv\Scripts\python.exe" -m demo --frontend --port 8200 --open || goto fail
exit /b 0
:fail
echo Setup failed. See docs\installation.md
pause
exit /b 1
