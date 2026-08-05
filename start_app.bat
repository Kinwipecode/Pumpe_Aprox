@echo off
:: Aproxi PumpFlow - Start-Skript
:: Der portable Launcher startet Server und Browser gemeinsam.

echo ===================================================
echo        APROXI PUMPFLOW - START-ASSISTENT
echo ===================================================
echo.
echo Starte portable PumpFlow-App...

:: Stoppe eventuell laufende Instanz auf Port 8080
for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":8080 " 2^>nul') do (
    taskkill /PID %%a /F >nul 2>&1
)

:: Der Launcher startet den lokalen Server und oeffnet die bestehende HTML-App.
python "%~dp0pumpflow_app.py"
echo.
echo PumpFlow beendet.
