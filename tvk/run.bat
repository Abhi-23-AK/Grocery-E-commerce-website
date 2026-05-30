@echo off
echo Starting Grodiur Django Server...

IF EXIST ".venv\Scripts\activate.bat" (
    echo Activating .venv...
    call .venv\Scripts\activate.bat
) ELSE IF EXIST "grodiur\venv\Scripts\activate.bat" (
    echo Activating grodiur\venv...
    call grodiur\venv\Scripts\activate.bat
) ELSE (
    echo Warning: No virtual environment found. Running with default python...
)

cd grodiur
python manage.py runserver
pause
