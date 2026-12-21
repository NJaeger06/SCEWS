@echo off
cd /d "%~dp0"
python -m PyInstaller --noconfirm SCSAM.spec
if errorlevel 1 exit /b 1
echo Built dist\SCSAM.exe and dist\SCSAM-v0.12.1\SCSAM-Portable.exe
