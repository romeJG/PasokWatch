@echo off
REM PasokWatch - Simplified Setup for Windows
REM This script handles common installation issues

echo ============================================
echo    PasokWatch - Setup
echo ============================================
echo.

REM Check Python
echo [1/5] Checking Python...
python --version
if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Python is not installed or not in PATH!
    echo Download from: https://www.python.org/downloads/
    echo.
    pause
    exit /b 1
)
echo.

REM Create virtual environment
echo [2/5] Creating virtual environment...
if exist "venv\Scripts\python.exe" (
    echo Virtual environment already exists.
    echo To recreate, delete the 'venv' folder first.
) else (
    python -m venv venv
    echo Virtual environment created.
)
echo.

REM Activate venv
echo [3/5] Activating virtual environment...
call venv\Scripts\activate.bat
echo.

REM Upgrade pip first
echo [4/5] Upgrading pip and build tools...
python -m pip install --upgrade pip setuptools wheel
echo.

REM Install requirements
echo [5/5] Installing Python packages...
echo This may take 5-10 minutes...
echo.

REM Try installing with --no-cache-dir to avoid corrupted wheels
pip install --no-cache-dir -r requirements.txt

if %errorlevel% neq 0 (
    echo.
    echo [WARNING] Some packages may have failed to install.
    echo Trying alternative installation...
    echo.
    
    REM Install core packages without problematic ones
    pip install fastapi uvicorn sqlalchemy asyncpg alembic
    pip install httpx beautifulsoup4 lxml
    pip install pdfplumber PyPDF2 Pillow
    pip install redis celery python-dotenv python-dateutil
    pip install structlog pytest pytest-asyncio
    
    echo.
    echo Core packages installed. Some optional features may not work.
)
echo.

REM Create .env if not exists
echo Creating configuration file...
if not exist ".env" (
    copy .env.example .env >nul
    echo .env file created.
) else (
    echo .env file already exists.
)
echo.

REM Start Docker services
echo ============================================
echo    Starting Docker Services
echo ============================================
echo.

docker info >nul 2>&1
if %errorlevel% neq 0 (
    echo [WARNING] Docker Desktop is not running.
    echo.
    echo To use the database, please:
    echo   1. Open Docker Desktop
    echo   2. Run: docker-compose up -d db redis
    echo.
) else (
    echo Starting PostgreSQL and Redis...
    docker-compose up -d db redis
    
    echo.
    echo Waiting for database to be ready...
    timeout /t 10 /nobreak >nul
    
    echo.
    echo Running database migrations...
    alembic upgrade head
)
echo.

echo ============================================
echo    Setup Complete!
echo ============================================
echo.
echo Next steps:
echo   1. Run: start.bat
echo   2. Open: http://localhost:8000/docs
echo.
echo To stop: Press Ctrl+C in the start.bat window
echo          or run: stop.bat
echo.
pause
