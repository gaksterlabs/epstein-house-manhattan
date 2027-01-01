@echo off
setlocal
cd /d "%~dp0.."
if not exist ".venv\Scripts\python.exe" (
  echo Install the room environment first. See README.md.
  pause
  exit /b 1
)
echo Building the 2019 Cellar model from house-plan\_reconstruction\cellar-2019-layout.json...
".venv\Scripts\python.exe" "tools\build_cellar_2019_model.py"
if errorlevel 1 (
  pause
  exit /b 1
)
rem Serves the Cellar page on 127.0.0.1 and maps it to the Quest over USB. Options: --wifi, --port N, --serial SERIAL, --no-adb, --no-launch, --open-desktop
".venv\Scripts\python.exe" "tools\serve_vr_preview.py" --page ".asset-work\cellar-2019-model\index.html" %*
if errorlevel 1 pause
