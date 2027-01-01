@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
    python -m agentmemory ui
) else (
    py -3 -m agentmemory ui
)
if errorlevel 1 pause
