@echo off
echo Uninstalling FRIDAY Standalone Autonomous Upgrades...

schtasks /delete /tn "FRIDAY-Autonomous-Upgrade" /f

echo.
echo SUCCESS: Standalone scheduler task removed successfully.
pause
