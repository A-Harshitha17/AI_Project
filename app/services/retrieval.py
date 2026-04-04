"""
Retrieval & RAG Orchestrator Service.
Coordinates embedding generation, Endee vector search, and LLM-powered
answer generation for both semantic search and RAG chatbot functionality.
"""

import logging
import hashlib

logger = logging.getLogger(__name__)


class RetrievalService:
    """
    Orchestrates semantic search and RAG workflows:
    - Ingest documents → chunk → embed → store in Endee
    - Semantic search → embed query → query Endee → return scored results
    - RAG chat → retrieve context → generate LLM answer with sources
    """

    def __init__(self):
        self._openai_client = None
        self._openai_initialized = False

    @property
    def openai_client(self):
        """Lazy-initialize the OpenAI client on first use."""
        if not self._openai_initialized:
            self._openai_initialized = True
            from app.config import Config

            if Config.OPENAI_API_KEY:
                try:
                    from openai import OpenAI
                    self._openai_client = OpenAI(api_key=Config.OPENAI_API_KEY)
                    logger.info("OpenAI client initialized for RAG chat")
                except Exception as e:
                    logger.warning(f"OpenAI client not available: {e}")
        return self._openai_client

    def ingest_document(self, text, source_name="uploaded_document"):
        """
        Ingest a document into the Endee vector database.
        Chunks the text, generates embeddings, and upserts to the index.

        Args:
            text (str): Full document text to ingest
            source_name (str): Name/label for the document source

        Returns:
            dict: Ingestion result with chunk count and status
        """
        from app.services.embedding import embedding_service
        from app.services.endee_client import endee_client

        if not endee_client.is_connected():
            return {
                "success": False,
                "message": (
                    "Endee vector database is not connected. "
                    "Start it with: docker compose up -d"
                ),
                "chunks": 0,
            }

        try:
            # Step 1: Chunk the text
            chunks = embedding_service.chunk_text(text)
            if not chunks:
                return {
                    "success": False,
                    "message": "No valid text chunks were created",
                    "chunks": 0,
                }

            logger.info(
                f"Document chunked into {len(chunks)} pieces "
                f"(source: {source_name})"
            )

            # Step 2: Generate embeddings for all chunks
            embeddings = embedding_service.generate_embeddings(chunks)

            # Step 3: Prepare vector data with metadata
            vectors_data = []
            for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
                # Create a deterministic ID from source + chunk index
                chunk_id = hashlib.md5(
                    f"{source_name}_{i}_{chunk[:50]}".encode()
                ).hexdigest()

                vectors_data.append(
                    {
                        "id": chunk_id,
                        "vector": embedding,
                        "meta": {
                            "text": chunk,
                            "source": source_name,
                            "chunk_index": i,
                            "total_chunks": len(chunks),
                        },
                    }
                )

            # Step 4: Upsert to Endee
            success = endee_client.upsert_vectors(vectors_data)

            return {
                "success": success,
                "message": (
                    f"Successfully ingested {len(chunks)} chunks"
                    if success
                    else "Failed to upsert vectors to Endee"
                ),
                "chunks": len(chunks),
                "source": source_name,
            }

        except Exception as e:
            logger.error(f"Document ingestion failed: {e}")
            return {
                "success": False,
                "message": f"Ingestion error: {str(e)}",
                "chunks": 0,
            }

    def semantic_search(self, query, top_k=5):
        """
        Perform semantic search against the Endee vector database.

        Args:
            query (str): User's search query
            top_k (int): Number of results to return

        Returns:
            dict: Search results with scores and metadata
        """
        from app.services.embedding import embedding_service
        from app.services.endee_client import endee_client

        if not endee_client.is_connected():
            return {
                "success": False,
                "query": query,
                "results": [],
                "total": 0,
                "message": (
                    "Endee vector database is not connected. "
                    "Start it with: docker compose up -d"
                ),
            }

        try:
            # Step 1: Generate query embedding
            query_embedding = embedding_service.generate_embedding(query)

            # Step 2: Query Endee for similar vectors
            results = endee_client.query_vectors(query_embedding, top_k=top_k)

            # Step 3: Format results
            formatted_results = []
            for result in results:
                metadata = result.get("metadata", {})
                formatted_results.append(
                    {
                        "id": result.get("id", ""),
                        "score": round(result.get("score", 0.0), 4),
                        "text": metadata.get("text", ""),
                        "source": metadata.get("source", "unknown"),
                        "chunk_index": metadata.get("chunk_index", 0),
                    }
                )

            return {
                "success": True,
                "query": query,
                "results": formatted_results,
                "total": len(formatted_results),
            }

        except Exception as e:
            logger.error(f"Semantic search failed: {e}")
            return {
                "success": False,
                "query": query,
                "results": [],
                "total": 0,
                "message": f"Search error: {str(e)}",
            }

    def rag_answer(self, question, top_k=5):
        """
        Generate a RAG-powered answer: retrieve context from Endee,
        then generate an answer using OpenAI's LLM.

        Args:
            question (str): User's question
            top_k (int): Number of context chunks to retrieve

        Returns:
            dict: Answer with sources and context
        """
        try:
            # Step 1: Retrieve relevant context via semantic search
            search_results = self.semantic_search(question, top_k=top_k)
            context_chunks = search_results.get("results", [])

            if not context_chunks:
                return {
                    "success": True,
                    "question": question,
                    "answer": (
                        "I couldn't find any relevant information in the knowledge "
                        "base. Please try ingesting some documents first, or "
                        "rephrase your question."
                    ),
                    "sources": [],
                    "model": "none",
                }

            # Step 2: Build context string from retrieved chunks
            context_text = "\n\n---\n\n".join(
                [
                    f"[Source: {chunk['source']}, "
                    f"Relevance: {chunk['score']}]\n{chunk['text']}"
                    for chunk in context_chunks
                ]
            )

            # Step 3: Generate answer using LLM
            if self.openai_client:
                from app.config import Config
                answer = self._generate_openai_answer(question, context_text)
                model_used = Config.OPENAI_MODEL
            else:
                # Fallback: return context-based summary without LLM
                answer = self._generate_fallback_answer(question, context_chunks)
                model_used = "fallback (no OpenAI key)"

            # Step 4: Format sources
            sources = [
                {
                    "source": chunk["source"],
                    "score": chunk["score"],
                    "preview": (
                        chunk["text"][:150] + "..."
                        if len(chunk["text"]) > 150
                        else chunk["text"]
                    ),
                }
                for chunk in context_chunks
            ]

            return {
                "success": True,
                "question": question,
                "answer": answer,
                "sources": sources,
                "model": model_used,
                "context_chunks_used": len(context_chunks),
            }

        except Exception as e:
            logger.error(f"RAG answer generation failed: {e}")
            return {
                "success": False,
                "question": question,
                "answer": f"Error generating answer: {str(e)}",
                "sources": [],
            }

    def _generate_openai_answer(self, question, context):
        """Generate an answer using OpenAI's chat completion API."""
        from app.config import Config

        system_prompt = (
            "You are a helpful AI assistant that answers questions based on the "
            "provided context. Use ONLY the information from the context to answer. "
            "If the context doesn't contain enough information, say so clearly. "
            "Be concise, accurate, and cite which source the information comes from."
        )

        user_prompt = (
            f"Context:\n{context}\n\n"
            f"Question: {question}\n\n"
            f"Please provide a comprehensive answer based on the context above."
        )

        response = self.openai_client.chat.completions.create(
            model=Config.OPENAI_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.3,
            max_tokens=1000,
        )

        return response.choices[0].message.content

    @staticmethod
    def _generate_fallback_answer(question, context_chunks):
        """
        Generate a simple context-based answer when OpenAI is not available.
        Returns the most relevant chunks as the answer.
        """
        if not context_chunks:
            return "No relevant information found."

        answer_parts = [
            f"Based on the knowledge base, here's what I found "
            f"related to your question:\n"
        ]

        for i, chunk in enumerate(context_chunks[:3], 1):
            answer_parts.append(
                f"\n**{i}. [Relevance: {chunk['score']}]**\n{chunk['text']}\n"
            )

        answer_parts.append(
            "\n\n💡 *Note: For AI-generated synthesized answers, "
            "configure your OpenAI API key in the .env file.*"
        )

        return "\n".join(answer_parts)


# Global instance (lightweight — no heavy init at import time)
retrieval_service = RetrievalService()
