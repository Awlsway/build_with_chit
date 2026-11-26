@echo off
setlocal
set PROOF_MIS_PASSWORD=
echo Enter your actual MIS database password below. Input is hidden.
echo The password is used in memory only. Do not send it in chat.
"%~dp0.venv\Scripts\python.exe" "%~dp0tools\probe-access.py"
pause
endlocal
