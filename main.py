from google.cloud import bigquery
import yaml
import logging
from stream_processor import StreamProcessor

import logging
import sys

def setup_logging(debug_mode=False):
    # Create a custom formatter
    formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
    
    # Set up console handler with custom formatting
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    
    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.handlers = []  # Remove existing handlers
    root_logger.addHandler(console_handler)
    
    # Set appropriate log level
    if debug_mode:
        root_logger.setLevel(logging.DEBUG)
    else:
        root_logger.setLevel(logging.INFO)
    
    # Silence other chatty loggers
    logging.getLogger("ultralytics").setLevel(logging.WARNING)
    logging.getLogger("PIL").setLevel(logging.WARNING)
    logging.getLogger("matplotlib").setLevel(logging.WARNING)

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
    setup_logging(config.get('debug_mode', False))
    processor = StreamProcessor(config)
    
    if not config['disable_bigquery']:
        if check_bigquery_table(processor.bq_client, processor.table_id):
            processor.start()
        else:
            print("Please update the BigQuery table schema before running the script.")
    else:
        processor.start()
