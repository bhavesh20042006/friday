@echo off
echo Stopping FRIDAY background processes...

:: Use PowerShell to gracefully and forcefully kill all Python processes running the friday module
powershell -Command "Get-CimInstance Win32_Process -Filter \"name='python.exe'\" | Where-Object { $_.CommandLine -match 'friday' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }" >nul 2>&1

echo.
echo FRIDAY has been stopped.
pause
