@echo off
setlocal
cd /d "%~dp0.."
if not exist ".venv\Scripts\python.exe" (
  echo Install the room environment first. See README.md.
  pause
  exit /b 1
)
echo Rebuilding the building preview from the saved plans...
rem The summary goes to nul; errors still show.
".venv\Scripts\python.exe" "tools\reconstruct_building.py" > nul
if errorlevel 1 (
  pause
  exit /b 1
)
rem Serves the preview on 127.0.0.1 and maps it to the Quest over USB. Options: --wifi, --port N, --serial SERIAL, --no-adb, --no-launch, --open-desktop
".venv\Scripts\python.exe" "tools\serve_vr_preview.py" %*
if errorlevel 1 pause
