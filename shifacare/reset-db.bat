@echo off
cd /d "%~dp0"
echo Deleting and recreating the ShifaCare SQLite database...
if not exist "apps\api\.venv\Scripts\python.exe" (
 echo Run run.bat once first to create the Python environment.
 pause
 exit /b 1
)
cd apps\api
.venv\Scripts\python.exe -c "from pathlib import Path; from app.main import init_db; from app.modules.db import DB_PATH; DB_PATH.unlink(missing_ok=True); Path(str(DB_PATH)+'-wal').unlink(missing_ok=True); Path(str(DB_PATH)+'-shm').unlink(missing_ok=True); init_db(); print('Database recreated and the exact demo seed restored.')"
if errorlevel 1 (echo Database reset failed. & pause & exit /b 1)
pause
