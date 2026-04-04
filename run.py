"""
Quick-start entry point.
Run with:  py -3 run.py
"""

import sys
import os

# Ensure the project root is on sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.main import app
from app.config import Config

if __name__ == "__main__":
    import logging

    logger = logging.getLogger("run")
    logger.info("=" * 60)
    logger.info("  🚀 Endee AI — Semantic Search & RAG Chatbot")
    logger.info(f"  📡 Server: http://127.0.0.1:{Config.FLASK_PORT}")
    logger.info(f"  🗄️  Endee:  {Config.ENDEE_BASE_URL}")
    logger.info(f"  🧠 Model:  {Config.EMBEDDING_MODEL}")
    logger.info("=" * 60)

    app.run(
        host=Config.FLASK_HOST,
        port=Config.FLASK_PORT,
        debug=Config.FLASK_DEBUG,
    )
