@echo off
echo Sai Parayanam Tracker - Development Environment Setup (Windows)
echo ============================================================

REM Check if Python is available
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo Error: Python not found. Please install Python 3.8+ first.
    pause
    exit /b 1
)

echo Found Python:
python --version

REM Create .env file if it doesn't exist
if not exist .env (
    if exist .env.example (
        copy .env.example .env
        echo Created .env file from .env.example
        echo Please edit .env file with your configuration
    ) else (
        echo Error: .env.example not found
        pause
        exit /b 1
    )
) else (
    echo .env file already exists
)

REM Create virtual environment
if not exist venv (
    echo Creating virtual environment...
    python -m venv venv
    if %errorlevel% neq 0 (
        echo Error: Failed to create virtual environment
        pause
        exit /b 1
    )
    echo Virtual environment created
) else (
    echo Virtual environment already exists
)

echo.
echo To activate the virtual environment, run:
echo   venv\Scripts\activate
echo.
echo To install dependencies, run:
echo   venv\Scripts\pip install -r requirements.txt
echo.
echo To initialize the database, run:
echo   venv\Scripts\python -m flask db init
echo   venv\Scripts\python -m flask db migrate -m "Initial migration"
echo   venv\Scripts\python -m flask db upgrade
echo.
echo To run the application, run:
echo   venv\Scripts\python sai_parayanam_tracker.py
echo.
echo To run tests, run:
echo   venv\Scripts\pip install -r requirements-dev.txt
echo   venv\Scripts\python -m pytest tests/
echo.
echo ============================================================
echo Development environment setup instructions provided!
echo Please follow the commands above to complete the setup.
pause