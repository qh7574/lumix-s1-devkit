@echo off
setlocal
cd /d "%~dp0\..\.."
py -3 "%~dp0launcher.py"
exit /b %errorlevel%
