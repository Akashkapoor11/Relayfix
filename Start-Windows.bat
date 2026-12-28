@echo off
setlocal
cd /d "%~dp0"
if defined DATABASE_URL goto native
echo Starting RelayFix and PostgreSQL 16 using Docker Desktop.
echo Open http://127.0.0.1:8000 after startup.
docker compose up --build
if errorlevel 1 goto failed
exit /b
:native
if not exist ".venv\Scripts\python.exe" py -3.12 -m venv .venv
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed
if /i "%~1"=="--rebuild" goto build
if not exist "web\dist\index.html" goto build
where npm.cmd >nul 2>&1
if errorlevel 1 goto serve
".venv\Scripts\python.exe" -c "from pathlib import Path as P; w=P('web'); built=(w/'dist/index.html').stat().st_mtime_ns; inputs=[*w.glob('src/**/*'),*w.glob('public/**/*'),*w.glob('package*.json'),w/'index.html',w/'vite.config.js',w/'tsconfig.json']; raise SystemExit(any(p.exists() and p.stat().st_mtime_ns > built for p in inputs))"
if not errorlevel 1 goto serve
:build
(
  pushd web
  call npm ci
  if errorlevel 1 goto failed
  call npm run build
  if errorlevel 1 goto failed
  popd
)
:serve
echo Open http://127.0.0.1:8000 in Chrome once startup is complete.
".venv\Scripts\python.exe" -m uvicorn main:app --host 127.0.0.1 --port 8000
if errorlevel 1 goto failed
exit /b
:failed
echo Setup failed. Check Docker Desktop or set DATABASE_URL for Python 3.12 with PostgreSQL.
pause
