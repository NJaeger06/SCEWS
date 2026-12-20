@echo off
cd /d "%~dp0"
python selftest.py && python sdk_test.py
pause
