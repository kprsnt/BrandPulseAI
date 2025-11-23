from google.cloud import bigquery
from app.config import settings
from app.models.bigquery import QueryResultRow
from typing import List

# --- BigQuery Client Initialization ---
_client = None

def get_client():
    """Initializes and returns a singleton BigQuery client."""
    global _client
    if _client is None:
        try:
            _client = bigquery.Client(project=settings.gcp_project_id)
        except Exception as e:
            print(f"🔴 ERROR: Failed to initialize BigQuery client for project '{settings.gcp_project_id}'.")
            print(f"   Ensure you have authenticated and the project ID is correct.")
            raise RuntimeError("Could not connect to BigQuery") from e
    return _client

# --- Constants ---
DATASET_ID = "brandpulse_data"
TABLE_ID = "query_results"

def insert_rows(rows: List[QueryResultRow]):
    """
    Inserts multiple rows into the BigQuery results table using the streaming API.

    Args:
        rows: A list of QueryResultRow objects to insert.
    """
    if not rows:
        return

    client = get_client()
    table_ref = client.dataset(DATASET_ID).table(TABLE_ID)

    # Convert Pydantic models to dicts for insertion
    rows_to_insert = [row.model_dump(mode='json') for row in rows]

    errors = client.insert_rows_json(table_ref, rows_to_insert)
    if errors:
        print(f"🔴 ERROR: Encountered errors while inserting rows into BigQuery: {errors}")
        # Depending on requirements, you might raise an exception here
    else:
        print(f"✅ Successfully inserted {len(rows_to_insert)} rows into BigQuery.")
