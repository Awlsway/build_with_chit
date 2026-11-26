@echo off
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0service-ui.ps1" -Mode Install
pause
