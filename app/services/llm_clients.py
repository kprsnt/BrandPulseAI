import google.generativeai as genai
import httpx
import asyncio

from app.config import settings
from app.services.secret_manager import get_secret

# --- Module-level cache for API keys ---
_google_api_key = None
_openrouter_api_key = None

def _initialize_keys():
    """
    Initializes the API keys from Secret Manager.
    This is called once when the first API call is made.
    """
    global _google_api_key, _openrouter_api_key
    try:
        if not _google_api_key:
            _google_api_key = get_secret(settings.google_api_key_secret_id)
            genai.configure(api_key=_google_api_key)

        if not _openrouter_api_key:
            _openrouter_api_key = get_secret(settings.openrouter_api_key_secret_id)
    except Exception as e:
        # This will be caught by the calling functions
        raise RuntimeError(f"Failed to initialize API keys from Secret Manager. Error: {e}")

async def query_gemini(model_name: str, query_text: str) -> str:
    """
    Asynchronously queries a specified Google Gemini model.
    """
    try:
        _initialize_keys()
        model = genai.GenerativeModel(model_name)
        response = await model.generate_content_async(query_text)
        return response.text
    except Exception as e:
        error_message = f"Error querying Gemini model '{model_name}': {e}"
        print(f"🔴 {error_message}")
        return error_message

async def query_openrouter(model_name: str, query_text: str) -> str:
    """
    Asynchronously queries a specified model via the OpenRouter API.
    """
    try:
        _initialize_keys()
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {_openrouter_api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": model_name,
                    "messages": [{"role": "user", "content": query_text}],
                },
                timeout=90.0  # Generous timeout for potentially slow models
            )
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"]
    except httpx.HTTPStatusError as e:
        error_message = f"Error querying OpenRouter model '{model_name}'. Status: {e.response.status_code}, Response: {e.response.text}"
        print(f"🔴 {error_message}")
        return error_message
    except Exception as e:
        error_message = f"Error querying OpenRouter model '{model_name}': {e}"
        print(f"🔴 {error_message}")
        return error_message
