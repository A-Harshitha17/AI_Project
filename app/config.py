"""
Centralized configuration for the Endee AI application.
Loads settings from environment variables with sensible defaults.
"""

import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Config:
    """Application configuration from environment variables."""

    # --- Endee Vector Database ---
    ENDEE_HOST = os.getenv("ENDEE_HOST", "localhost")
    ENDEE_PORT = int(os.getenv("ENDEE_PORT", "8080"))
    ENDEE_AUTH_TOKEN = os.getenv("ENDEE_AUTH_TOKEN", "")
    ENDEE_BASE_URL = f"http://{ENDEE_HOST}:{ENDEE_PORT}/api/v1"

    # --- Embedding Model ---
    EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
    EMBEDDING_DIMENSION = int(os.getenv("EMBEDDING_DIMENSION", "384"))

    # --- OpenAI (for RAG Chat) ---
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
    OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-3.5-turbo")

    # --- Flask ---
    FLASK_HOST = os.getenv("FLASK_HOST", "0.0.0.0")
    FLASK_PORT = int(os.getenv("FLASK_PORT", "5000"))
    FLASK_DEBUG = os.getenv("FLASK_DEBUG", "true").lower() == "true"

    # --- Index Configuration ---
    INDEX_NAME = os.getenv("INDEX_NAME", "semantic_search")
    CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "500"))
    CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "50"))
