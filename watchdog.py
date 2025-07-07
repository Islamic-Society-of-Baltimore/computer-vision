import subprocess
import time
import logging
import os
import psutil
import yaml
from datetime import datetime, timedelta
import sys

# Load configuration
config_file = "watchdog_config.yaml"
if os.path.exists(config_file):
    with open(config_file, 'r') as f:
        config = yaml.safe_load(f)
else:
    # Default configuration if file doesn't exist
    config = {
        'watchdog': {
            'process_name': 'main.py',
            'check_interval': 10,
            'heartbeat': {
                'max_age_seconds': 120,
                'main_heartbeat_file': 'logs/main_heartbeat.txt',
                'watchdog_heartbeat_file': 'logs/watchdog_heartbeat.txt'
            },
            'restart': {
                'delay_seconds': 5,
                'max_attempts': 5,
                'reset_after_seconds': 300
            },
            'logging': {
                'level': 'INFO',
                'file': 'logs/watchdog.log'
            }
        }
    }

# Extract configuration values
PROCESS_NAME = config['watchdog']['process_name']
CHECK_INTERVAL = config['watchdog']['check_interval']
HEARTBEAT_MAX_AGE = config['watchdog']['heartbeat']['max_age_seconds']
MAIN_HEARTBEAT_FILE = config['watchdog']['heartbeat']['main_heartbeat_file']
WATCHDOG_HEARTBEAT_FILE = config['watchdog']['heartbeat']['watchdog_heartbeat_file']
RESTART_DELAY = config['watchdog']['restart']['delay_seconds']
MAX_RESTART_ATTEMPTS = config['watchdog']['restart']['max_attempts']
RESET_ATTEMPTS_AFTER = config['watchdog']['restart']['reset_after_seconds']

# Setup logging with rotation
from concurrent_log_handler import ConcurrentRotatingFileHandler

log_dir = os.path.dirname(config['watchdog']['logging']['file'])
os.makedirs(log_dir, exist_ok=True)

# Create concurrent rotating file handler (10MB per file, keep 5 backups)
handler = ConcurrentRotatingFileHandler(
    config['watchdog']['logging']['file'],
    maxBytes=10*1024*1024,  # 10MB
    backupCount=5
)
handler.setFormatter(logging.Formatter("%(asctime)s - %(levelname)s - %(message)s"))

# Configure root logger
root_logger = logging.getLogger()
root_logger.setLevel(getattr(logging, config['watchdog']['logging']['level']))
root_logger.addHandler(handler)

# Track restart attempts
restart_attempts = 0
last_successful_start = None

def is_process_running():
    """Check if main.py is already running using psutil."""
    try:
        for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
            try:
                if proc.info['name'] in ['python.exe', 'python3.exe', 'python'] and proc.info['cmdline']:
                    if any(PROCESS_NAME in arg for arg in proc.info['cmdline']):
                        return proc
            except (AttributeError, TypeError, psutil.NoSuchProcess):
                continue
        return None
    except Exception as e:
        logging.error(f"Error checking process: {e}")
        return None

def check_heartbeat():
    """Check if main.py's heartbeat is recent."""
    try:
        if not os.path.exists(MAIN_HEARTBEAT_FILE):
            logging.warning(f"Heartbeat file {MAIN_HEARTBEAT_FILE} does not exist")
            return False
        
        # Get file modification time
        mtime = os.path.getmtime(MAIN_HEARTBEAT_FILE)
        last_heartbeat = datetime.fromtimestamp(mtime)
        age = datetime.now() - last_heartbeat
        
        if age.total_seconds() > HEARTBEAT_MAX_AGE:
            logging.warning(f"Heartbeat is stale: {age.total_seconds():.1f} seconds old")
            return False
        
        return True
    except Exception as e:
        logging.error(f"Error checking heartbeat: {e}")
        return False

def kill_process(proc):
    """Forcefully terminate a process."""
    try:
        logging.info(f"Killing process {proc.pid}")
        proc.terminate()
        time.sleep(2)  # Give it time to terminate gracefully
        if proc.is_running():
            proc.kill()  # Force kill if still running
        return True
    except Exception as e:
        logging.error(f"Error killing process: {e}")
        return False

def restart_process():
    """Restart the monitoring script."""
    global restart_attempts, last_successful_start
    
    if restart_attempts >= MAX_RESTART_ATTEMPTS:
        logging.error(f"Maximum restart attempts ({MAX_RESTART_ATTEMPTS}) reached. Giving up.")
        return False
    
    restart_attempts += 1
    logging.info(f"Restarting {PROCESS_NAME}... (attempt {restart_attempts}/{MAX_RESTART_ATTEMPTS})")
    
    try:
        # Use sys.executable to ensure the correct python interpreter is used
        python_executable = sys.executable
        logging.info(f"Using python from: {python_executable}")
        subprocess.Popen([python_executable, PROCESS_NAME], 
                        stdout=subprocess.PIPE, 
                        stderr=subprocess.PIPE)
        last_successful_start = datetime.now()
        return True
    except Exception as e:
        logging.error(f"Failed to restart {PROCESS_NAME}: {e}")
        return False

def update_watchdog_heartbeat():
    """Update watchdog's own heartbeat."""
    try:
        with open(WATCHDOG_HEARTBEAT_FILE, "w") as f:
            f.write(datetime.now().isoformat())
    except Exception as e:
        logging.error(f"Failed to write watchdog heartbeat: {e}")

if __name__ == "__main__":
    logging.info(f"Watchdog started, monitoring {PROCESS_NAME}")
    logging.info(f"Configuration: Check every {CHECK_INTERVAL}s, Heartbeat max age: {HEARTBEAT_MAX_AGE}s")
    
    while True:
        try:
            # Update watchdog's own heartbeat
            update_watchdog_heartbeat()
            
            # Check if process is running
            proc = is_process_running()
            
            if not proc:
                logging.warning(f"{PROCESS_NAME} is not running!")
                time.sleep(RESTART_DELAY)
                restart_process()
            else:
                # Process is running, check heartbeat
                if not check_heartbeat():
                    logging.warning(f"{PROCESS_NAME} is running but not responding (stale heartbeat)")
                    kill_process(proc)
                    time.sleep(RESTART_DELAY)
                    restart_process()
                else:
                    logging.debug(f"{PROCESS_NAME} is running normally (PID: {proc.pid})")
                    
                    # Reset restart attempts if running successfully for a while
                    if last_successful_start and \
                       (datetime.now() - last_successful_start).total_seconds() > RESET_ATTEMPTS_AFTER:
                        if restart_attempts > 0:
                            logging.info(f"Resetting restart attempts counter (was {restart_attempts})")
                            restart_attempts = 0
            
            time.sleep(CHECK_INTERVAL)
            
        except KeyboardInterrupt:
            logging.info("Watchdog stopped by user")
            break
        except Exception as e:
            logging.error(f"Unexpected error in watchdog loop: {e}")
            time.sleep(CHECK_INTERVAL)