@echo off
setlocal
pushd "%~dp0"
if errorlevel 1 (
    echo Could not open the project folder.
    pause
    exit /b 1
)

if not exist ".asset-work\building-reconstruction\index.html" if exist ".venv\Scripts\python.exe" (
    echo Building the 3D preview...
    ".venv\Scripts\python.exe" tools\reconstruct_building.py
    if errorlevel 1 echo The preview build failed. The evidence review will still start.
)

echo Open after the server starts:
echo   Evidence review: http://127.0.0.1:8765/
if exist ".asset-work\building-reconstruction\index.html" (
    echo   3D preview:      http://127.0.0.1:8765/.asset-work/building-reconstruction/index.html
)
echo.
call start-server.cmd
set "SERVER_EXIT_CODE=%ERRORLEVEL%"
popd
exit /b %SERVER_EXIT_CODE%
