@echo off
cd /d "%~dp0"
if not defined SECRET_KEY (echo Please set SECRET_KEY first & pause & exit /b 1)
py app.py
pause
