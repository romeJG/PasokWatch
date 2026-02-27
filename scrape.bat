@echo off
REM Manual scraping trigger - runs once immediately

echo ============================================
echo    PasokWatch - Manual Scraping Trigger
echo ============================================
echo.

if not exist "venv\Scripts\python.exe" (
    echo ERROR: Virtual environment not found!
    echo Run setup.bat first.
    pause
    exit /b 1
)

call venv\Scripts\activate

echo Starting scraping task...
echo.

python -c "from app.tasks.scraping import scrape_tier1_sources; result = scrape_tier1_sources(); print('Result:', result)"

echo.
echo Scraping complete!
echo Check the database for saved content.
echo.
pause
