import tkinter as tk
from tkinter import ttk
from typing import Callable, Dict
from utils.logger import get_logger

logger = get_logger(__name__)

class ControlWindow:
    def __init__(self, root: tk.Tk, model_switcher: Callable[[str], None], models: Dict[str, str]):
        """
        Initialize the ControlWindow.

        Args:
            root (tk.Tk): The root Tkinter window.
            model_switcher (Callable[[str], None]): Function to call when switching models.
            models (Dict[str, str]): Dictionary of available models (name: path).
        """
        self.root = root
        self.root.title("YOLOv10 Model Control")
        self.root.geometry("300x250")
        self.model_switcher = model_switcher
        self.models = models
        self.current_model = tk.StringVar()
        self.create_widgets()

    def create_widgets(self):
        """Create and layout the window widgets."""
        ttk.Label(self.root, text="Select YOLOv10 Model:").pack(pady=10)
        
        for model_name in self.models.keys():
            ttk.Radiobutton(self.root, text=model_name, variable=self.current_model, 
                            value=model_name, command=self.on_model_select).pack(pady=5)
        
        self.status_label = ttk.Label(self.root, text="Current Model: None")
        self.status_label.pack(pady=10)

        ttk.Button(self.root, text="Apply", command=self.apply_model).pack(pady=10)

    def on_model_select(self):
        """Update the status label when a model is selected."""
        self.status_label.config(text=f"Selected Model: {self.current_model.get()}")

    def apply_model(self):
        """Apply the selected model."""
        selected_model = self.current_model.get()
        if selected_model:
            try:
                self.model_switcher(selected_model)
                logger.info(f"Switched to model: {selected_model}")
                self.status_label.config(text=f"Current Model: {selected_model}")
            except Exception as e:
                logger.error(f"Error switching model: {e}")
                self.status_label.config(text=f"Error: Failed to switch model")
        else:
            logger.warning("No model selected")
            self.status_label.config(text="Error: No model selected")

    def update(self):
        """Update the Tkinter window."""
        self.root.update()

# Usage example:
# def switch_model(model_name):
#     print(f"Switching to model: {model_name}")
# 
# root = tk.Tk()
# models = {"yolov10n.pt": "path/to/yolov10n.pt", "yolov10s.pt": "path/to/yolov10s.pt"}
# control_window = ControlWindow(root, switch_model, models)
# 
# while True:
#     control_window.update()
#     if should_exit:
#         break
# 
# root.destroy()