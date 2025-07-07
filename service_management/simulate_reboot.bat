@echo off
echo ===== Simulating System Reboot Behavior =====
echo.

echo 1. Stopping all Python processes (simulating shutdown)...
net stop WatchdogService2 >nul 2>&1
taskkill /F /IM python.exe >nul 2>&1
echo All processes stopped.
echo.

echo 2. Waiting 5 seconds (simulating reboot)...
timeout /t 5 /nobreak >nul
echo.

echo 3. Starting WatchdogService2 (simulating automatic startup)...
net start WatchdogService2
echo.

echo 4. Waiting for service to initialize (15 seconds)...
timeout /t 15 /nobreak >nul
echo.

echo 5. Checking final status...
echo.
echo Service Status:
sc query WatchdogService2 | findstr "STATE"
echo.
echo Running Processes:
echo - Watchdog:
tasklist | findstr /i "python.exe" | findstr /i "watchdog"
echo - Main:
tasklist | findstr /i "python.exe" | findstr /i "main"
echo.
echo Process Details:
wmic process where "commandline like '%%watchdog.py%%' or commandline like '%%main.py%%'" get processid,name,commandline

pause