from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
import yaml
import json
import logging
from twilio.rest import Client
from twilio.base.exceptions import TwilioException
from datetime import datetime, timedelta
import time

class AlertSystem:
    def __init__(self, config_file="config.yaml", timestamps_file="alert_timestamps.json"):
        self.logger = logging.getLogger(__name__)
        self.config_file = config_file
        self.timestamps_file = timestamps_file
        self.twilio_config, self.unauthorized_hours, self.max_alerts_per_window, self.alert_window_seconds = self.load_config(config_file)
        
        self.alert_state = {
            'alert_timestamps': self.load_alert_timestamps(),
            'max_alerts_per_window': self.max_alerts_per_window,
            'alert_window_seconds': self.alert_window_seconds
        }

        logging.info("Initialized AlertSystem with configuration file: %s", config_file)

    # Retry logic for sending SMS alerts
    @retry(
        stop=stop_after_attempt(3),  # Retry up to 3 times
        wait=wait_exponential(multiplier=1, min=2, max=10),  # Exponential backoff: 2s, 4s, 8s
        retry=retry_if_exception_type(TwilioException),  # Retry only for Twilio-related exceptions
        reraise=True  # Re-raise the exception if all retries fail
    )
    def send_sms_alert(self, message):
        self.twilio_config = self.load_config(self.config_file)[0]
        account_sid = self.twilio_config['account_sid']
        auth_token = self.twilio_config['auth_token']
        client = Client(account_sid, auth_token)

        try:
            client.messages.create(
                body=message,
                from_=self.twilio_config['from_number'],  # Your Twilio phone number
                to=self.twilio_config['to_number']  # Recipient's phone number
            )
            logging.info("SMS alert sent: %s", message)
        except TwilioException as e:
            logging.warning("Transient error while sending SMS: %s. Retrying...", e)
            raise  # Raise exception to trigger retry
        except Exception as e:
            logging.error("Failed to send SMS alert: %s", e)
            raise

    # Function to load configuration values from the config file
    def load_config(self, config_file):
        try:
            with open(config_file, "r") as file:
                config = yaml.safe_load(file)
            logging.info("Configuration loaded successfully from %s", config_file)
        except Exception as e:
            logging.error("Failed to load configuration from %s: %s", config_file, e)
            raise

        twilio_config = config['twilio_config']
        unauthorized_hours = config['unauthorized_hours']
        max_alerts_per_window = config.get('max_alerts_per_window', 3)  # Default to 3 alerts per window
        alert_window_seconds = config.get('alert_window_seconds', 600)  # Default to 600 seconds (10 minutes)

        return twilio_config, unauthorized_hours, max_alerts_per_window, alert_window_seconds

    # Other methods remain the same...


    # Function to load alert timestamps from a JSON file
    def load_alert_timestamps(self):
        try:
            with open(self.timestamps_file, "r") as file:
                alert_timestamps = json.load(file)
                # Convert the timestamps from string back to datetime objects
                logging.info("Loaded %d alert timestamps from %s", len(alert_timestamps), self.timestamps_file)
                return [datetime.fromisoformat(ts) for ts in alert_timestamps]
        except (FileNotFoundError, json.JSONDecodeError):
            logging.warning("Alert timestamps file %s not found or invalid. Starting with an empty list.", self.timestamps_file)
            return []  # If the file doesn't exist or is empty, return an empty list

    # Function to save alert timestamps to the file
    def save_alert_timestamps(self):
        try:
            with open(self.timestamps_file, "w") as file:
                # Convert the datetime objects to ISO format strings
                alert_timestamps = [ts.isoformat() for ts in self.alert_state['alert_timestamps']]
                json.dump(alert_timestamps, file)
            logging.info("Saved %d alert timestamps to %s", len(alert_timestamps), self.timestamps_file)
        except Exception as e:
            logging.error("Failed to save alert timestamps to %s: %s", self.timestamps_file, e)

    # Function to check if current time is within any of the unauthorized hours
    def is_within_unauthorized_hours(self):
        now = datetime.now().time()  # Get current time as time object

        for period in self.unauthorized_hours:
            start_time = datetime.strptime(period['start_time'], "%H:%M:%S").time()
            end_time = datetime.strptime(period['end_time'], "%H:%M:%S").time()

            if start_time <= now <= end_time:
                logging.info("Current time is within unauthorized hours: %s - %s", period['start_time'], period['end_time'])
                return True
            elif start_time > end_time:  # Overnight period
                if now >= start_time or now <= end_time:
                    logging.info("Current time is within unauthorized hours (overnight): %s - %s", period['start_time'], period['end_time'])
                    return True

        logging.debug("Current time is not within unauthorized hours.")
        return False

    # Function to check if the alert should be sent
    def should_send_alert(self, current_time):
        alert_window = timedelta(seconds=self.alert_state['alert_window_seconds'])
        current_alerts = [timestamp for timestamp in self.alert_state['alert_timestamps']
                          if current_time - timestamp < alert_window]

        # Update the list of alert timestamps to only include those within the time window
        self.alert_state['alert_timestamps'] = current_alerts

        if len(self.alert_state['alert_timestamps']) < self.alert_state['max_alerts_per_window']:
            logging.debug("Alert allowed. %d alerts sent in the current window.", len(current_alerts))
            return True
        else:
            logging.warning("Alert limit reached: %d alerts in the current window.", len(current_alerts))
            return False

    # Monitor room and send alerts if necessary
    def monitor_room(self, people_count):
        if self.is_within_unauthorized_hours() and people_count > 0:
            current_time = datetime.now()

            if self.should_send_alert(current_time):
                self.send_sms_alert(f"Alert: {people_count} people are in the room outside of authorized hours!")
                time.sleep(3)
                self.alert_state['alert_timestamps'].append(current_time)
                self.save_alert_timestamps()
        elif people_count > 0:
            logging.info("%d people detected in the room during authorized hours.", people_count)
        else:
            logging.debug("Room is empty or within authorized hours.")
