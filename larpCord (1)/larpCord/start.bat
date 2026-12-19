@echo off
cd /d "%~dp0"
where py >nul 2>nul && (py larpcord.py) || (python larpcord.py)
if errorlevel 1 pause
