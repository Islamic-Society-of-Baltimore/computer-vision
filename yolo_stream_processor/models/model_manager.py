import logging
from typing import Dict, Optional
import queue
from .yolo_model import YOLOModel

class ModelManager:
    def __init__(self, config):
        self.config = config
        self.models: Dict[str, Optional[YOLOModel]] = {
            'yolov10n.pt': None,
            'yolov10s.pt': None,
            'yolov10m.pt': None,
            'yolov10l.pt': None,
            'yolov10x.pt': None,
        }
        self.current_model_name: str = self.config.get('yolo_model', 'yolov10n.pt')
        self.current_model: Optional[YOLOModel] = None
        self.load_model(self.current_model_name)

    def load_model(self, model_name: str) -> None:
        """
        Load a specific YOLO model.
        
        Args:
            model_name (str): Name of the model to load.
        """
        if model_name not in self.models:
            raise ValueError(f"Unknown model name: {model_name}")

        if self.models[model_name] is None:
            logging.info(f"Loading new model: {model_name}")
            model_path = self.config.get_yolo_model_path(model_name)
            self.models[model_name] = YOLOModel(
                model_path,
                self.config.get_confidence_threshold(),
                self.config.get_desired_classes(),
                self.config.get_vehicle_classes()
            )

        self.current_model = self.models[model_name]
        self.current_model_name = model_name
        logging.info(f"Switched to model: {model_name}")

    def get_current_model(self) -> YOLOModel:
        """
        Get the currently active YOLO model.
        
        Returns:
            YOLOModel: The current active YOLO model.
        """
        if self.current_model is None:
            raise RuntimeError("No model currently loaded")
        return self.current_model

    def clear_queues(self, queues: Dict[str, 'queue.Queue']) -> None:
        """
        Clear all queues when switching models.
        
        Args:
            queues (Dict[str, queue.Queue]): Dictionary of queues to clear.
        """
        for queue in queues.values():
            while not queue.empty():
                queue.get()

# Usage example:
# model_manager = ModelManager(config)
# model_manager.load_model('yolov10s.pt')
# current_model = model_manager.get_current_model()
# processed_frame, counts = current_model.process_frame(frame)