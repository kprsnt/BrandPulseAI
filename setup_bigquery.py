import os
from google.cloud import bigquery
from google.api_core import exceptions

# --- Configuration ---
# IMPORTANT: Before running this script, ensure you have authenticated with Google Cloud CLI:
# `gcloud auth application-default login`
#
# Also, set your Google Cloud Project ID as an environment variable:
# `export GCP_PROJECT_ID="your-gcp-project-id"`

GCP_PROJECT_ID = os.environ.get("GCP_PROJECT_ID")
DATASET_ID = "brandpulse_data"
TABLE_ID = "query_results"

# --- Main Script ---

def setup_bigquery():
    """
    Creates the BigQuery dataset and table required for BrandPulseAI.
    """
    if not GCP_PROJECT_ID:
        print("🔴 ERROR: GCP_PROJECT_ID environment variable is not set.")
        print("Please set it by running: export GCP_PROJECT_ID='your-gcp-project-id'")
        return

    try:
        client = bigquery.Client(project=GCP_PROJECT_ID)
        print(f"✅ BigQuery client created successfully for project '{GCP_PROJECT_ID}'.")
    except Exception as e:
        print(f"🔴 ERROR: Could not create BigQuery client. Have you authenticated?")
        print(f"   Run 'gcloud auth application-default login' and try again.")
        print(f"   Details: {e}")
        return

    # 1. Create the Dataset
    dataset_ref = client.dataset(DATASET_ID)
    try:
        client.create_dataset(dataset_ref, exists_ok=True)
        print(f"✅ Dataset '{DATASET_ID}' created or already exists.")
    except exceptions.GoogleAPICallError as e:
        print(f"🔴 ERROR: Failed to create dataset '{DATASET_ID}'.")
        print(f"   Details: {e}")
        return

    # 2. Define the Table Schema
    schema = [
        bigquery.SchemaField("result_id", "STRING", mode="REQUIRED"),
        bigquery.SchemaField("query_id", "STRING", mode="REQUIRED"),
        bigquery.SchemaField("project_id", "STRING"),
        bigquery.SchemaField("user_id", "STRING"),
        bigquery.SchemaField("query_text", "STRING", mode="REQUIRED"),
        bigquery.SchemaField("query_timestamp", "TIMESTAMP", mode="REQUIRED"),
        bigquery.SchemaField("model_name", "STRING", mode="REQUIRED"),
        bigquery.SchemaField("model_tier", "STRING"),
        bigquery.SchemaField("raw_response", "STRING"),
        bigquery.SchemaField("brand_mentioned", "BOOLEAN"),
        bigquery.SchemaField("brand_position", "INTEGER"),
        bigquery.SchemaField("brand_context", "STRING"),
        bigquery.SchemaField("sentiment", "STRING"),
        bigquery.SchemaField("sentiment_score", "FLOAT"),
        bigquery.SchemaField("processing_status", "STRING", mode="REQUIRED"),
        bigquery.SchemaField("error_message", "STRING"),
    ]

    # 3. Define Table with Partitioning
    table_ref = dataset_ref.table(TABLE_ID)
    table = bigquery.Table(table_ref, schema=schema)
    table.time_partitioning = bigquery.TimePartitioning(
        type_=bigquery.TimePartitioningType.DAY,
        field="query_timestamp",
    )

    # 4. Create the Table
    try:
        client.create_table(table, exists_ok=True)
        print(f"✅ Table '{TABLE_ID}' created or already exists in dataset '{DATASET_ID}'.")
        print("   Partitioned by DAY on 'query_timestamp'.")
    except exceptions.GoogleAPICallError as e:
        print(f"🔴 ERROR: Failed to create table '{TABLE_ID}'.")
        print(f"   Details: {e}")
        return

    print("\n🎉 BigQuery setup is complete!")
    print("You can now proceed with the backend application setup.")

if __name__ == "__main__":
    setup_bigquery()
