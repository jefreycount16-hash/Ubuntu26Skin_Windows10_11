@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo === Generando assets (wallpaper + iconos) ===
python make_assets.py
if errorlevel 1 goto :err
echo === Compilando Ubuntu26Skin.exe ===
python -m PyInstaller --noconfirm --clean --onefile --windowed ^
  --name "Ubuntu26Skin_Windows10_11" ^
  --icon "assets\icons\ubuntu.ico" ^
  --add-data "assets;assets" ^
  ubuntu_skin.py
if errorlevel 1 goto :err
echo.
echo OK: dist\Ubuntu26Skin_Windows10_11.exe
pause
exit /b 0
:err
echo ERROR en la compilacion. Revisa los mensajes anteriores.
pause
exit /b 1
