@echo off
setlocal
pushd "%~dp0"
if errorlevel 1 (
    echo Could not open the project folder.
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo The project's Python environment is missing.
    echo Follow the environment setup instructions in README.md first.
    pause
    popd
    exit /b 1
)

echo Starting the room review server...
echo Keep this window open. Press Ctrl+C to stop the server.
echo The server will print its local address below.
echo.
".venv\Scripts\python.exe" tools\rooms.py review %*
set "SERVER_EXIT_CODE=%ERRORLEVEL%"

if not "%SERVER_EXIT_CODE%"=="0" (
    echo.
    echo The server could not start or stopped with an error. See the details above.
    pause
)

popd
exit /b %SERVER_EXIT_CODE%
