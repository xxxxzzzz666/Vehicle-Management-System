@echo off
setlocal
cd /d "%~dp0..\backend"
if not exist ".env" goto fail
"..\.venv\Scripts\python.exe" -m config.local_formal --port 8350 --open || goto fail
exit /b 0
:fail
echo Check backend\.env and follow docs\installation.md first.
pause
exit /b 1
