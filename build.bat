@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" goto failed
call ".venv\Scripts\activate.bat" || goto failed
python scripts\download_model.py || goto failed
python scripts\build_icon.py || goto failed
python -m PyInstaller --noconfirm --onedir --windowed --name AirControl ^
 --icon assets\icons\aircontrol.ico --noupx ^
 --add-data "config:config" --add-data "assets:assets" ^
 --add-data "ui\styles.qss:ui" --add-data "models\hand_landmarker.task:models" ^
 --collect-binaries mediapipe --collect-data mediapipe --collect-submodules pycaw ^
 --hidden-import PyQt6.QtSvg --hidden-import PyQt6.QtMultimedia ^
 --exclude-module pytest --exclude-module tkinter.test main.py || goto failed
echo Created dist\AirControl\AirControl.exe. Keep the entire dist\AirControl folder together.
exit /b 0
:failed
echo Build failed. Run setup.bat and check the messages above.
exit /b 1
