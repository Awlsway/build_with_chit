@echo off
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0certificate-cleanup.ps1"
if errorlevel 1 goto finish
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0service-account-test.ps1"
:finish
pause
