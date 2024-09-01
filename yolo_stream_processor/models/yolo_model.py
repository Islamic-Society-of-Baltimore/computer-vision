import cv2
import numpy as np
from ultralytics import YOLO
from typing import List, Tuple, Dict, Any

class YOLOModel:
    def __init__(self, model: YOLO, config: Any):
        self.model = model
        self.config = config
        self.confidence_threshold = config.get_confidence_threshold()
        self.desired_classes = config.get_desired_classes()
        self.vehicle_classes = config.get_vehicle_classes()

    def process_frame(self, frame: np.ndarray, stream_name: str) -> Tuple[np.ndarray, Dict[str, int]]:
        """
        Process a single frame with the YOLO model.
        
        Args:
            frame (np.ndarray): Input frame to process.
            stream_name (str): Name of the current stream.
        
        Returns:
            Tuple[np.ndarray, Dict[str, int]]: Processed frame and object counts.
        """
        results = self.model(frame)
        return self._process_results(results, frame, stream_name)

    def _process_results(self, results: List[Any], frame: np.ndarray, stream_name: str) -> Tuple[np.ndarray, Dict[str, int]]:
        """
        Process YOLO results and draw bounding boxes and text on the frame.
        
        Args:
            results (List[Any]): YOLO detection results.
            frame (np.ndarray): Original frame.
            stream_name (str): Name of the current stream.
        
        Returns:
            Tuple[np.ndarray, Dict[str, int]]: Processed frame and object counts.
        """
        object_counts = {cls: 0 for cls in self.desired_classes + self.vehicle_classes}

        for result in results:
            for box in result.boxes:
                confidence = box.conf[0].item()
                if confidence > self.confidence_threshold:
                    class_id = int(box.cls[0])
                    label = self.model.names[class_id]
                    x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())

                    color = (0, 255, 0) if label in self.desired_classes else (0, 0, 255)
                    cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
                    cv2.putText(frame, f"{label}: {confidence:.2f}", (x1, y1 - 10),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)

                    if label in self.desired_classes or label in self.vehicle_classes:
                        object_counts[label] += 1

        # Add overall counts to the frame
        y_offset = 30
        for cls in self.desired_classes + self.vehicle_classes:
            count = object_counts[cls]
            if count > 0:
                text = f"{cls.capitalize()}s: {count}"
                color = (0, 255, 0) if cls in self.desired_classes else (0, 0, 255)
                cv2.putText(frame, text, (10, y_offset), cv2.FONT_HERSHEY_SIMPLEX, 1, color, 2)
                y_offset += 30

        # Add stream name and model name
        cv2.putText(frame, f"Stream: {stream_name}", (10, frame.shape[0] - 60), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
        cv2.putText(frame, f"Model: {self.config.get_yolo_model_path()}", (10, frame.shape[0] - 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)

        return frame, object_counts

# Usage example:
# config = Config()
# yolo_model = YOLOModel(YOLO(config.get_yolo_model_path()), config)
# processed_frame, counts = yolo_model.process_frame(frame, "Camera 1")