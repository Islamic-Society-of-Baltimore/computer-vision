# Production Files - Computer Vision V5

## Core Watchdog Files (KEEP THESE)

### watchdog.py
- Production watchdog with heartbeat monitoring
- Detects hung/zombie processes
- Configurable via watchdog_config.yaml
- Works even if main.py doesn't implement heartbeat (falls back to process checking)

### watchdog_config.yaml
- Configuration for watchdog_improved.py
- Sets heartbeat timeout, check intervals, restart limits
- Customize as needed

### headless_utils.py
- Production utility for headless mode
- Prevents GUI errors when running as service
- Required when headless_mode: true in config.yaml

## Service Management Scripts (in service_management/)

### install_watchdog_service.bat
- Installs WatchdogService2 using NSSM
- Run as Administrator
- Uses py.exe for Python version independence


### full_diagnostic.bat
- Comprehensive system check
- Verifies service, Python, config
- Use for troubleshooting

### simulate_reboot.bat
- Tests service auto-start without rebooting
- Verifies watchdog restarts main.py

### monitor_startup.ps1
- Real-time monitoring of service status
- Shows process status every 3 seconds

### check_python_env.bat
- Verifies Python installation
- Checks all required modules

## Usage

1. **For basic watchdog** (current setup):
   - Uses watchdog.py
   - No heartbeat monitoring

2. **For improved watchdog** (recommended):
   - Run switch_to_improved_watchdog.bat
   - Add heartbeat code to main.py:
   ```python
   import headless_utils
   from datetime import datetime
   
   # In your main loop:
   with open("logs/main_heartbeat.txt", "w") as f:
       f.write(datetime.now().isoformat())
   ```

3. **For headless operation**:
   - Already configured in config.yaml
   - headless_utils.py handles GUI calls automatically