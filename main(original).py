import cv2
import numpy as np
from ultralytics import YOLO
from tracker import CentroidTracker
from datetime import datetime, timedelta
import time
from google.cloud import bigquery
import argparse
from vidgear.gears import CamGear

# Add 'backpack' and 'vehicle' classes to desired_classes
desired_classes = ['person', 'backpack', 'suitcase', 'handbag']
vehicle_classes = ['car', 'motorcycle', 'bus', 'truck', 'bicycle']
confidence_threshold = 0.1  # Confidence threshold for detecting objects
alert_threshold = 10  # Threshold for triggering an alert
max_counts = []
minute_max = 0
start_time = time.time()

def parse_arguments():
    parser = argparse.ArgumentParser(description='Object Detection')
    parser.add_argument('--rtsp_url', type=str, help='RTSP URL of the video stream')
    parser.add_argument('--youtube_url', type=str, help='YouTube URL of the video stream')
    args = parser.parse_args()
    return args

def main():
    global minute_max, max_counts, start_time

    # Parse command-line arguments
    args = parse_arguments()

    # Initialize BigQuery client
    client = bigquery.Client.from_service_account_json('isb-bigquery-project.json')
    table_id = "isb-bigquery-project.computer_vision.traffic_patterns"

    # Initialize the video stream with rtsp url or youtube url
    if args.rtsp_url:
        cap = CamGear(source=args.rtsp_url, stream_mode=True, logging=True).start()
    elif args.youtube_url:
        cap = CamGear(source=args.youtube_url, stream_mode=True, logging=True).start()
    else:
        print("Error: Please provide either --rtsp_url or --youtube_url.")
        return

    if cap is None:
        print("Error: Unable to open video stream.")
        return

    # Load the YOLOv8 model
    model = YOLO('yolov8n.pt')  # Using the YOLOv8 nano model for fast inference

    # COCO dataset labels for YOLOv8
    labels = model.names

    frame_count = 0
    skip_frames = 3  # Process every other frame
    frames_to_skip = 0  # Frames to skip interactively

    # Bird's eye view window setup
    bird_eye_view = np.zeros((500, 500, 3), dtype=np.uint8)
    heatmap = np.zeros((500, 500), dtype=np.float32)

    # Initialize centroid tracker
    ct = CentroidTracker()

    while True:
        frame = cap.read()
        if frame is None:
            print("Error: No frame received.")
            break

        frame_count += 1

        # Skip frames interactively
        if frames_to_skip > 0:
            frames_to_skip -= 1
            continue

        # Process every other frame
        if frame_count % skip_frames != 0:
            continue

        # Perform object detection
        results = model(frame)

        # Count the number of detected persons and vehicles with high confidence
        person_count = 0
        backpack_count = 0
        vehicle_count = 0
        rects = []


        # Draw bounding boxes for desired classes and vehicles
        for result in results:
            for box in result.boxes:
                confidence = box.conf[0].item()  # Confidence score
                if confidence > confidence_threshold:
                    class_id = int(box.cls[0])
                    label = labels[class_id]
                    x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
                    if label in desired_classes:
                        if label == 'person':
                            person_count += 1
                        elif label == 'backpack':
                            backpack_count += 1
                        rects.append((x1, y1, x2, y2))
                        cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)  # Green boxes for desired classes
                    elif label in vehicle_classes:
                        vehicle_count += 1
                        rects.append((x1, y1, x2, y2))
                        cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 0, 255), 2)  # Red boxes for vehicles

        # Append counts to max_counts
        max_counts.append((datetime.now(), person_count, backpack_count))

        # Insert data into BigQuery every 30 seconds
        if time.time() - start_time >= 30:
            rows_to_insert = [
                {
                    "time": row[0].isoformat(),
                    "camera_model_number": "test_feed",
                    "rtsp_url": args.rtsp_url if args.rtsp_url else args.youtube_url,
                    "max_people_detected": row[1],
                    "max_backpacks_detected": row[2],
                }
                for row in max_counts
            ]
            errors = client.insert_rows_json(table_id, rows_to_insert, row_ids=[None]*len(rows_to_insert))
            if errors:
                print(f"Encountered errors while inserting rows: {errors}")
            max_counts = []
            start_time = time.time()

        # Display counts on the video frame
        cv2.putText(frame, f"Persons: {person_count}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
        cv2.putText(frame, f"Backpacks: {backpack_count}", (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
        cv2.putText(frame, f"Vehicles: {vehicle_count}", (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)

        # Display the resulting frame
        cv2.imshow('frame', frame)

        # Display person count on the bird's eye view
        cv2.putText(bird_eye_view, f"Persons: {person_count}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

        # Apply colormap to heatmap
        heatmap_img = cv2.applyColorMap((heatmap / heatmap.max() * 255).astype(np.uint8), cv2.COLORMAP_JET)

        # Display heatmap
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
        elif key == ord('t'):  # Skip 10 seconds assuming ~30 FPS
            frames_to_skip = 300

    cv2.destroyAllWindows()
    if args.rtsp_url:
        cap.release()
    elif args.youtube_url:
        cap.stop()

if __name__ == "__main__":
    main()