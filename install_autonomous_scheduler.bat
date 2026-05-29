@echo off
echo Setting up FRIDAY Standalone Autonomous Upgrades...

:: Create Task to run the VBS script silently every 10 minutes
schtasks /create /tn "FRIDAY-Autonomous-Upgrade" /tr "wscript.exe \"%~dp0run_autonomous_cycle_silent.vbs\"" /sc minute /mo 10 /f

echo.
echo SUCCESS: Windows Task Scheduler registered!
echo FRIDAY will now run an invisible self-improvement cycle every 10 minutes in the background.
pause
