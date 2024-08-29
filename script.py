# import argparse
# import cv2
# import numpy as np
# from ultralytics import YOLO
# from vidgear.gears import CamGear
# from scipy.spatial import distance as dist
# from collections import OrderedDict

# # Centroid Tracker class
# class CentroidTracker:
#     def __init__(self, maxDisappeared=50):
#         self.nextObjectID = 0
#         self.objects = OrderedDict()
#         self.disappeared = OrderedDict()
#         self.maxDisappeared = maxDisappeared

#     def register(self, centroid):
#         self.objects[self.nextObjectID] = centroid
#         self.disappeared[self.nextObjectID] = 0
#         self.nextObjectID += 1

#     def deregister(self, objectID):
#         del self.objects[objectID]
#         del self.disappeared[objectID]

#     def update(self, rects):
#         if len(rects) == 0:
#             for objectID in list(self.disappeared.keys()):
#                 self.disappeared[objectID] += 1
#                 if self.disappeared[objectID] > self.maxDisappeared:
#                     self.deregister(objectID)
#             return self.objects

#         inputCentroids = np.zeros((len(rects), 2), dtype="int")
#         for (i, (startX, startY, endX, endY)) in enumerate(rects):
#             cX = int((startX + endX) / 2.0)
#             cY = int((startY + endY) / 2.0)
#             inputCentroids[i] = (cX, cY)

#         if len(self.objects) == 0:
#             for i in range(0, len(inputCentroids)):
#                 self.register(inputCentroids[i])
#         else:
#             objectIDs = list(self.objects.keys())
#             objectCentroids = list(self.objects.values())
#             D = dist.cdist(np.array(objectCentroids), inputCentroids)
#             rows = D.min(axis=1).argsort()
#             cols = D.argmin(axis=1)[rows]

#             usedRows = set()
#             usedCols = set()

#             for (row, col) in zip(rows, cols):
#                 if row in usedRows or col in usedCols:
#                     continue

#                 objectID = objectIDs[row]
#                 self.objects[objectID] = inputCentroids[col]
#                 self.disappeared[objectID] = 0
#                 usedRows.add(row)
#                 usedCols.add(col)

#             unusedRows = set(range(0, D.shape[0])).difference(usedRows)
#             unusedCols = set(range(0, D.shape[1])).difference(usedCols)

#             if D.shape[0] >= D.shape[1]:
#                 for row in unusedRows:
#                     objectID = objectIDs[row]
#                     self.disappeared[objectID] += 1
#                     if self.disappeared[objectID] > self.maxDisappeared:
#                         self.deregister(objectID)
#             else:
#                 for col in unusedCols:
#                     self.register(inputCentroids[col])

#         return self.objects

# desired_classes = ['person']
# confidence_threshold = 0.2  # Confidence threshold for detecting persons
# alert_threshold = 10  # Threshold for triggering an alert

# def parse_arguments():
#     parser = argparse.ArgumentParser(description="Video Stream Processing")
#     parser.add_argument('--source', type=str, required=True, choices=['youtube', 'rtsp'],
#                         help="Source of the video stream: 'youtube' or 'rtsp'")
#     parser.add_argument('--url', type=str, required=True, help="URL of the video stream")
#     return parser.parse_args()

# def main():
#     args = parse_arguments()

#     # Initialize the video stream
#     stream = CamGear(source=args.url, stream_mode=True, logging=True).start()

#     # Load the YOLOv8 model
#     model = YOLO('yolov8n.pt')  # Using the YOLOv8 nano model for fast inference

#     # COCO dataset labels for YOLOv8
#     labels = model.names

#     frame_count = 0
#     skip_frames = 3  # Process every other frame
#     frames_to_skip = 0  # Frames to skip interactively

#     # Bird's eye view window setup
#     bird_eye_view = np.zeros((500, 500, 3), dtype=np.uint8)
#     heatmap = np.zeros((500, 500), dtype=np.float32)

#     # Initialize centroid tracker
#     ct = CentroidTracker()

#     while True:
#         frame = stream.read()
#         if frame is None:
#             break

#         frame_count += 1

#         # Skip frames interactively
#         if frames_to_skip > 0:
#             frames_to_skip -= 1
#             continue

#         # Process every other frame
#         if frame_count % skip_frames != 0:
#             continue

#         # Perform object detection
#         results = model(frame)

#         # Count the number of detected persons with high confidence
#         person_count = 0
#         rects = []

#         # Draw bounding boxes for desired classes
#         for result in results:
#             for box in result.boxes:
#                 confidence = box.conf[0].item()  # Confidence score
#                 label = labels[int(box.cls[0])]
#                 if label in desired_classes and confidence > confidence_threshold:
#                     person_count += 1
#                     x1, y1, x2, y2 = map(int, box.xyxy[0])
#                     cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
#                     cv2.putText(frame, f"{label} {confidence:.2f}", (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (36, 255, 12), 2)

#                     # Store the bounding box for tracking
#                     rects.append((x1, y1, x2, y2))

#         # Update centroid tracker
#         objects = ct.update(rects)

#         # Update bird's eye view
#         bird_eye_view.fill(0)  # Clear the previous dots
#         for (objectID, centroid) in objects.items():
#             mapped_x = int(centroid[0] / frame.shape[1] * bird_eye_view.shape[1])
#             mapped_y = int(centroid[1] / frame.shape[0] * bird_eye_view.shape[0])
#             cv2.circle(bird_eye_view, (mapped_x, mapped_y), 5, (0, 255, 0), -1)
#             # Update heatmap
#             heatmap[mapped_y, mapped_x] += 1

#         # Display person count on the video frame
#         cv2.putText(frame, f"Persons: {person_count}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

#         # Display the resulting frame
#         cv2.imshow('frame', frame)

#         # Draw paths on the bird's eye view
#         for (objectID, centroid) in objects.items():
#             text = "ID {}".format(objectID)
#             mapped_x = int(centroid[0] / frame.shape[1] * bird_eye_view.shape[1])
#             mapped_y = int(centroid[1] / frame.shape[0] * bird_eye_view.shape[0])
#             cv2.putText(bird_eye_view, text, (mapped_x - 10, mapped_y - 10),
#                         cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 2)

#         # Display person count on the bird's eye view
#         cv2.putText(bird_eye_view, f"Persons: {person_count}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

#         # Apply colormap to heatmap
#         heatmap_img = cv2.applyColorMap((heatmap / heatmap.max() * 255).astype(np.uint8), cv2.COLORMAP_JET)

#         # Display heatmap
#         cv2.imshow('Heatmap', heatmap_img)
#         cv2.imshow('Bird Eye View', bird_eye_view)

#         # Print person count to the terminal
#         print(f"Persons detected: {person_count}")

#         # Trigger alert if person count exceeds threshold
#         if person_count > alert_threshold:
#             print("Alert: High number of people detected!")

#         # Handle key presses
#         key = cv2.waitKey(1) & 0xFF
#         if key == ord('q'):
#             break
#         elif key == ord('s'):  # Skip 100 frames
#             frames_to_skip = 100
#         elif key == ord('t'):  # Skip 10 seconds assuming ~30 FPS
#             frames_to_skip = 300

#     cv2.destroyAllWindows()
#     stream.stop()

# if __name__ == "__main__":
#     main()