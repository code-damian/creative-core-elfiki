@echo off
setlocal
cd /d "%~dp0"
echo Otworz w przegladarce http://127.0.0.1:8766/konto po starcie.
py -3 portal.py
if errorlevel 1 pause
