from google.cloud import bigquery
from google.api_core.exceptions import GoogleAPIError
from typing import List, Dict, Any
from utils.logger import get_logger

logger = get_logger(__name__)

class BigQueryUploader:
    def __init__(self, config: Any):
        self.config = config
        self.client = bigquery.Client.from_service_account_json(
            self.config.get_bigquery_config().get('service_account_file')
        )
        self.table_id = (
            f"{self.config.get_bigquery_config().get('project_id')}."
            f"{self.config.get_bigquery_config().get('dataset_id')}."
            f"{self.config.get_bigquery_config().get('table_id')}"
)
    def upload_rows(self, rows: List[Dict[str, Any]]) -> None:
        """
        Upload rows to BigQuery table.
        
        Args:
            rows (List[Dict[str, Any]]): List of dictionaries representing rows to be inserted.
        
        Raises:
            GoogleAPIError: If there's an error during the upload process.
        """
        try:
            errors = self.client.insert_rows_json(self.table_id, rows)
            if errors:
                logger.error(f"Encountered errors while inserting rows: {errors}")
                raise GoogleAPIError(f"Errors inserting rows: {errors}")
            logger.info(f"Successfully uploaded {len(rows)} rows to BigQuery")
        except Exception as e:
            logger.error(f"An error occurred during BigQuery upload: {e}")
            raise

    def check_table_schema(self) -> bool:
        """
        Check if the BigQuery table has the correct schema.
        
        Returns:
            bool: True if the schema is correct, False otherwise.
        """
        try:
            table = self.client.get_table(self.table_id)
            expected_schema = [
                bigquery.SchemaField("time", "TIMESTAMP", mode="REQUIRED"),
                bigquery.SchemaField("camera_model_number", "STRING", mode="NULLABLE"),
                bigquery.SchemaField("rtsp_url", "STRING", mode="REQUIRED"),
                bigquery.SchemaField("max_people_detected", "INTEGER", mode="REQUIRED"),
                bigquery.SchemaField("max_backpacks_detected", "INTEGER", mode="REQUIRED"),
            ]
            
            if table.schema != expected_schema:
                logger.error("BigQuery table schema does not match the expected schema.")
                logger.error(f"Expected: {expected_schema}")
                logger.error(f"Actual: {table.schema}")
                return False
            return True
        except Exception as e:
            logger.error(f"Error checking BigQuery table schema: {e}")
            return False

# Usage example:
# config = Config()
# uploader = BigQueryUploader(config)
# if uploader.check_table_schema():
#     uploader.upload_rows([{"time": "2023-06-01 12:00:00", "camera_model_number": "XYZ123", ...}])