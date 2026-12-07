@echo off
rem Double-click to start SaloneCare on Windows (needs Python and PostgreSQL installed)
cd /d "%~dp0"
py run.py || python run.py
pause
