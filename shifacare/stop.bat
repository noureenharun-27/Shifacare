@echo off
echo Stopping ShifaCare servers...
taskkill /FI "WINDOWTITLE eq ShifaCare API" /T /F >nul 2>nul
taskkill /FI "WINDOWTITLE eq ShifaCare Web" /T /F >nul 2>nul
echo Stop command sent.
pause
