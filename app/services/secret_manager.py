import os
from google.cloud import secretmanager
from google.api_core import exceptions
from app.config import settings

# A simple cache to avoid fetching the same secret multiple times in one session
_secret_cache = {}

def get_secret(secret_id: str) -> str:
    """
    Retrieves a secret's value from Google Cloud Secret Manager.
    Caches the secret in memory to avoid repeated API calls.
    """
    if secret_id in _secret_cache:
        return _secret_cache[secret_id]

    try:
        client = secretmanager.SecretManagerServiceClient()

        # Build the resource name of the secret version.
        name = f"projects/{settings.gcp_project_id}/secrets/{secret_id}/versions/latest"

        # Access the secret version.
        response = client.access_secret_version(request={"name": name})

        # Decode the payload and clean it.
        # This removes leading/trailing whitespace (like \n) and quotes
        # that can be accidentally included when saving the secret.
        payload = response.payload.data.decode("UTF-8").strip().strip('"').strip("'")
        _secret_cache[secret_id] = payload

        return payload

    except exceptions.NotFound:
        print(f"🔴 ERROR: Secret '{secret_id}' not found in project '{settings.gcp_project_id}'.")
        raise
    except exceptions.PermissionDenied:
        print(f"🔴 ERROR: Permission denied to access secret '{secret_id}'.")
        print("   Ensure the service account has the 'Secret Manager Secret Accessor' role.")
        raise
    except Exception as e:
        print(f"🔴 ERROR: An unexpected error occurred while fetching secret '{secret_id}'.")
        print(f"   Details: {e}")
        raise
