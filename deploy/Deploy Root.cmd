@echo off
setlocal
cd /d "%~dp0"
echo ==================================================
echo  Vizio V655-J09 root trigger - standalone deploy
echo ==================================================
echo.
set /p TVIP=Enter the TV IP address (e.g. 192.168.1.17): 
if "%TVIP%"=="" goto :eof
echo.
echo Note: the TV will show a 4-digit pairing PIN - type it below.
echo.
python deploy.py --tv %TVIP% --port 8099
pause
