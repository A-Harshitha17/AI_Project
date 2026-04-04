"""
Embedding Generation Service.
Uses sentence-transformers to generate vector embeddings from text.
Supports text chunking with overlap for document ingestion.
"""

import logging

logger = logging.getLogger(__name__)


class EmbeddingService:
    """
    Generates vector embeddings using sentence-transformers.
    Uses all-MiniLM-L6-v2 (384-dim) by default — open-source, no API key needed.
    Model is loaded lazily on first use rather than at import time.
    """

    _instance = None
    _model = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def _load_model(self):
        """Load the embedding model on first use (lazy initialization)."""
        if EmbeddingService._model is not None:
            return

        from app.config import Config
        from sentence_transformers import SentenceTransformer

        try:
            logger.info(f"Loading embedding model: {Config.EMBEDDING_MODEL}...")
            EmbeddingService._model = SentenceTransformer(Config.EMBEDDING_MODEL)
            logger.info(
                f"Embedding model loaded successfully "
                f"(dimension: {Config.EMBEDDING_DIMENSION})"
            )
        except Exception as e:
            logger.error(f"Failed to load embedding model: {e}")
            raise

    def generate_embedding(self, text):
        """
        Generate a single embedding vector from text.

        Args:
            text (str): Input text to embed

        Returns:
            list[float]: Embedding vector of dimension 384
        """
        if not text or not text.strip():
            raise ValueError("Input text cannot be empty")

        self._load_model()
        embedding = self._model.encode(text, normalize_embeddings=True)
        return embedding.tolist()

    def generate_embeddings(self, texts):
        """
        Generate embedding vectors for a batch of texts.

        Args:
            texts (list[str]): List of input texts

        Returns:
            list[list[float]]: List of embedding vectors
        """
        if not texts:
            return []

        # Filter out empty strings
        valid_texts = [t for t in texts if t and t.strip()]
        if not valid_texts:
            return []

        self._load_model()
        embeddings = self._model.encode(valid_texts, normalize_embeddings=True)
        return embeddings.tolist()

    @staticmethod
    def chunk_text(text, chunk_size=None, chunk_overlap=None):
        """
        Split text into overlapping chunks for document ingestion.
        Splits on paragraph boundaries first, then by character count.

        Args:
            text (str): Full document text
            chunk_size (int): Maximum characters per chunk (default from config)
            chunk_overlap (int): Overlap between consecutive chunks (default from config)

        Returns:
            list[str]: List of text chunks
        """
        from app.config import Config

        if chunk_size is None:
            chunk_size = Config.CHUNK_SIZE
        if chunk_overlap is None:
            chunk_overlap = Config.CHUNK_OVERLAP

        if not text or not text.strip():
            return []

        # Split by paragraphs first (double newlines)
        paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]

        chunks = []
        current_chunk = ""

        for paragraph in paragraphs:
            # If adding this paragraph would exceed chunk_size
            if len(current_chunk) + len(paragraph) + 1 > chunk_size:
                if current_chunk:
                    chunks.append(current_chunk.strip())

                # If a single paragraph exceeds chunk_size, split it further
                if len(paragraph) > chunk_size:
                    words = paragraph.split()
                    current_chunk = ""
                    for word in words:
                        if len(current_chunk) + len(word) + 1 > chunk_size:
                            if current_chunk:
                                chunks.append(current_chunk.strip())
                            current_chunk = word
                        else:
                            current_chunk += (" " + word) if current_chunk else word
                else:
                    current_chunk = paragraph
            else:
                current_chunk += ("\n\n" + paragraph) if current_chunk else paragraph

        # Don't forget the last chunk
        if current_chunk.strip():
            chunks.append(current_chunk.strip())

        # Apply overlap: create overlapping windows if chunks exist
        if len(chunks) > 1 and chunk_overlap > 0:
            overlapped_chunks = [chunks[0]]
            for i in range(1, len(chunks)):
                # Prepend the last `chunk_overlap` chars from previous chunk
                prev_tail = chunks[i - 1][-chunk_overlap:]
                overlapped_chunks.append(prev_tail + " " + chunks[i])
            return overlapped_chunks

        return chunks


# Global singleton instance (lightweight — no model loaded yet)
embedding_service = EmbeddingService()
