import cv2
import numpy as np # Import numpy
import tkinter as tk
from tkinter import ttk
import yaml
import torch
import torchvision.transforms as transforms

class ControlWindow:
    def __init__(self, stream_processor):
        self.stream_processor = stream_processor
        self.root = tk.Tk()
        self.root.title("YOLOv10 Model and Region Control")
        self.root.geometry("500x500")  # Adjusted window size to accommodate new features
        self.create_widgets()
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

    def create_widgets(self):
        # Model selection section
        ttk.Label(self.root, text="Select YOLOv10 Model:").pack(pady=10)
        for model in self.stream_processor.models.keys():
            ttk.Button(self.root, text=model, command=lambda m=model: self.switch_model(m)).pack(pady=5)

        # Region selection section
        ttk.Label(self.root, text="Select Regions for Streams:").pack(pady=10)
        for stream_name in self.stream_processor.config['streams']:
            ttk.Button(self.root, text=f"Set Region - {stream_name}", command=lambda s=stream_name: self.select_region(s)).pack(pady=5)

        # Status label
        self.status_label = ttk.Label(self.root, text="Current Model: " + self.stream_processor.current_model_name)
        self.status_label.pack(pady=10)

    def select_region(self, stream_name):
        # Variables for polygon drawing
        current_polygon_points = []
        all_polygons = []
        current_mouse_pos = (0, 0) # For preview line

        # Load existing polygons if any
        stream_config = self.stream_processor.config['streams'].get(stream_name, {})
        # Safely access polygons
        if stream_config and \
           'region' in stream_config and \
           stream_config['region'] is not None and \
           'polygons' in stream_config['region'] and \
           stream_config['region']['polygons'] is not None:
            all_polygons = [list(map(tuple, poly)) for poly in stream_config['region']['polygons']] # Ensure points are tuples

        def draw_polygon(event, x, y, flags, param):
            nonlocal current_polygon_points, all_polygons, current_mouse_pos # Use nonlocal for nested function scope

            current_mouse_pos = (x, y)

            if event == cv2.EVENT_LBUTTONDOWN:
                current_polygon_points.append((x, y))
            elif event == cv2.EVENT_LBUTTONDBLCLK:
                if len(current_polygon_points) >= 3:
                    all_polygons.append(list(current_polygon_points)) # Add a copy
                    current_polygon_points.clear()

        # Capture a frame using the configured stream URL
        cap = cv2.VideoCapture(self.stream_processor.config['streams'][stream_name]['url'])

        ret, frame = cap.read()
        if not ret:
            print(f"Unable to access stream {stream_name}")
            cap.release()
            return
        original_h, original_w = frame.shape[:2]

        # Convert frame to PyTorch tensor for resizing
        frame_tensor = torch.from_numpy(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)).permute(2, 0, 1).float().div(255.0).unsqueeze(0)

        # Resize the frame using torchvision.transforms
        resize = transforms.Resize((self.stream_processor.config['frame_height'], self.stream_processor.config['frame_width']))
        frame_resized = resize(frame_tensor)

        # Convert back to NumPy for OpenCV operations
        frame_resized_np = frame_resized.squeeze(0).permute(1, 2, 0).mul(255.0).byte().cpu().numpy()
        frame_resized_np = cv2.cvtColor(frame_resized_np, cv2.COLOR_RGB2BGR)
        resized_h, resized_w = frame_resized_np.shape[:2]

        # Display the resized frame and set mouse callback
        window_name = f"Draw Polygon for {stream_name}"
        cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(window_name, self.stream_processor.config['frame_width'], self.stream_processor.config['frame_height'])
        cv2.setMouseCallback(window_name, draw_polygon)

        display_frame = frame_resized_np.copy()



        # Main loop for drawing and handling key presses
        while True:
            display_frame = frame_resized_np.copy()

            # Draw all completed polygons
            for poly_pts in all_polygons:
                if len(poly_pts) > 1:
                    cv2.polylines(display_frame, [np.array(poly_pts, dtype=np.int32)], True, (0, 255, 0), 2) # Green for completed

            # Draw the current polygon being drawn
            if len(current_polygon_points) > 0:
                for i in range(len(current_polygon_points) - 1):
                    cv2.line(display_frame, current_polygon_points[i], current_polygon_points[i+1], (0, 255, 255), 2) # Yellow for current
                # Draw preview line from last point to current mouse position
                cv2.line(display_frame, current_polygon_points[-1], current_mouse_pos, (0, 0, 255), 1) # Red preview line
                # If current polygon has at least one point, also draw a line from it to the mouse cursor
                if len(current_polygon_points) == 1: # If only one point, draw from it to mouse
                     cv2.line(display_frame, current_polygon_points[0], current_mouse_pos, (0,0,255),1)


            # Display instructions
            cv2.putText(display_frame, "L-Click: Add point | L-DblClick: Finish polygon", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
            cv2.putText(display_frame, "N: New polygon | R: Remove (click) | D: Clear all", (10, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
            cv2.putText(display_frame, "S: Save & Close | C: Cancel current / Close (no save)", (10, 70), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)

            cv2.imshow(window_name, display_frame)
            key = cv2.waitKey(20) & 0xFF

            if key == ord('s'): # Save and Close
                if len(current_polygon_points) >= 3: # Finalize current polygon if valid before saving
                    all_polygons.append(list(current_polygon_points))
                    current_polygon_points.clear()
                # New scaling logic
                scaled_all_polygons_to_save = []
                if resized_w > 0 and resized_h > 0: # Avoid division by zero if frame_resized_np is empty
                    scale_x = original_w / resized_w
                    scale_y = original_h / resized_h
                    for polygon_to_scale in all_polygons: # Iterate through each polygon in all_polygons
                        scaled_polygon = [(int(x * scale_x), int(y * scale_y)) for (x, y) in polygon_to_scale]
                        scaled_all_polygons_to_save.append(scaled_polygon)
                    self.stream_processor.config['streams'][stream_name]['region'] = {'polygons': scaled_all_polygons_to_save}
                else: # Fallback if resized dimensions are zero (should not happen with proper frame handling)
                    self.stream_processor.config['streams'][stream_name]['region'] = {'polygons': all_polygons} # Save unscaled
                # End of new scaling logic
                self.save_config()
                break
            elif key == ord('c'): # Cancel current polygon or Close without saving
                if current_polygon_points:
                    current_polygon_points.clear()
                else:
                    break # Close window
            elif key == ord('n'): # New polygon
                if len(current_polygon_points) >= 3: # Finalize current polygon if valid
                    all_polygons.append(list(current_polygon_points))
                current_polygon_points.clear() # Clear to start a new one
            elif key == ord('d'): # Clear all polygons
                all_polygons.clear()
                current_polygon_points.clear()
            elif key == ord('r'): # Remove polygon under mouse
                if not current_polygon_points: # Only allow removal if not actively drawing
                    mouse_x, mouse_y = current_mouse_pos
                    removed = False
                    for i in range(len(all_polygons) - 1, -1, -1): # Iterate backwards to handle index changes
                        poly_to_check = np.array(all_polygons[i], dtype=np.int32)
                        if cv2.pointPolygonTest(poly_to_check, (mouse_x, mouse_y), False) >= 0:
                            all_polygons.pop(i)
                            removed = True
                            break # Remove only one polygon per 'R' press
                    # if removed:
                        # print("Polygon removed") # Optional: feedback
                # else:
                    # print("Finish current polygon before removing.") # Optional: feedback


        cap.release()
        cv2.destroyAllWindows()
        # Removed old saving logic, it's now part of 'S' key


    def save_config(self):
        # Save updated configuration back to the file
        with open('config.yaml', 'w') as config_file:
            yaml.safe_dump(self.stream_processor.config, config_file)

    def switch_model(self, model):
        # Switch YOLO model
        self.stream_processor.load_model(model)
        self.update_status()

    def update_status(self):
        # Update the status label
        self.status_label.config(text="Current Model: " + self.stream_processor.current_model_name)

    def update(self):
        # Refresh the GUI window
        self.root.update()

    def on_closing(self):
        # Handle window close event
        if self.stream_processor:
            self.stream_processor.stop()
        self.root.quit()


