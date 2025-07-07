import win32serviceutil
import win32service
import win32event
import logging
import os
import subprocess
import sys
import time

def setup_logging():
    logging.basicConfig(
        filename=os.path.join(os.getcwd(), "service.log"),
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s"
    )

class MainPyService(win32serviceutil.ServiceFramework):
    _svc_name_ = "MainPyService"
    _svc_display_name_ = "Main Python Application Service"
    _svc_description_ = "This service runs the main.py script continuously."

    def __init__(self, args):
        super().__init__(args)
        self.stop_event = win32event.CreateEvent(None, 0, 0, None)
        self.running = True
        self.process = None

    def SvcStop(self):
        """Stop the service and terminate the subprocess."""
        self.running = False
        if self.process:
            self.process.terminate()
        win32event.SetEvent(self.stop_event)
        logging.info("Service is stopping...")

    def SvcDoRun(self):
        """Run main.py in a subprocess and restart on crashes."""
        setup_logging()
        logging.info("Service is starting...")
        script_path = os.path.join(os.getcwd(), "main.py")

        while self.running:
            try:
                # Launch main.py as a subprocess
                logging.info("Starting main.py...")
                self.process = subprocess.Popen(
                    [sys.executable, script_path],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE
                )

                # Wait for the subprocess to complete
                stdout, stderr = self.process.communicate()
                if stdout:
                    logging.info(stdout.decode())
                if stderr:
                    logging.error(stderr.decode())

                # If the script exits, restart unless the service is stopping
                if self.running:
                    logging.warning("main.py crashed. Restarting in 5 seconds...")
                    time.sleep(5)

            except Exception as e:
                logging.error(f"Error while running main.py: {e}")
                time.sleep(5)

        logging.info("Service is stopping...")

if __name__ == "__main__":
    win32serviceutil.HandleCommandLine(MainPyService)
