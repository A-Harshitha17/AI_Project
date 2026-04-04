"""
Main Application Entry Point.
Creates the Flask app, registers routes, initializes services,
and serves the static frontend.
"""

import os
import sys
import logging
from flask import Flask, send_from_directory
from flask_cors import CORS

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


def create_app():
    """Flask application factory."""

    # Determine paths
    base_dir = os.path.dirname(os.path.abspath(__file__))
    static_dir = os.path.join(base_dir, "static")

    # Ensure the project root is on sys.path so `app` package is importable
    project_root = os.path.dirname(base_dir)
    if project_root not in sys.path:
        sys.path.insert(0, project_root)

    app = Flask(__name__, static_folder=static_dir, static_url_path="/static")
    CORS(app)

    # Register API blueprint
    from app.routes import api

    app.register_blueprint(api)

    # Serve the frontend SPA
    @app.route("/")
    def serve_index():
        return send_from_directory(static_dir, "index.html")

    @app.route("/<path:path>")
    def serve_static(path):
        """Serve static files, fallback to index.html for SPA routing."""
        file_path = os.path.join(static_dir, path)
        if os.path.isfile(file_path):
            return send_from_directory(static_dir, path)
        return send_from_directory(static_dir, "index.html")

    # Initialize Endee connection on startup (fast-fail if not available)
    with app.app_context():
        try:
            from app.services.endee_client import endee_client

            connected = endee_client.initialize(timeout=3)
            if connected:
                logger.info("✅ Endee vector database connected")
            else:
                logger.warning(
                    "⚠️  Endee not available — running in demo mode. "
                    "Start Endee with: docker compose up -d"
                )
        except Exception as e:
            logger.warning(f"⚠️  Endee initialization skipped: {e}")

    return app


# Create the app instance
app = create_app()


if __name__ == "__main__":
    from app.config import Config

    logger.info("=" * 60)
    logger.info("  🚀 Endee AI — Semantic Search & RAG Chatbot")
    logger.info(f"  📡 Server: http://{Config.FLASK_HOST}:{Config.FLASK_PORT}")
    logger.info(f"  🗄️  Endee:  {Config.ENDEE_BASE_URL}")
    logger.info(f"  🧠 Model:  {Config.EMBEDDING_MODEL}")
    logger.info("=" * 60)

    app.run(
        host=Config.FLASK_HOST,
        port=Config.FLASK_PORT,
        debug=Config.FLASK_DEBUG,
    )
