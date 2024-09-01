import time
from typing import Dict, Any
from utils.bigquery_utils import BigQueryUploader
from utils.twilio_utils import TwilioAlerter
from utils.logger import get_logger

logger = get_logger(__name__)

class ResultProcessor:
    def __init__(self, config: Any):
        self.config = config
        self.max_counts: list = []
        self.start_time = time.time()
        self.last_upload_time = time.time()
        
        self.bigquery_uploader = None
        if not self.config.is_bigquery_disabled():
            self.bigquery_uploader = BigQueryUploader(self.config)
        
        self.twilio_alerter = None
        if not self.config.is_twilio_disabled():
            self.twilio_alerter = TwilioAlerter(self.config)

    def process_results(self, stream_name: str, stream_url: str, object_counts: Dict[str, int]):
        """Process detection results for a single frame."""
        current_time = time.time()
        
        # Update counts
        if current_time - self.start_time >= self.config.get_counting_interval():
            self._update_counts(stream_name, stream_url, object_counts)
            self.start_time = current_time
        
        # Check for alerts
        self._check_alerts(stream_name, object_counts.get('person', 0))
        
        # Upload to BigQuery if interval has passed
        if current_time - self.last_upload_time >= self.config.get_upload_interval():
            self._upload_to_bigquery()
            self.last_upload_time = current_time

    def _update_counts(self, stream_name: str, stream_url: str, object_counts: Dict[str, int]):
        """Update max counts for the current interval."""
        stream_config = self.config.get_stream_config(stream_name)
        self.max_counts.append({
            "time": time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime()),
            "camera_model_number": stream_config.get('camera_model_number', ''),
            "rtsp_url": stream_url,
            "max_people_detected": object_counts.get('person', 0),
            "max_backpacks_detected": object_counts.get('backpack', 0),
        })
        logger.debug(f"Updated max counts for {stream_name}: {self.max_counts[-1]}")

    def _check_alerts(self, stream_name: str, person_count: int):
        """Check if alerts should be sent based on person count."""
        if self.twilio_alerter and person_count > self.config.get_people_threshold():
            alert_message = f"Alert: {person_count} people detected in {stream_name}, exceeding threshold of {self.config.get_people_threshold()}."
            self.twilio_alerter.send_alert(alert_message)
            logger.info(f"Alert sent for {stream_name}: {alert_message}")

    def _upload_to_bigquery(self):
        """Upload accumulated data to BigQuery."""
        if self.bigquery_uploader and self.max_counts:
            try:
                self.bigquery_uploader.upload_rows(self.max_counts)
                logger.info(f"Uploaded {len(self.max_counts)} rows to BigQuery")
                self.max_counts = []
            except Exception as e:
                logger.error(f"Failed to upload to BigQuery: {e}")

# Usage example:
# config = Config()
# result_processor = ResultProcessor(config)
# result_processor.process_results("camera1", "rtsp://...", {"person": 5, "backpack": 2})