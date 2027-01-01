@echo off
setlocal
cd /d "%~dp0"
python -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>nul
if not errorlevel 1 goto run
py -3 -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>nul
if errorlevel 1 goto missing
py -3 -m agentmemory ui
if errorlevel 1 pause
exit /b
:run
python -m agentmemory ui
if errorlevel 1 pause
exit /b
:missing
echo Install Python 3.10 or newer from https://www.python.org/downloads/
pause
