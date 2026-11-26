@echo off
echo This checks only the protected private input copies in LAN2.
echo It does not change databases, drivers, services or registry settings.
"%~dp0.venv\Scripts\python.exe" "%~dp0tools\diagnose-access.py"
pause
