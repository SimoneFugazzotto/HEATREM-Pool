@echo off
setlocal
pushd "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Manca l'ambiente Python dedicato .venv. Consulta README.md.
    pause
    popd
    exit /b 1
)
".venv\Scripts\python.exe" "main.py"
set "HEATREM_EXIT=%ERRORLEVEL%"
if not "%HEATREM_EXIT%"=="0" echo Avvio interrotto: controlla il messaggio qui sopra.
pause
popd
exit /b %HEATREM_EXIT%
