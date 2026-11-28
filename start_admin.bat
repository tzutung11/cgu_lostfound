@echo off
cd /d "%~dp0"
if not defined SECRET_KEY (echo Please set SECRET_KEY first & pause & exit /b 1)
if not defined ADMIN_PASSWORD (echo Please set ADMIN_PASSWORD first & pause & exit /b 1)
py admin_app.py
pause
