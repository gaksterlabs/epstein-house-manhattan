@echo off
setlocal
cd /d "%~dp0.."
if not exist ".venv\Scripts\python.exe" (
  echo Install the room environment first. See README.md.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" "tools\reconstruct_building.py"
if errorlevel 1 (
  pause
  exit /b 1
)
start "" ".asset-work\service-stair-reconstruction\index.html"
