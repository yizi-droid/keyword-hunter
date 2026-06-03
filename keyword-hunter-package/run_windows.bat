@echo off
chcp 65001 >nul
title Keyword Hunter — Free Keyword Research

cd /d "%~dp0"

echo.
echo ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
echo   Keyword Hunter — Free Keyword Research
echo ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
echo.

:: Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found.
    echo.
    echo   Please install Python from:
    echo   https://www.python.org/downloads/
    echo.
    echo   IMPORTANT: Check "Add Python to PATH" during install.
    echo   Then double-click this file again.
    echo.
    pause
    exit /b 1
)

for /f "tokens=2" %%v in ('python --version 2^>^&1') do set PYVER=%%v
echo [OK] Python %PYVER% detected

:: Install requests silently
python -m pip install requests --quiet --disable-pip-version-check >nul 2>&1
echo [OK] Dependencies ready
echo.

echo ┌─────────────────────────────────────────────
echo │  STEP 1 — Paste the path to your Google
echo │           Keyword Planner CSV file.
echo │
echo │  (No CSV yet? Open tutorial.html in your
echo │   browser — 5-minute setup guide.)
echo └─────────────────────────────────────────────
echo.
set /p CSV_PATH=  CSV file path:

:: Strip surrounding quotes if present
set CSV_PATH=%CSV_PATH:"=%

if not exist "%CSV_PATH%" (
    echo.
    echo [ERROR] File not found: %CSV_PATH%
    echo         Check the path and try again.
    pause
    exit /b 1
)

echo.
echo ┌─────────────────────────────────────────────
echo │  STEP 2 — Enter your niche keyword
echo │  Example: pet mental health
echo │           K-12 teacher tools
echo └─────────────────────────────────────────────
echo.
set /p SEED=  Seed keyword:

if "%SEED%"=="" (
    echo [ERROR] No keyword entered.
    pause
    exit /b 1
)

echo.
echo Generating report...
echo.

python keyword_hunter.py --csv "%CSV_PATH%" "%SEED%"

echo.
echo ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
echo   Done! Your report is in the reports\ folder.
echo   Double-click the HTML file to open it.
echo ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
echo.

:: Auto-open reports folder
explorer reports\

pause
