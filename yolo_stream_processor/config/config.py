import os
import yaml
from typing import Dict, Any

class Config:
    def __init__(self, config_path: str = 'config.yaml'):
        self.config_path = config_path
        self.config: Dict[str, Any] = self._load_config()

    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from YAML file."""
        try:
            with open(self.config_path, 'r') as config_file:
                config = yaml.safe_load(config_file)
            return config
        except FileNotFoundError:
            raise FileNotFoundError(f"Configuration file not found: {self.config_path}")
        except yaml.YAMLError as e:
            raise ValueError(f"Error parsing YAML configuration: {e}")

    def get(self, key: str, default: Any = None) -> Any:
        """Get a configuration value by key."""
        return self.config.get(key, default)

    def get_stream_config(self, stream_name: str) -> Dict[str, Any]:
        """Get configuration for a specific stream."""
        streams = self.get('streams', {})
        return streams.get(stream_name, {})

    def get_bigquery_config(self) -> Dict[str, Any]:
        """Get BigQuery configuration."""
        return self.get('bigquery', {})

    def get_twilio_config(self) -> Dict[str, Any]:
        """Get Twilio configuration."""
        return self.get('twilio', {})

    def is_yolo_disabled(self) -> bool:
        """Check if YOLO processing is disabled."""
        return self.get('disable_yolo', False)

    def is_bigquery_disabled(self) -> bool:
        """Check if BigQuery uploads are disabled."""
        return self.get('disable_bigquery', False)

    def is_twilio_disabled(self) -> bool:
        """Check if Twilio alerts are disabled."""
        return self.get('disable_twilio', False)

    def is_debug_mode(self) -> bool:
        """Check if debug mode is enabled."""
        return self.get('debug_mode', False)

    def get_yolo_model_path(self, model_name: str = None) -> str:
        """
        Get the path to the YOLO model weights.
        
        Args:
            model_name (str, optional): Name of the model file. If None, uses the default from config.

        Returns:
            str: Full path to the model weights file.
        """
        if model_name is None:
            model_name = self.get('yolo_model', 'yolov10n.pt')
        return os.path.join(os.path.dirname(os.path.dirname(__file__)), 'models', 'weights', model_name)


    def get_frame_size(self) -> tuple:
        """Get the frame size for resizing."""
        return (self.get('frame_width', 1280), self.get('frame_height', 960))

    def get_desired_classes(self) -> list:
        """Get the list of desired classes for detection."""
        return self.get('desired_classes', ['person'])

    def get_vehicle_classes(self) -> list:
        """Get the list of vehicle classes for detection."""
        return self.get('vehicle_classes', [])

    def get_confidence_threshold(self) -> float:
        """Get the confidence threshold for object detection."""
        return self.get('confidence_threshold', 0.1)

    def get_skip_frames(self) -> int:
        """Get the number of frames to skip between processing."""
        return self.get('skip_frames', 3)

    def get_people_threshold(self) -> int:
        """Get the threshold for people count to trigger alerts."""
        return self.get('people_threshold', 20)

    def get_counting_interval(self) -> int:
        """Get the interval for counting objects."""
        return self.get('counting_interval', 30)

    def get_upload_interval(self) -> int:
        """Get the interval for uploading data to BigQuery."""
        return self.get('upload_interval', 5)

# Usage example:
# config = Config()
# yolo_model_path = config.get_yolo_model_path()