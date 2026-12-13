@echo off
setlocal
cd /d "%~dp0.."
if not exist ".venv\Scripts\python.exe" (
  echo Install the room environment first. See README.md.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" "tools\reconstruct_room.py" --config house-plan/_reconstruction/room-b.json --output .asset-work/room-b-reconstruction
if errorlevel 1 (
  pause
  exit /b 1
)
start "" ".asset-work\room-b-reconstruction\index.html"
