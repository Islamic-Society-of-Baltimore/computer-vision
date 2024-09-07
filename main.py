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
from stream_processor import StreamProcessor

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def check_bigquery_table(bq_client, table_id):
    try:
        table = bq_client.get_table(table_id)
        expected_schema = [
            bigquery.SchemaField("time", "TIMESTAMP", mode="REQUIRED"),
            bigquery.SchemaField("camera_model_number", "STRING", mode="NULLABLE"),
            bigquery.SchemaField("rtsp_url", "STRING", mode="REQUIRED"),
            bigquery.SchemaField("max_people_detected", "INTEGER", mode="REQUIRED"),
            bigquery.SchemaField("max_backpacks_detected", "INTEGER", mode="REQUIRED"),
        ]
        
        if table.schema != expected_schema:
            print("BigQuery table schema does not match the expected schema.")
            print("Expected schema:", expected_schema)
            print("Actual schema:", table.schema)
            return False
        return True
    except Exception as e:
        print(f"Error checking BigQuery table: {e}")
        return False

def load_config(config_path):
    with open(config_path, 'r') as config_file:
        return yaml.safe_load(config_file)

if __name__ == "__main__":
    config = load_config('config.yaml')
    processor = StreamProcessor(config)
    
    if not config['disable_bigquery']:
        if check_bigquery_table(processor.bq_client, processor.table_id):
            processor.start()
        else:
            print("Please update the BigQuery table schema before running the script.")
    else:
        processor.start()
