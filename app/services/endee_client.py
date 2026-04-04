"""
Endee Vector Database Client Service.
Provides a singleton wrapper around the Endee Python SDK for managing
vector indexes, upserting embeddings, and performing similarity queries.
"""

import logging

logger = logging.getLogger(__name__)


class EndeeClient:
    """Singleton wrapper around the Endee Python SDK."""

    _instance = None
    _initialized = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if EndeeClient._initialized:
            return
        self.client = None
        self.index = None
        self._config = None
        EndeeClient._initialized = True

    @property
    def config(self):
        """Lazy-load config to avoid import-time side effects."""
        if self._config is None:
            from app.config import Config
            self._config = Config
        return self._config

    def initialize(self, timeout=3):
        """
        Connect to Endee server and create/get the semantic search index.
        Call this once during application startup.

        Args:
            timeout (int): Connection timeout in seconds (default: 3s for fast fail)
        """
        try:
            from endee import Endee, Precision
            import requests.adapters
            import urllib3

            # Configure low retries so we fail fast when Endee isn't running
            urllib3.util.retry.Retry.DEFAULT = urllib3.util.retry.Retry(
                total=1,
                backoff_factor=0.5,
                connect=1,
            )

            # Connect to Endee server
            if self.config.ENDEE_AUTH_TOKEN:
                self.client = Endee(self.config.ENDEE_AUTH_TOKEN)
            else:
                self.client = Endee()

            # Set custom base URL
            self.client.set_base_url(self.config.ENDEE_BASE_URL)

            # Try to get existing index, or create a new one
            try:
                self.index = self.client.get_index(name=self.config.INDEX_NAME)
                logger.info(f"Connected to existing index: {self.config.INDEX_NAME}")
            except Exception:
                # Index doesn't exist, create it
                self.client.create_index(
                    name=self.config.INDEX_NAME,
                    dimension=self.config.EMBEDDING_DIMENSION,
                    space_type="cosine",
                    precision=Precision.INT8,
                )
                self.index = self.client.get_index(name=self.config.INDEX_NAME)
                logger.info(f"Created new index: {self.config.INDEX_NAME}")

            logger.info("Endee client initialized successfully")
            return True

        except Exception as e:
            logger.warning(f"Endee not available: {e}")
            self.client = None
            self.index = None
            return False

    def upsert_vectors(self, vectors_data):
        """
        Batch upsert vectors with metadata into the Endee index.

        Args:
            vectors_data: List of dicts with keys:
                - id (str): Unique identifier
                - vector (list[float]): Embedding vector
                - meta (dict): Metadata (title, source, text, etc.)

        Returns:
            bool: True if successful, False otherwise
        """
        if not self.index:
            logger.error("Endee index not initialized. Call initialize() first.")
            return False

        try:
            # Upsert in batches of 100 for reliability
            batch_size = 100
            for i in range(0, len(vectors_data), batch_size):
                batch = vectors_data[i : i + batch_size]
                self.index.upsert(batch)
                logger.info(
                    f"Upserted batch {i // batch_size + 1} "
                    f"({len(batch)} vectors)"
                )
            return True

        except Exception as e:
            logger.error(f"Failed to upsert vectors: {e}")
            return False

    def query_vectors(self, query_vector, top_k=5):
        """
        Perform similarity search in the Endee index.

        Args:
            query_vector (list[float]): Query embedding vector
            top_k (int): Number of top results to return

        Returns:
            list[dict]: Ranked results with id, score, and metadata
        """
        if not self.index:
            logger.error("Endee index not initialized. Call initialize() first.")
            return []

        try:
            results = self.index.query(vector=query_vector, top_k=top_k)

            # Normalize results into a consistent format
            formatted_results = []
            if results:
                for result in results:
                    formatted_results.append(
                        {
                            "id": getattr(result, "id", "unknown"),
                            "score": getattr(result, "similarity", 0.0),
                            "metadata": getattr(result, "meta", {}),
                        }
                    )

            return formatted_results

        except Exception as e:
            logger.error(f"Failed to query vectors: {e}")
            return []

    def get_index_stats(self):
        """
        Get statistics about the current Endee index.

        Returns:
            dict: Index statistics (name, dimension, count, etc.)
        """
        try:
            return {
                "index_name": self.config.INDEX_NAME,
                "dimension": self.config.EMBEDDING_DIMENSION,
                "space_type": "cosine",
                "precision": "INT8",
                "status": "connected" if self.index else "disconnected",
                "endee_url": self.config.ENDEE_BASE_URL,
            }
        except Exception as e:
            logger.error(f"Failed to get index stats: {e}")
            return {"status": "error", "message": str(e)}

    def is_connected(self):
        """Check if the Endee client is connected and index is available."""
        return self.client is not None and self.index is not None


# Global singleton instance (lightweight — no connection made yet)
endee_client = EndeeClient()
