@echo off
echo ===== FULL SYSTEM DIAGNOSTIC =====
echo Date: %date% %time%
echo ================================
echo.

echo [1] Current Service Status:
echo ---------------------------
sc query WatchdogService2 2>nul || echo Service not installed
echo.

echo [2] NSSM Configuration:
echo -----------------------
C:\nssm\win32\nssm.exe get WatchdogService2 Application 2>nul || echo Not configured
C:\nssm\win32\nssm.exe get WatchdogService2 AppDirectory 2>nul
C:\nssm\win32\nssm.exe get WatchdogService2 Start 2>nul
echo.

echo [3] Running Python Processes:
echo -----------------------------
wmic process where "name='python.exe'" get processid,commandline 2>nul
echo.

echo [4] Scheduled Tasks Status:
echo ---------------------------
schtasks /query /tn "*" 2>nul | findstr /i "restart vision sms heartbeat" || echo No related tasks found
echo.

echo [5] Event Log Errors (last 24h):
echo --------------------------------
wevtutil qe System "/q:*[System[Provider[@Name='Service Control Manager'] and (EventID=7000 or EventID=7009) and TimeCreated[timediff(@SystemTime) <= 86400000]]]" /f:text /c:5 2>nul || echo No recent service errors
echo.

echo [6] Directory Contents:
echo -----------------------
dir logs\*.log /b 2>nul || echo No log files
echo.

echo [7] Port & Network Check:
echo -------------------------
netstat -an | findstr "LISTENING" | findstr ":80 :443 :8080" || echo No web services listening
echo.

echo [8] Configuration Files:
echo -----------------------
if exist watchdog_config.yaml (
    echo watchdog_config.yaml: FOUND
    echo Settings:
    type watchdog_config.yaml | findstr "process_name max_age check_interval"
) else (
    echo watchdog_config.yaml: NOT FOUND (using defaults)
)
echo.

echo [9] Python Environment:
echo ----------------------
where py >nul 2>&1 && echo py.exe: FOUND || echo py.exe: NOT FOUND
where python >nul 2>&1 && echo python.exe: FOUND || echo python.exe: NOT FOUND
echo.

echo [10] Heartbeat Files:
echo --------------------
dir logs\*heartbeat* /b 2>nul || echo No heartbeat files found
echo.

echo [11] Quick Watchdog Test (10 sec):
echo ----------------------------------
echo Starting test run...
start /B python watchdog.py
timeout /t 10 /nobreak >nul
taskkill /F /IM python.exe /FI "COMMANDLINE eq *watchdog*" >nul 2>&1
echo Test complete. Check logs\watchdog.log for results.
echo.

echo ================================
echo Diagnostic complete. 
echo Run 'type logs\watchdog.log' to see watchdog output
echo ================================
pause