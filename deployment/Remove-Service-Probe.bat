@echo off
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0service-account-test.ps1" -Mode Remove
pause
