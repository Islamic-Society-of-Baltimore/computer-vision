import cv2
import time
import threading
import queue
from typing import Dict, Any

from models.model_manager import ModelManager
from processors.result_processor import ResultProcessor
from utils.logger import get_logger

logger = get_logger(__name__)

class StreamProcessor:
    def __init__(self, config: Any, model_manager: ModelManager, result_processor: ResultProcessor):
        self.config = config
        self.model_manager = model_manager
        self.result_processor = result_processor
        self.streams: Dict[str, threading.Thread] = {}
        self.queues: Dict[str, queue.Queue] = {}
        self.stop_event = threading.Event()

    def process_stream(self, stream_url: str, stream_name: str):
        """Process a single video stream."""
        cap = cv2.VideoCapture(stream_url)
        frame_count = 0
        
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        logger.info(f"Stream {stream_name} native resolution: {width}x{height}")
        
        while not self.stop_event.is_set():
            ret, frame = cap.read()
            if not ret:
                logger.warning(f"Failed to read frame from stream {stream_name}")
                break
            
            frame_count += 1
            if frame_count % self.config.get_skip_frames() != 0:
                continue
            
            if self.config.get('resize_frame', True):
                frame = cv2.resize(frame, self.config.get_frame_size())
            
            yolo_model = self.model_manager.get_current_model()
            processed_frame, object_counts = yolo_model.process_frame(frame, stream_name)
            
            self.result_processor.process_results(stream_name, stream_url, object_counts)
            
            self.queues[stream_name].put(processed_frame)
        
        cap.release()
        logger.info(f"Stream {stream_name} processing stopped")

    def start(self):
        """Start processing all configured streams."""
        for stream_name, stream_config in self.config.get('streams', {}).items():
            stream_url = stream_config['url']
            self.queues[stream_name] = queue.Queue(maxsize=1)
            thread = threading.Thread(target=self.process_stream, args=(stream_url, stream_name))
            thread.start()
            self.streams[stream_name] = thread
        
        logger.info("All streams started")
        
        try:
            while not self.stop_event.is_set():
                for stream_name in self.streams:
                    if not self.queues[stream_name].empty():
                        frame = self.queues[stream_name].get()
                        cv2.imshow(stream_name, frame)
                
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    logger.info("Quit command received")
                    break
                
                time.sleep(0.01)  # Small sleep to prevent high CPU usage
        except KeyboardInterrupt:
            logger.info("Keyboard interrupt received")
        finally:
            self.stop()

    def stop(self):
        """Stop all stream processing."""
        logger.info("Stopping all streams")
        self.stop_event.set()
        for thread in self.streams.values():
            thread.join()
        cv2.destroyAllWindows()
        logger.info("All streams stopped")

    def switch_model(self, model_name: str):
        """Switch the current YOLO model."""
        self.model_manager.load_model(model_name)
        self.model_manager.clear_queues(self.queues)
        logger.info(f"Switched to model: {model_name}")

# Usage example:
# config = Config()
# model_manager = ModelManager(config)
# result_processor = ResultProcessor(config)
# stream_processor = StreamProcessor(config, model_manager, result_processor)
# stream_processor.start()