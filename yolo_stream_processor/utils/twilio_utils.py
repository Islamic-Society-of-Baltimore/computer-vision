from twilio.rest import Client
from twilio.base.exceptions import TwilioRestException
from utils.logger import get_logger
from typing import Any

logger = get_logger(__name__)

class TwilioAlerter:
    def __init__(self, config: Any):
        self.config = config
        twilio_config = self.config.get_twilio_config()
        self.client = Client(twilio_config.get('account_sid'), twilio_config.get('auth_token'))
        self.from_number = twilio_config.get('from_number')
        self.to_number = twilio_config.get('to_number')

    def send_alert(self, message: str) -> None:
        """
        Send an SMS alert using Twilio.
        
        Args:
            message (str): The message to be sent.
        
        Raises:
            TwilioRestException: If there's an error during the SMS sending process.
        """
        try:
            sms = self.client.messages.create(
                body=message,
                from_=self.from_number,
                to=self.to_number
            )
            logger.info(f"SMS alert sent successfully. SID: {sms.sid}")
        except TwilioRestException as e:
            logger.error(f"Failed to send SMS alert: {e}")
            raise
        except Exception as e:
            logger.error(f"An unexpected error occurred while sending SMS alert: {e}")
            raise

# Usage example:
# config = Config()
# alerter = TwilioAlerter(config)
# alerter.send_alert("Alert: High number of people detected in Camera 1")