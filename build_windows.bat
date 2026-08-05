@echo off
setlocal

echo PumpFlow Windows-Build
echo.
echo Voraussetzung: Python und PyInstaller muessen vorhanden sein.
echo Installation durch den Administrator ist fuer die Zielumgebung nicht erforderlich.
echo.

python -m PyInstaller --noconfirm --clean --onedir --name PumpFlow ^
  --add-data "index.html;." ^
  --add-data "embedded_valves.json;." ^
  --add-data "Datenbank;Datenbank" ^
  pumpflow_app.py

if errorlevel 1 (
  echo.
  echo Build fehlgeschlagen.
  exit /b 1
)

copy /Y pumpflow.config.example.json dist\PumpFlow\pumpflow.config.json >nul
copy /Y index.html dist\PumpFlow\index.html >nul
copy /Y embedded_valves.json dist\PumpFlow\embedded_valves.json >nul
if not exist dist\PumpFlow\Datenbank mkdir dist\PumpFlow\Datenbank
copy /Y Datenbank\valves.json dist\PumpFlow\Datenbank\valves.json >nul
echo.
echo Build fertig: dist\PumpFlow\PumpFlow.exe
endlocal
