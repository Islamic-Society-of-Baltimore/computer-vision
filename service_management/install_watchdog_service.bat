@echo off
echo Installing WatchdogService2...

REM Stop and remove existing service if it exists
C:\nssm\win32\nssm.exe stop WatchdogService2 >nul 2>&1
C:\nssm\win32\nssm.exe remove WatchdogService2 confirm >nul 2>&1

REM Install the service using full Python path with proper quoting
C:\nssm\win32\nssm.exe install WatchdogService2 "C:\Users\samad\AppData\Local\Programs\Python\Python313\python.exe"
C:\nssm\win32\nssm.exe set WatchdogService2 AppParameters "\"C:\Users\samad\OneDrive\Documents\Computer Vision V5\computer-vision\watchdog.py\""

REM Set the working directory
C:\nssm\win32\nssm.exe set WatchdogService2 AppDirectory "C:\Users\samad\OneDrive\Documents\Computer Vision V5\computer-vision"

REM Set startup type to automatic
C:\nssm\win32\nssm.exe set WatchdogService2 Start SERVICE_AUTO_START

REM Set description
C:\nssm\win32\nssm.exe set WatchdogService2 Description "Watchdog service for Computer Vision V5 - monitors and restarts main.py"

REM Set log files
C:\nssm\win32\nssm.exe set WatchdogService2 AppStdout "C:\Users\samad\OneDrive\Documents\Computer Vision V5\computer-vision\logs\watchdog_stdout.log"
C:\nssm\win32\nssm.exe set WatchdogService2 AppStderr "C:\Users\samad\OneDrive\Documents\Computer Vision V5\computer-vision\logs\watchdog_stderr.log"

REM Rotate logs
C:\nssm\win32\nssm.exe set WatchdogService2 AppRotateFiles 1
C:\nssm\win32\nssm.exe set WatchdogService2 AppRotateBytes 1048576

REM Set service to run as current user for OneDrive access
echo.
echo Setting service to run as user account for OneDrive access...
C:\nssm\win32\nssm.exe set WatchdogService2 ObjectName ".\%USERNAME%" "" 

REM Set restart behavior
C:\nssm\win32\nssm.exe set WatchdogService2 AppThrottle 1500
C:\nssm\win32\nssm.exe set WatchdogService2 AppExit Default Restart
C:\nssm\win32\nssm.exe set WatchdogService2 AppRestartDelay 10000

REM Start the service
C:\nssm\win32\nssm.exe start WatchdogService2

echo Service installation complete!
echo.
echo IMPORTANT: The service is configured to run as %USERNAME%
echo You may need to enter your Windows password when starting the service.
echo.
echo Checking service status...
C:\nssm\win32\nssm.exe status WatchdogService2

pause