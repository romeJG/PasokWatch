@echo off
REM PasokWatch - Startup Script with Detailed Error Messages
REM This shows exactly what's happening at each step

echo ============================================
echo    PasokWatch - Starting Services
echo ============================================
echo.

REM Check Docker
echo [1/6] Checking Docker...
docker info >nul 2>&1
if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Docker Desktop is not running!
    echo.
    echo ACTION REQUIRED:
    echo   1. Open Docker Desktop from Start Menu
    echo   2. Wait for "Docker Desktop is running" message
    echo   3. Run this script again
    echo.
    pause
    exit /b 1
)
echo [OK] Docker is running
echo.

REM Start containers
echo [2/6] Starting PostgreSQL and Redis containers...
docker-compose up -d db redis
if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Failed to start Docker containers
    echo.
    echo Try running manually to see error:
    echo   docker-compose up -d db redis
    echo.
    pause
    exit /b 1
)
echo [OK] Containers starting...
echo.

REM Wait and check
echo [3/6] Waiting for services (this takes 10-20 seconds)...
echo.
for /l %%i in (1,1,20) do (
    docker-compose exec db pg_isready -U postgres >nul 2>&1 && (
        echo [OK] PostgreSQL is ready after %%i attempts
        goto :db_ready
    )
    echo   Waiting... (attempt %%i/20)
    timeout /t 1 /nobreak >nul
)
echo.
echo [WARNING] PostgreSQL took longer than expected, continuing anyway...
:db_ready
echo.

REM Check venv
echo [4/6] Checking Python virtual environment...
if not exist "venv\Scripts\python.exe" (
    echo.
    echo [ERROR] Virtual environment not found!
    echo.
    echo ACTION REQUIRED:
    echo   Run setup.bat first to install dependencies
    echo.
    pause
    exit /b 1
)
echo [OK] Virtual environment found
echo.

REM Activate venv
echo [5/6] Activating Python environment...
call venv\Scripts\activate.bat
if %errorlevel% neq 0 (
    echo [WARNING] Could not activate venv, trying anyway...
)
echo.

REM Check if FastAPI is installed
echo [6/6] Checking dependencies...
python -c "import fastapi" >nul 2>&1
if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Dependencies not installed!
    echo.
    echo ACTION REQUIRED:
    echo   Run setup.bat to install Python packages
    echo.
    pause
    exit /b 1
)
echo [OK] Dependencies installed
echo.

REM Show what's about to happen
echo ============================================
echo    Starting API Server
echo ============================================
echo.
echo IMPORTANT:
echo   - This window will show server logs
echo   - Keep this window OPEN while using PasokWatch
echo   - Press Ctrl+C to stop the server
echo.
echo API will be available at:
echo   http://localhost:8000
echo   http://localhost:8000/docs
echo.
echo Starting now...
echo.
echo ============================================
echo.

REM Start the server (this command should keep running)
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

REM If we get here, uvicorn exited unexpectedly
echo.
echo ============================================
echo [ERROR] Server stopped unexpectedly!
echo ============================================
echo.
echo Possible causes:
echo   1. Port 8000 is already in use by another program
echo   2. Missing Python dependencies
echo   3. Error in application code
echo.
echo Try these fixes:
echo   1. Run: setup.bat
echo   2. Check if port 8000 is free
echo   3. Look for error messages above
echo.
pause
