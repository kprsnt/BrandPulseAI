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
    Inserts multiple rows into the BigQuery results table.

    Args:
        rows: A list of QueryResultRow objects to insert.
    """
    client = get_client()
    table_ref = client.dataset(DATASET_ID).table(TABLE_ID)

    # Convert Pydantic models to dicts for insertion
    rows_to_insert = [row.model_dump(mode='json') for row in rows]

    errors = client.insert_rows_json(table_ref, rows_to_insert)
    if errors:
        print(f"🔴 ERROR: Encountered errors while inserting rows into BigQuery: {errors}")
        # Depending on requirements, you might raise an exception here
    else:
        print(f"✅ Successfully inserted {len(rows_to_insert)} rows.")

def update_row_with_result(result: QueryResultRow):
    """
    Updates a specific row in BigQuery based on the result_id,
    filling in the analysis data. This uses a MERGE statement.
    """
    client = get_client()
    table_id = f"{settings.gcp_project_id}.{DATASET_ID}.{TABLE_ID}"

    # Using a MERGE statement is the standard way to perform an "upsert" or "update" in BigQuery.
    # It's atomic and safer than trying to DELETE and INSERT.
    query = f"""
    MERGE `{table_id}` T
    USING (SELECT '{result.result_id}' as result_id) S
    ON T.result_id = S.result_id
    WHEN MATCHED THEN
        UPDATE SET
            raw_response = @raw_response,
            brand_mentioned = @brand_mentioned,
            brand_position = @brand_position,
            brand_context = @brand_context,
            sentiment = @sentiment,
            sentiment_score = @sentiment_score,
            processing_status = @processing_status,
            error_message = @error_message
    """

    job_config = bigquery.QueryJobConfig(
        query_parameters=[
            bigquery.ScalarQueryParameter("raw_response", "STRING", result.raw_response),
            bigquery.ScalarQueryParameter("brand_mentioned", "BOOL", result.brand_mentioned),
            bigquery.ScalarQueryParameter("brand_position", "INT64", result.brand_position),
            bigquery.ScalarQueryParameter("brand_context", "STRING", result.brand_context),
            bigquery.ScalarQueryParameter("sentiment", "STRING", result.sentiment),
            bigquery.ScalarQueryParameter("sentiment_score", "FLOAT64", result.sentiment_score),
            bigquery.ScalarQueryParameter("processing_status", "STRING", result.processing_status),
            bigquery.ScalarQueryParameter("error_message", "STRING", result.error_message),
        ]
    )

    try:
        query_job = client.query(query, job_config=job_config)
        query_job.result()  # Wait for the job to complete
        print(f"✅ Successfully updated row for result_id: {result.result_id}")
    except Exception as e:
        print(f"🔴 ERROR: Failed to update row for result_id: {result.result_id}. Details: {e}")
        # Handle error appropriately
