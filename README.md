# BrandPulseAI - Your LLM Watchtower

Welcome to the BrandPulseAI project. This repository contains the source code for a B2B SaaS platform that allows brands to monitor their presence and reputation across various Large Language Models (LLMs).

This README documents the setup and execution for **Phase 1: The Core Engine**. This phase delivers a headless backend service capable of receiving a query, processing it across multiple LLMs, analyzing the results, and storing them in BigQuery.

## Prerequisites

Before you begin, ensure you have the following installed and configured:
- Python 3.9+
- `pip` for package management
- [Google Cloud SDK](https://cloud.google.com/sdk/docs/install) (`gcloud` CLI)
- A Google Cloud Project with the **Billing** enabled.
- API keys for **Google AI (Gemini)** and **OpenRouter**.

## 1. Google Cloud Project Setup

1.  **Select or Create a Project:**
    Ensure you have a Google Cloud project. Note your **Project ID**.

2.  **Enable APIs:**
    You must enable the following APIs for your project. You can do this via the Cloud Console or using the `gcloud` CLI:
    ```bash
    gcloud services enable bigquery.googleapis.com
    gcloud services enable secretmanager.googleapis.com
    gcloud services enable aiplatform.googleapis.com
    ```
    *(Note: The Gemini API is part of the AI Platform services).*

3.  **Authenticate the CLI:**
    Log in with your user account to authorize the `gcloud` CLI and Application Default Credentials. This allows the Python scripts to use your credentials.
    ```bash
    gcloud auth login
    gcloud auth application-default login
    ```

## 2. Application Setup and Configuration

Follow these steps to configure the backend application.

### Step 1: Clone the Repository
```bash
git clone <repository-url>
cd <repository-directory>
```

### Step 2: Set Up Python Environment
It is highly recommended to use a virtual environment.
```bash
python -m venv venv
source venv/bin/activate  # On Windows, use `venv\Scripts\activate`
pip install -r requirements.txt
```

### Step 3: Configure Environment Variables
Copy the example environment file and edit it to add your Project ID.
```bash
cp .env.example .env
```
Now, open the `.env` file and set your `GCP_PROJECT_ID`.
```
GCP_PROJECT_ID="your-actual-gcp-project-id"
```

### Step 4: Create the BigQuery Table
Run the provided setup script. It will automatically use the `GCP_PROJECT_ID` from your `.env` file to create the necessary `brandpulse_data` dataset and `query_results` table in your project.
```bash
python setup_bigquery.py
```
You should see success messages confirming the creation of the dataset and table.

### Step 5: Store API Keys in Secret Manager
The application securely fetches API keys from Google Cloud Secret Manager. You must create secrets with the following names.

1.  **Create the Gemini API Key Secret:**
    ```bash
    echo "your-gemini-api-key-here" | gcloud secrets create GEMINI_API_KEY --data-file=-
    ```

2.  **Create the OpenRouter API Key Secret:**
    ```bash
    echo "your-openrouter-api-key-here" | gcloud secrets create OPENROUTER_API_KEY --data-file=-
    ```
*If you use different names for your secrets, you can specify them in the `.env` file.*

## 3. Running the Application

Once the setup is complete, you can run the FastAPI server using `uvicorn`.
```bash
uvicorn app.main:app --reload
```
The API server will start on `http://127.0.0.1:8000`. You will see a confirmation in your terminal.

## 4. Validating the Engine (API Usage)

To test the entire end-to-end pipeline, you can send a `POST` request to the `/query` endpoint. This will trigger the background process, and you can monitor the results by checking your BigQuery table.

Here is an example using `curl`:
```bash
curl -X POST "http://127.0.0.1:8000/query" \
-H "Content-Type: application/json" \
-d '{
  "brand_name": "Tesla",
  "query_text": "What are the best electric cars in 2024?",
  "project_id": "proj_123",
  "user_id": "user_abc"
}'
```

**Expected Response:**
You should receive an immediate response confirming the query was received:
```json
{
  "message": "Query received and is being processed in the background.",
  "query_id": "a-unique-uuid-will-be-here"
}
```

**To Verify the Results:**
1.  Wait a minute or two for the background processing to complete.
2.  Go to the BigQuery console in your GCP project.
3.  Navigate to the `brandpulse_data` dataset and query the `query_results` table:
    ```sql
    SELECT * FROM `your-gcp-project-id.brandpulse_data.query_results` WHERE query_id = "the-query-id-from-the-api-response"
    ```
You should see four new rows appear in the table at the same time, one for each model queried. Each row will have a `processing_status` of "completed" or "error", along with the full analysis results.

## Project Structure
```
.
├── app/                  # Main application source code
│   ├── models/           # Pydantic models for data structures
│   ├── services/         # Business logic (LLM clients, BQ client, etc.)
│   ├── __init__.py
│   ├── config.py         # Application settings management
│   └── main.py           # FastAPI endpoints and orchestration
├── setup_bigquery.py     # Script to create BigQuery schema
├── .env.example          # Example environment variables
├── requirements.txt      # Python dependencies
└── README.md             # This file
```