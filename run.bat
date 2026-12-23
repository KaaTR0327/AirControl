@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" goto failed
call ".venv\Scripts\activate.bat" || goto failed
python main.py
if errorlevel 1 goto failed
exit /b 0
:failed
echo AirControl could not start. Check the error above and run setup.bat.
pause
exit /b 1
