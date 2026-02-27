@echo off
REM PasokWatch - Stop All Services
REM This script stops all running services

echo ============================================
echo    PasokWatch - Stopping All Services
echo ============================================
echo.

REM Stop Docker containers
echo Stopping Docker containers...
docker-compose down

echo.
echo All services stopped.
echo.
echo To start again, run: start.bat
echo.
pause
