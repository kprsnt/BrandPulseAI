from pydantic_settings import BaseSettings
from pydantic import Field
import os

class Settings(BaseSettings):
    """
    Manages application settings using Pydantic, loading from environment variables.
    """
    # --- GCP Configuration ---
    # This is required for all Google Cloud interactions.
    # Set this environment variable before running the application.
    gcp_project_id: str = Field(..., env="GCP_PROJECT_ID")

    # --- Secret Manager Configuration ---
    # Defines the names (Secret IDs) of the secrets in Google Cloud Secret Manager.
    # These can be overridden by environment variables if needed.
    google_api_key_secret_id: str = Field("GEMINI_API_KEY", env="GOOGLE_API_KEY_SECRET_ID")
    openrouter_api_key_secret_id: str = Field("OPENROUTER_API_KEY", env="OPENROUTER_API_KEY_SECRET_ID")

    # --- Target LLM Models ---
    # The specific models we will query for brand pulse analysis.
    gemini_flash_model: str = "gemini-1.5-flash-latest"
    gemini_pro_model: str = "gemini-1.5-pro-latest"
    openrouter_model_1: str = "meta-llama/llama-3-8b-instruct"
    openrouter_model_2: str = "deepseek/deepseek-coder-v2-lite-instruct" # Example, can be changed

    class Config:
        # This allows loading variables from a .env file for local development
        env_file = ".env"
        env_file_encoding = "utf-8"
        # Pydantic v2 requires this to be explicit
        extra = 'ignore'


# Create a single, importable instance of the settings
settings = Settings()
