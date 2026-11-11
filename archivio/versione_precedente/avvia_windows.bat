@echo off
cd /d "%~dp0"
python avvia.py
if errorlevel 1 (
  echo.
  echo ERRORE: consulta la console. Per installare le dipendenze: python -m pip install -r requirements.txt
)
pause
