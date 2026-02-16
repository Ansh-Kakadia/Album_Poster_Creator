import os
from dotenv import load_dotenv

# this file loads the .env file and contains functions to get API keys and credentials

load_dotenv()

def get_spotify_credentials() -> tuple[str, str]:
    client_id = os.getenv("SPOTIFY_CLIENT_ID")
    client_secret = os.getenv("SPOTIFY_CLIENT_SECRET")
    if not client_id:
        raise EnvironmentError("Missing SPOTIFY_CLIENT_ID in .env")
    if not client_secret:
        raise EnvironmentError("Missing SPOTIFY_CLIENT_SECRET in .env")
    return client_id, client_secret


def get_openai_key() -> str:
    key = os.getenv("OPENAI_API_KEY")
    if not key:
        raise EnvironmentError("Missing OPENAI_API_KEY in .env")
    return key


# Image generation settings
IMAGE_MODEL = os.getenv("IMAGE_MODEL", "gpt-image-1")
IMAGE_SIZE = os.getenv("IMAGE_SIZE", "1024x1024")
PROMPT_MODEL = os.getenv("PROMPT_MODEL", "gpt-4o")