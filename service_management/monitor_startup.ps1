# PowerShell script to monitor the startup process in real-time
Write-Host "===== Real-time Startup Monitor =====" -ForegroundColor Green
Write-Host ""

# Function to check process
function Check-Process {
    param($ProcessName, $CommandLine)
    $proc = Get-WmiObject Win32_Process | Where-Object { $_.CommandLine -like "*$CommandLine*" }
    if ($proc) {
        Write-Host "[OK] $ProcessName is running (PID: $($proc.ProcessId))" -ForegroundColor Green
        return $true
    } else {
        Write-Host "[X] $ProcessName is NOT running" -ForegroundColor Red
        return $false
    }
}

# Monitor loop
$startTime = Get-Date
Write-Host "Starting monitoring at $startTime"
Write-Host "Press Ctrl+C to stop"
Write-Host ""

while ($true) {
    $elapsed = [math]::Round(((Get-Date) - $startTime).TotalSeconds)
    Write-Host "`n[$elapsed seconds] Checking status..." -ForegroundColor Yellow
    
    # Check service
    $service = Get-Service -Name "WatchdogService2" -ErrorAction SilentlyContinue
    if ($service) {
        Write-Host "Service Status: $($service.Status)" -ForegroundColor $(if($service.Status -eq 'Running'){'Green'}else{'Red'})
    } else {
        Write-Host "Service Status: NOT FOUND" -ForegroundColor Red
    }
    
    # Check processes
    Check-Process "Watchdog" "watchdog.py" | Out-Null
    Check-Process "Main Application" "main.py" | Out-Null
    
    # Check latest log entries
    if (Test-Path "logs\watchdog.log") {
        $lastLog = Get-Content "logs\watchdog.log" -Tail 1
        Write-Host "Last log: $lastLog" -ForegroundColor Gray
    }
    
    Start-Sleep -Seconds 3
}