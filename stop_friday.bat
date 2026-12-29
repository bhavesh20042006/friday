@echo off
echo Stopping FRIDAY background processes...

if not exist "data" mkdir "data"
echo stop > "data\friday_server.stop"

:: Gracefully and forcefully stop both the watchdog supervisor and FRIDAY dashboard processes
powershell -Command "Get-CimInstance Win32_Process | Where-Object { ($_.Name -eq 'python.exe' -or $_.Name -eq 'pythonw.exe') -and ($_.CommandLine -match 'friday_watchdog\.py' -or $_.CommandLine -match '-m friday\s+dashboard') } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }" >nul 2>&1

echo.
echo FRIDAY has been stopped.
pause
