@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto verify
py -3.11 -c "import struct,sys; assert sys.version_info[:2]==(3,11) and struct.calcsize('P')==8" >nul 2>&1
if errorlevel 1 goto pathpython
py -3.11 -m venv .venv || goto failed
goto verify
:pathpython
python -c "import struct,sys; assert sys.version_info[:2]==(3,11) and struct.calcsize('P')==8" >nul 2>&1 || goto incompatible
python -m venv .venv || goto failed
:verify
call ".venv\Scripts\activate.bat" || goto failed
python -c "import struct,sys; assert sys.version_info[:2]==(3,11) and struct.calcsize('P')==8" || goto incompatible
python -m pip install --disable-pip-version-check -r requirements.txt || goto failed
python -m pip check || goto failed
python scripts\download_model.py || goto failed
python -c "import cv2,numpy,mediapipe,pyautogui,pytest,PyInstaller; from mediapipe.tasks.python.vision import HandLandmarker; from PyQt6 import QtWidgets,QtMultimedia,QtSvg; from pycaw.pycaw import AudioUtilities; import ui.main_window" || goto failed
echo AirControl is ready. Start with run.bat
exit /b 0
:incompatible
echo Install 64-bit Python 3.11 with the Python launcher. Rename any incompatible .venv and retry.
:failed
echo Setup failed. Check the messages above and your connection.
pause
exit /b 1
