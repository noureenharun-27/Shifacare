@echo off
setlocal EnableExtensions
cd /d "%~dp0"
echo ==================================================
echo  ShifaCare - local clinic booking assistant
echo ==================================================
where py >nul 2>nul
if errorlevel 1 (echo ERROR: Install Python 3.12 or newer from https://www.python.org/downloads/windows/ & pause & exit /b 1)
py -3.12 --version >nul 2>nul
if errorlevel 1 (py -3.13 --version >nul 2>nul
 if errorlevel 1 (py -3.14 --version >nul 2>nul
  if errorlevel 1 (echo ERROR: Python 3.12+ is required. Install from https://www.python.org/downloads/windows/ & pause & exit /b 1)
  set PYVER=3.14
 ) else (set PYVER=3.13)
) else (set PYVER=3.12)
where node >nul 2>nul
if errorlevel 1 (echo ERROR: Install Node.js 20 LTS or newer from https://nodejs.org/ & pause & exit /b 1)
for /f "tokens=1 delims=v." %%v in ('node -v') do set NODEMAJOR=%%v
if %NODEMAJOR% LSS 20 (echo ERROR: Node.js 20+ required. Install from https://nodejs.org/ & pause & exit /b 1)
where pnpm >nul 2>nul
if errorlevel 1 (
 echo pnpm missing. Trying Corepack...
 call corepack enable
 where pnpm >nul 2>nul
 if errorlevel 1 (echo Trying npm install -g pnpm... & call npm install -g pnpm)
 where pnpm >nul 2>nul
 if errorlevel 1 (echo ERROR: Install pnpm using https://pnpm.io/installation & pause & exit /b 1)
)
echo [1/5] Checking environment...
if not exist ".env" (
 copy ".env.example" ".env" >nul
 echo Created .env. Paste your OpenRouter/Groq keys and model IDs there. Fake AI mode works without keys.
 start "ShifaCare environment" notepad.exe "%CD%\.env"
)
if not exist "apps\api\.venv\Scripts\python.exe" (
 echo [2/5] Creating Python virtual environment...
 py -%PYVER% -m venv "apps\api\.venv"
 if errorlevel 1 (echo Could not create Python environment. & pause & exit /b 1)
)
if not exist "apps\api\.venv\.installed" (
 echo Installing Python requirements...
 "apps\api\.venv\Scripts\python.exe" -m pip install --upgrade pip
 "apps\api\.venv\Scripts\python.exe" -m pip install -r "apps\api\requirements.txt"
 if errorlevel 1 (echo Python dependency installation failed. & pause & exit /b 1)
 echo ready>"apps\api\.venv\.installed"
)
if not exist "apps\web\node_modules" (
 echo [3/5] Installing web dependencies with pnpm...
 call pnpm install
 if errorlevel 1 (echo pnpm install failed. If prompted, run pnpm approve-builds then pnpm install. & pause & exit /b 1)
)
echo [4/5] Initializing database and starting servers...
echo WARNING: If provider keys are blank, ShifaCare uses deterministic local assistant mode. AI_PROVIDER=auto uses OpenRouter then Groq when configured.
curl -fsS http://127.0.0.1:8000/api/health >nul 2>nul
if errorlevel 1 (
 start "ShifaCare API" /D "%CD%\apps\api" cmd /k ".venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000"
) else (echo ShifaCare API is already running on port 8000.)
curl -fsS http://127.0.0.1:5173 >nul 2>nul
if errorlevel 1 (
 start "ShifaCare Web" /D "%CD%\apps\web" cmd /k "pnpm exec vite --host 127.0.0.1 --port 5173"
) else (echo ShifaCare Web is already running on port 5173.)
echo Waiting for API and web app...
set /a tries=0
:waitloop
set /a tries+=1
curl -fsS http://127.0.0.1:8000/api/health >nul 2>nul
set APIOK=%ERRORLEVEL%
curl -fsS http://127.0.0.1:5173 >nul 2>nul
set WEBOK=%ERRORLEVEL%
if "%APIOK%"=="0" if "%WEBOK%"=="0" goto ready
if %tries% GEQ 45 (echo Servers did not become ready. Check their console windows. & pause & exit /b 1)
timeout /t 2 /nobreak >nul
goto waitloop
:ready
echo [5/5] Ready. Opening http://localhost:5173
echo Demo password: Demo123!
start "" http://localhost:5173
endlocal
