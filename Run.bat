@echo off
cd /d "%~dp0"
if exist ".git" (
    git pull --ff-only -q
    if errorlevel 1 echo Update skipped: local changes or no network.
)
python -m pip install -q --disable-pip-version-check -r requirements.txt
if errorlevel 1 (
    echo Failed to install requirements.
    pause
    exit /b 1
)
python .\AI_to_Word_Optimizer.py
pause