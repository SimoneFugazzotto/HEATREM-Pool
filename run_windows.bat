@echo off
setlocal
pushd "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Dedicated Python environment .venv is missing. See README.md.
    pause
    popd
    exit /b 1
)
".venv\Scripts\python.exe" "main.py"
set "HEATREM_EXIT=%ERRORLEVEL%"
if not "%HEATREM_EXIT%"=="0" echo Run stopped: check the message above.
pause
popd
exit /b %HEATREM_EXIT%
