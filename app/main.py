import uuid
import datetime
import asyncio
from fastapi import FastAPI, BackgroundTasks, HTTPException
from typing import List

from app.models.query import QueryRequest
from app.models.bigquery import QueryResultRow
from app.config import settings
from app.services import bigquery_client, llm_clients, analysis_engine

# --- FastAPI App Initialization ---
app = FastAPI(
    title="BrandPulseAI API",
    description="API for processing brand queries across LLMs.",
    version="0.1.0"
)

# --- Helper function for the background task ---
async def process_single_model(
    model_name: str,
    model_tier: str,
    query_function, # The async function to call, e.g., llm_clients.query_gemini
    result_id: str,
    query_id: str,
    request: QueryRequest,
    query_timestamp: datetime.datetime
):
    """
    Processes a single LLM query, analyzes the result, and updates BigQuery.
    This function is designed to be run concurrently for multiple models.
    """
    final_row_data = {
        "result_id": result_id,
        "query_id": query_id,
        "project_id": request.project_id,
        "user_id": request.user_id,
        "query_text": request.query_text,
        "query_timestamp": query_timestamp,
        "model_name": model_name,
        "model_tier": model_tier,
    }
    try:
        # 1. Query the LLM
        raw_response = await query_function(model_name, request.query_text)

        # Check for error strings returned by our client functions
        if isinstance(raw_response, str) and raw_response.lower().startswith("error"):
            raise ValueError(raw_response)

        # 2. Analyze the response
        analysis = await analysis_engine.analyze_response(request.brand_name, raw_response)

        # 3. Prepare the final BigQuery row data on success
        final_row_data.update({
            "raw_response": raw_response,
            "processing_status": "completed",
            **analysis.model_dump()
        })

    except Exception as e:
        # 4. Prepare the final BigQuery row data on failure
        error_message = f"Pipeline failed for model {model_name}: {e}"
        print(f"🔴 {error_message}")
        final_row_data.update({
            "processing_status": "error",
            "error_message": str(e)
        })

    # 5. Create the Pydantic model and update the row in BigQuery
    final_row = QueryResultRow(**final_row_data)
    bigquery_client.update_row_with_result(final_row)

# --- Main background task orchestrator ---
async def run_full_pipeline(
    query_id: str,
    pending_rows: List[QueryResultRow],
    request: QueryRequest,
    query_timestamp: datetime.datetime
):
    """
    Orchestrates the entire pipeline: querying all models concurrently
    and waiting for them to complete.
    """
    models_to_query = [
        {"name": settings.gemini_flash_model, "tier": "free", "func": llm_clients.query_gemini},
        {"name": settings.gemini_pro_model, "tier": "paid", "func": llm_clients.query_gemini},
        {"name": settings.openrouter_model_1, "tier": "free", "func": llm_clients.query_openrouter},
        {"name": settings.openrouter_model_2, "tier": "free", "func": llm_clients.query_openrouter},
    ]

    tasks = []
    for i, model_info in enumerate(models_to_query):
        task = process_single_model(
            model_name=model_info["name"],
            model_tier=model_info["tier"],
            query_function=model_info["func"],
            result_id=pending_rows[i].result_id,
            query_id=query_id,
            request=request,
            query_timestamp=query_timestamp
        )
        tasks.append(task)

    await asyncio.gather(*tasks)
    print(f"✅ Full pipeline finished for query_id: {query_id}")

# --- API Endpoints ---
@app.get("/")
def read_root():
    """A simple endpoint to confirm the API is running."""
    return {"status": "ok", "message": "Welcome to BrandPulseAI"}

@app.post("/query")
def process_query(request: QueryRequest, background_tasks: BackgroundTasks):
    """
    Accepts a query, logs pending tasks to BigQuery, and triggers the
    asynchronous processing pipeline.
    """
    try:
        query_id = str(uuid.uuid4())
        query_timestamp = datetime.datetime.now(datetime.timezone.utc)

        models_to_query = [
            settings.gemini_flash_model,
            settings.gemini_pro_model,
            settings.openrouter_model_1,
            settings.openrouter_model_2,
        ]

        # 1. Create 'pending' rows for BigQuery
        pending_rows = []
        for model_name in models_to_query:
            pending_rows.append(QueryResultRow(
                result_id=str(uuid.uuid4()),
                query_id=query_id,
                project_id=request.project_id,
                user_id=request.user_id,
                query_text=request.query_text,
                query_timestamp=query_timestamp,
                model_name=model_name,
                processing_status="pending"
            ))

        # 2. Insert pending rows into BigQuery
        bigquery_client.insert_rows(pending_rows)

        # 3. Add the full pipeline to run in the background
        background_tasks.add_task(
            run_full_pipeline,
            query_id,
            pending_rows,
            request,
            query_timestamp
        )

        return {
            "message": "Query received and is being processed in the background.",
            "query_id": query_id,
        }
    except Exception as e:
        print(f"🔴 CRITICAL: Failed to start query processing pipeline. Error: {e}")
        raise HTTPException(status_code=500, detail="Failed to start query processing pipeline.")
