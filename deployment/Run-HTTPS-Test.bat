@echo off
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0guided-test.ps1" -TrustedHttps
pause
