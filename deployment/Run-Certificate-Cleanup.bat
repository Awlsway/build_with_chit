@echo off
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0certificate-cleanup.ps1"
pause
