@echo off
REM Quick diagnostic - shows what's running and what's not

echo ============================================
echo    PasokWatch - System Status Check
echo ============================================
echo.

REM Check Docker
echo [1/5] Docker Status:
docker info >nul 2>&1
if %errorlevel% neq 0 (
    echo   [X] Docker Desktop is NOT running
    echo       Open Docker Desktop first
) else (
    echo   [OK] Docker Desktop is running
)
echo.

REM Check containers
echo [2/5] Docker Containers:
docker-compose ps
echo.

REM Check if containers are healthy
echo [3/5] Container Health:
docker-compose exec db pg_isready -U postgres >nul 2>&1
if %errorlevel% neq 0 (
    echo   [X] PostgreSQL - NOT READY or NOT RUNNING
) else (
    echo   [OK] PostgreSQL - Running
)

docker-compose exec redis redis-cli ping >nul 2>&1
if %errorlevel% neq 0 (
    echo   [X] Redis - NOT READY or NOT RUNNING
) else (
    echo   [OK] Redis - Running
)
echo.

REM Check Python venv
echo [4/5] Python Environment:
if exist "venv\Scripts\python.exe" (
    echo   [OK] Virtual environment exists
    call venv\Scripts\python.exe --version
) else (
    echo   [X] Virtual environment NOT FOUND
    echo       Run: setup.bat
)
echo.

REM Check API
echo [5/5] API Server:
curl -s http://localhost:8000/health >nul 2>&1
if %errorlevel% neq 0 (
    echo   [X] API is NOT running on port 8000
    echo       Run: start.bat
) else (
    echo   [OK] API is running
    echo   Response:
    curl -s http://localhost:8000/health
)
echo.
echo.

echo ============================================
echo    Recommended Actions
echo ============================================
echo.

if not exist "venv\Scripts\python.exe" (
    echo 1. Run setup.bat to create virtual environment
    echo 2. Then run start.bat
) else (
    curl -s http://localhost:8000/health >nul 2>&1
    if %errorlevel% neq 0 (
        echo 1. Run start.bat to start the API server
    ) else (
        echo System is running normally!
        echo.
        echo Open in browser:
        echo   http://localhost:8000/docs
    )
)
echo.
pause
