@echo off
chcp 65001 >nul
set PYTHONIOENCODING=utf-8
cd /d "%~dp0programm"
"%~dp0python\python.exe" -m mailtrace selbsttest
echo.
pause
