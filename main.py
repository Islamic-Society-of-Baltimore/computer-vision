import cv2
import numpy as np
from ultralytics import YOLO
from tracker import CentroidTracker
from datetime import datetime, timedelta
import time
import pytz
from google.cloud import bigquery
import argparse
from vidgear.gears import CamGear
import json
from twilio.rest import Client
from utils import parse_arguments, resize_frame

# Define classes for object detection
desired_classes = ['person', 'backpack', 'suitcase', 'handbag']
vehicle_classes = ['car', 'motorcycle', 'bus', 'truck', 'bicycle']

# Set detection thresholds
confidence_threshold = 0.1  # Minimum confidence score for object detection
alert_threshold = 10  # Number of people that triggers an alert

# Initialize global variables
max_counts = []  # List to store maximum counts for each interval
start_time = time.time()  # Track start time for interval calculations
last_upload_time = time.time()  # Track last upload time for BigQuery
COUNTING_INTERVAL = 30  # Interval (in seconds) for counting objects
UPLOAD_INTERVAL = 300  # Interval (in seconds) for uploading data to BigQuery

def parse_arguments():
    parser = argparse.ArgumentParser(description='Object Detection')
    parser.add_argument('--rtsp_url', type=str, help='RTSP URL of the video stream')
    parser.add_argument('--youtube_url', type=str, help='YouTube URL of the video stream')
    parser.add_argument('--disable_bigquery', action='store_true', help='Disable data streaming to BigQuery')
    parser.add_argument('--disable_twilio', action='store_true', help='Disable Twilio SMS alerts')
    parser.add_argument('--people_threshold', type=int, default=20, help='Threshold for sending SMS alert')
    return parser.parse_args()

def load_config():
    with open('config.json', 'r') as config_file:
        return json.load(config_file)

def send_sms_alert(client, from_number, to_number, message):
    if client:
        try:
            message = client.messages.create(
                body=message,
                from_=from_number,
                to=to_number
            )
            print(f"SMS alert sent: {message.sid}")
        except Exception as e:
            print(f"Failed to send SMS: {e}")
    else:
        print("Twilio client not initialized. SMS alert not sent.")

def main():
    global start_time, last_upload_time, max_counts

    # Parse command-line arguments
    args = parse_arguments()
    
    # Load configuration
    config = load_config()

    # Initialize BigQuery client if not disabled
    if not args.disable_bigquery:
        bigquery_config = config['BigQuery']
        client = bigquery.Client.from_service_account_json(bigquery_config['service_account_file'])
        table_id = f"{bigquery_config['project_id']}.{bigquery_config['dataset_id']}.{bigquery_config['table_id']}"
    else:
        client = None
        table_id = None

    # Initialize Twilio client if not disabled
    if not args.disable_twilio:
        twilio_config = config['Twilio']
        twilio_client = Client(twilio_config['account_sid'], twilio_config['auth_token'])
    else:
        twilio_client = None
        twilio_config = None

    # Initialize video stream
    if args.rtsp_url:
        cap = cv2.VideoCapture(args.rtsp_url)
    elif args.youtube_url:
        cap = CamGear(source=args.youtube_url, stream_mode=True, logging=True).start()
    else:
        print("Error: Please provide either --rtsp_url or --youtube_url.")
        return

    if cap is None:
        print("Error: Unable to open video stream.")
        return

    # Load YOLO model
    model = YOLO('yolov8n.pt')  # Using YOLOv8 nano model for fast inference
    labels = model.names

    # Initialize variables for frame processing
    frame_count = 0
    skip_frames = 3  # Process every 3rd frame
    frames_to_skip = 0

    # Initialize visualization windows
    bird_eye_view = np.zeros((500, 500, 3), dtype=np.uint8)
    heatmap = np.zeros((500, 500), dtype=np.float32)

    # Initialize centroid tracker
    ct = CentroidTracker()

    while True:
        # Read frame from video stream
        if args.rtsp_url:
            ret, frame = cap.read()
            if not ret:
                print("Error: Failed to receive frame.")
                break
        elif args.youtube_url:
            frame = cap.read()
            if frame is None:
                print("Error: No frame received.")
                break

        # Add this line here
        frame = resize_frame(frame)

        current_time = time.time()
        frame_count += 1

        # Skip frames if necessary
        if frames_to_skip > 0:
            frames_to_skip -= 1
            continue
        if frame_count % skip_frames != 0:
            continue

        # Perform object detection
        results = model(frame)

        # Initialize counters for detected objects
        person_count = 0
        backpack_count = 0
        vehicle_count = 0
        rects = []

        # Clear the bird's eye view for the new frame
        bird_eye_view.fill(0)

        # Process detection results
        for result in results:
            for box in result.boxes:
                confidence = box.conf[0].item()
                if confidence > confidence_threshold:
                    class_id = int(box.cls[0])
                    label = labels[class_id]
                    x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
                    
                    # Update heatmap and bird's eye view
                    center_x = int((x1 + x2) / 2)
                    center_y = int((y1 + y2) / 2)
                    mapped_x = int(center_x / frame.shape[1] * bird_eye_view.shape[1])
                    mapped_y = int(center_y / frame.shape[0] * bird_eye_view.shape[0])
                    heatmap[mapped_y, mapped_x] += 1
                    cv2.circle(bird_eye_view, (mapped_x, mapped_y), 5, (0, 255, 0), -1)

                    if label in desired_classes:
                        if label == 'person':
                            person_count += 1
                        elif label == 'backpack':
                            backpack_count += 1
                        rects.append((x1, y1, x2, y2))
                        cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                    elif label in vehicle_classes:
                        vehicle_count += 1
                        rects.append((x1, y1, x2, y2))
                        cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 0, 255), 2)

        # Record counts every COUNTING_INTERVAL seconds
        if current_time - start_time >= COUNTING_INTERVAL:
            max_counts.append({
                "time": datetime.now(pytz.UTC).isoformat(),
                "camera_model_number": "test_feed",
                "rtsp_url": args.rtsp_url if args.rtsp_url else args.youtube_url,
                "max_people_detected": person_count,
                "max_backpacks_detected": backpack_count,
            })
            start_time = current_time

        # Upload data to BigQuery every UPLOAD_INTERVAL seconds
        if current_time - last_upload_time >= UPLOAD_INTERVAL and not args.disable_bigquery:
            if max_counts:
                errors = client.insert_rows_json(table_id, max_counts)
                if errors:
                    print(f"Encountered errors while inserting rows: {errors}")
                else:
                    print(f"Successfully uploaded {len(max_counts)} rows to BigQuery")
                max_counts = []
            last_upload_time = current_time

        # Send SMS alert if person count exceeds threshold
        if not args.disable_twilio and person_count > args.people_threshold and current_time - last_upload_time >= 60:
            alert_message = f"Alert: {person_count} people detected, exceeding threshold of {args.people_threshold}."
            send_sms_alert(twilio_client, twilio_config['from_number'], twilio_config['to_number'], alert_message)
            last_upload_time = current_time

        # Display object counts on the frame
        cv2.putText(frame, f"Persons: {person_count}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
        cv2.putText(frame, f"Backpacks: {backpack_count}", (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
        cv2.putText(frame, f"Vehicles: {vehicle_count}", (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)

        # Display the processed frame
        cv2.imshow('frame', frame)

        # Display counts on the bird's eye view
        cv2.putText(bird_eye_view, f"Persons: {person_count}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
        cv2.putText(bird_eye_view, f"Backpacks: {backpack_count}", (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
        cv2.putText(bird_eye_view, f"Vehicles: {vehicle_count}", (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)

        # Apply colormap to heatmap
        heatmap_img = cv2.applyColorMap((heatmap / np.max(heatmap) * 255).astype(np.uint8), cv2.COLORMAP_JET)

        # Display heatmap and bird's eye view
        cv2.imshow('Heatmap', heatmap_img)
        cv2.imshow('Bird Eye View', bird_eye_view)

        # Print person count to the terminal
        print(f"Persons detected: {person_count}")

        # Trigger alert if person count exceeds threshold
        if person_count > alert_threshold:
            print("Alert: High number of people detected!")

        # Handle key presses
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        elif key == ord('s'):  # Skip 100 frames
            frames_to_skip = 100
        elif key == ord('t'):  # Skip 10 seconds (assuming ~30 FPS)
            frames_to_skip = 300

    # Clean up
    cv2.destroyAllWindows()
    if args.rtsp_url:
        cap.release()
    elif args.youtube_url:
        cap.stop()

if __name__ == "__main__":
    main()
