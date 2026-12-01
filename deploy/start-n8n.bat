@echo off
cd /d "%~dp0"
echo ============================================
echo  AI Data Assistant - Starting services
echo ============================================
echo Checking Docker engine ...
docker info >nul 2>&1
if not errorlevel 1 goto engineok
echo Docker Desktop is not running. Starting it now ...
start "" "%LOCALAPPDATA%\Programs\DockerDesktop\Docker Desktop.exe"
echo Waiting for Docker engine (may take 1-2 minutes) ...
:wait
timeout /t 5 /nobreak >nul
docker info >nul 2>&1
if errorlevel 1 goto wait
:engineok
echo Starting n8n + Analyst(Python) ...
docker compose up -d --build
if errorlevel 1 (
  echo.
  echo [FAILED] Something went wrong. Make sure Docker Desktop is running.
  echo Then run this file again.
  pause
  exit /b 1
)
echo.
echo Waiting for services to be ready ...
timeout /t 6 /nobreak >nul
echo Opening n8n in your browser ...
start http://localhost:5678
echo.
echo n8n:     http://localhost:5678
echo Analyst: http://localhost:8000  (check /health)
echo MySQL/Qdrant: optional, uncomment in docker-compose.yml to enable
echo.
echo To stop everything later, run:  docker compose down
echo You can close this window now.
pause
