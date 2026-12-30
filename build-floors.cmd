@echo off
rem Rebuild the furnished Floor 1-7 previews and the whole-building study.
rem Extra arguments, for example --database, pass to every floor builder.
setlocal EnableDelayedExpansion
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

set "FAILED="
for %%N in (1 2 3 4 5 6 7) do (
    echo.
    echo === Building Floor %%N ===
    ".venv\Scripts\python.exe" tools\reconstruct_floor%%N.py %*
    if errorlevel 1 (
        set "FAILED=!FAILED! Floor%%N"
    )
)

echo.
echo === Building whole-building study ===
".venv\Scripts\python.exe" tools\reconstruct_building.py
if errorlevel 1 set "FAILED=!FAILED! Building"

echo.
if defined FAILED (
    echo These builds failed:!FAILED!
    echo See the details above.
    pause
    popd
    exit /b 1
)

echo All builds finished. Open the previews under .asset-work\:
for %%N in (1 2 3 4 5 6 7) do echo   .asset-work\floor%%N-reconstruction\index.html
echo   .asset-work\building-reconstruction\index.html
popd
exit /b 0
