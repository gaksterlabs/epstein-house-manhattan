@echo off
setlocal
cd /d "%~dp0.."
".venv\Scripts\python.exe" tools\reconstruct_floor3.py
if errorlevel 1 (
  pause
  exit /b 1
)
start "" ".asset-work\floor3-reconstruction\index.html"
