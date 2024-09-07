import tkinter as tk
from tkinter import ttk
from stream_processor import StreamProcessor

class ControlWindow:
    def __init__(self, stream_processor):
        self.stream_processor = stream_processor
        self.root = tk.Tk()
        self.root.title("YOLOv10 Model Control")
        self.root.geometry("300x250")
        self.create_widgets()
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

    def create_widgets(self):
        ttk.Label(self.root, text="Select YOLOv10 Model:").pack(pady=10)
        for model in self.stream_processor.models.keys():
            ttk.Button(self.root, text=model, command=lambda m=model: self.switch_model(m)).pack(pady=5)
        
        self.status_label = ttk.Label(self.root, text="Current Model: " + self.stream_processor.current_model_name)
        self.status_label.pack(pady=10)

    def switch_model(self, model):
        self.stream_processor.load_model(model)
        self.update_status()

    def update_status(self):
        self.status_label.config(text="Current Model: " + self.stream_processor.current_model_name)

    def update(self):
        self.root.update()

    def on_closing(self):
        if self.stream_processor:
            self.stream_processor.stop()
        self.root.quit()
