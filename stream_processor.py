import cv2
import numpy as np
from ultralytics import YOLO
import time
import pytz
from google.cloud import bigquery
from vidgear.gears import CamGear
import yaml
from twilio.rest import Client
import threading
import queue
import logging
from control_window import ControlWindow
import torch
import torchvision.transforms as transforms


logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class StreamProcessor:
    def __init__(self, config):
        self.config = config
        self.streams = {}
        self.queues = {}
        self.stop_event = threading.Event()
        
        self.models = {
            'yolov10x.pt': None,
            'yolov10l.pt': None,
            'yolov10m.pt': None,
            'yolov10s.pt': None,
        }
        self.current_model_name = self.config['yolo_model']
        self.current_model = None
        
        if not self.config['disable_yolo']:
            self.load_model(self.current_model_name)
        
        if not self.config['disable_bigquery']:
            self.bq_client = bigquery.Client.from_service_account_json(self.config['bigquery']['service_account_file'])
            self.table_id = f"{self.config['bigquery']['project_id']}.{self.config['bigquery']['dataset_id']}.{self.config['bigquery']['table_id']}"
        
        if not self.config['disable_twilio']:
            self.twilio_client = Client(self.config['twilio']['account_sid'], self.config['twilio']['auth_token'])
        
        self.max_counts = []
        self.start_time = time.time()
        self.last_upload_time = time.time()

         # Add these lines to control YOLO logging
        import logging
        logging.getLogger("ultralytics").setLevel(logging.WARNING)  # Only show warnings and errors from YOLO
        
        # Optional: Create a custom logger for StreamProcessor
        self.logger = logging.getLogger("StreamProcessor")
        if self.config.get('debug_mode', False):
            self.logger.setLevel(logging.DEBUG)
        else:
            self.logger.setLevel(logging.INFO)
            
        # Modify BigQuery upload logging to debug level
        self.upload_count = 0
        
        self.control_window = None
        if self.config['debug_mode']:
            self.control_window = ControlWindow(self)

    def load_model(self, model_name):
        if self.models[model_name] is None:
            logging.info(f"Loading new model: {model_name}")
            self.models[model_name] = YOLO(model_name)
        self.current_model = self.models[model_name]
        self.current_model_name = model_name
        logging.info(f"Switched to model: {model_name}")
        
        for queue in self.queues.values():
            while not queue.empty():
                queue.get()

    def preprocess_image(self, frame):
        # Convert BGR to RGB
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Convert to PyTorch tensor
        frame_tensor = torch.from_numpy(frame_rgb).permute(2, 0, 1).float().div(255.0).unsqueeze(0)
        
        # Move to GPU
        frame_tensor = frame_tensor.cuda()
        
        # Resize
        resize = transforms.Resize((self.config['frame_height'], self.config['frame_width']))
        frame_resized = resize(frame_tensor)
        
        return frame_resized

    def tensor_to_numpy(self, tensor):
        # Move tensor to CPU, convert to numpy, and ensure it's in the correct format for OpenCV
        numpy_image = tensor.squeeze(0).permute(1, 2, 0).mul(255).byte().cpu().numpy()
        return cv2.cvtColor(numpy_image, cv2.COLOR_RGB2BGR)  # Convert back to BGR for OpenCV

    def process_results(self, results, frame_tensor, stream_name, stream_url):
        # Convert tensor to numpy for OpenCV operations
        frame = self.tensor_to_numpy(frame_tensor)
        
        person_count = 0
        backpack_count = 0
        vehicle_count = 0
        
        for result in results:
            boxes = result.boxes.cpu().numpy()  # Move boxes to CPU and convert to numpy
            for box in boxes:
                confidence = box.conf[0]
                if confidence > self.config['confidence_threshold']:
                    class_id = int(box.cls[0])
                    label = self.current_model.names[class_id]
                    x1, y1, x2, y2 = map(int, box.xyxy[0])
                    
                    if label in self.config['desired_classes']:
                        if label == 'person':
                            person_count += 1
                        elif label == 'backpack':
                            backpack_count += 1
                        cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                    elif label in self.config['vehicle_classes']:
                        vehicle_count += 1
                        cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 0, 255), 2)
        
        cv2.putText(frame, f"{stream_name} - Persons: {person_count}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
        cv2.putText(frame, f"Backpacks: {backpack_count}", (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
        cv2.putText(frame, f"Vehicles: {vehicle_count}", (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
        cv2.putText(frame, f"Model: {self.current_model_name}", (frame.shape[1] - 300, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
        
        self.update_counts(stream_name, stream_url, person_count, backpack_count)
        self.check_alerts(stream_name, person_count)
        
        return frame

    def process_stream(self, stream_url, stream_name):
        cap = cv2.VideoCapture(stream_url)
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # Add this line
        
        # Optional performance settings
        # These can help reduce latency and CPU usage
        cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc('M', 'J', 'P', 'G'))
        cap.set(cv2.CAP_PROP_FPS, 30)

        frame_count = 0
        
        while not self.stop_event.is_set():
            ret, frame = cap.read()
            if not ret:
                break
            
            frame_count += 1
            if frame_count % self.config['skip_frames'] != 0:
                continue
            
            if self.config['resize_frame']:
                frame_tensor = self.preprocess_image(frame)
            else:
                frame_tensor = torch.from_numpy(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)).permute(2, 0, 1).float().div(255.0).unsqueeze(0).cuda()
            
            if not self.config['disable_yolo'] and self.current_model:
                results = self.current_model(frame_tensor)
                processed_frame = self.process_results(results, frame_tensor, stream_name, stream_url)
            else:
                processed_frame = self.tensor_to_numpy(frame_tensor)
            
            self.queues[stream_name].put(processed_frame)
        
        cap.release()

    def update_counts(self, stream_name, stream_url, person_count, backpack_count):
        current_time = time.time()
        if current_time - self.start_time >= self.config['counting_interval']:
            self.max_counts.append({
                "time": time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime()),
                "camera_model_number": self.config['streams'].get(stream_name, {}).get('camera_model_number', ''),
                "rtsp_url": stream_url,
                "max_people_detected": person_count,
                "max_backpacks_detected": backpack_count,
            })
            self.start_time = current_time

    def check_alerts(self, stream_name, person_count):
        if not self.config['disable_twilio'] and person_count > self.config['people_threshold']:
            current_time = time.time()
            if current_time - self.last_upload_time >= 60:
                alert_message = f"Alert: {person_count} people detected in {stream_name}, exceeding threshold of {self.config['people_threshold']}."
                self.send_sms_alert(alert_message)
                self.last_upload_time = current_time

    def send_sms_alert(self, message):
        try:
            message = self.twilio_client.messages.create(
                body=message,
                from_=self.config['twilio']['from_number'],
                to=self.config['twilio']['to_number']
            )
            print(f"SMS alert sent: {message.sid}")
        except Exception as e:
            print(f"Failed to send SMS: {e}")

    def upload_to_bigquery(self):
        if not self.config['disable_bigquery'] and self.max_counts:
            try:
                errors = self.bq_client.insert_rows_json(self.table_id, self.max_counts)
                if errors:
                    print(f"Encountered errors while inserting rows: {errors}")
                    for error in errors:
                        print(f"Error details: {error}")
                else:
                    print(f"Successfully uploaded {len(self.max_counts)} rows to BigQuery")
                self.max_counts = []
            except Exception as e:
                print(f"An error occurred during BigQuery upload: {e}")

    def stop(self):
        logging.info("Stopping StreamProcessor...")
        self.stop_event.set()
        for thread in self.streams.values():
            thread.join()
        cv2.destroyAllWindows()
        logging.info("StreamProcessor stopped.")

    def start(self):
        for stream_name, stream_config in self.config['streams'].items():
            stream_url = stream_config['url']
            self.queues[stream_name] = queue.Queue(maxsize=1)
            thread = threading.Thread(target=self.process_stream, args=(stream_url, stream_name))
            thread.start()
            self.streams[stream_name] = thread
        
        try:
            while not self.stop_event.is_set():
                for stream_name in self.streams:
                    if not self.queues[stream_name].empty():
                        frame = self.queues[stream_name].get()
                        cv2.imshow(stream_name, frame)
                
                if self.control_window:
                    self.control_window.update()
                
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break
                
                current_time = time.time()
                if current_time - self.last_upload_time >= self.config['upload_interval']:
                    logging.info("Uploading to BigQuery...")
                    logging.info(f"Max counts: {self.max_counts}")
                    self.upload_to_bigquery()
                    self.last_upload_time = current_time
        except KeyboardInterrupt:
            logging.info("Keyboard interrupt received. Stopping...")
        finally:
            self.stop()
