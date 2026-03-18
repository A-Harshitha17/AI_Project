"""
Flask API Routes.
REST API endpoints for document ingestion, semantic search,
RAG chatbot, and system health/stats.
"""

import logging
from flask import Blueprint, request, jsonify

logger = logging.getLogger(__name__)

api = Blueprint("api", __name__, url_prefix="/api")


@api.route("/health", methods=["GET"])
def health_check():
    """Health check endpoint."""
    from app.services.endee_client import endee_client

    return jsonify(
        {
            "status": "healthy",
            "service": "Endee AI Semantic Search & RAG",
            "endee_connected": endee_client.is_connected(),
        }
    )


@api.route("/stats", methods=["GET"])
def get_stats():
    """Get vector database index statistics."""
    from app.services.endee_client import endee_client

    stats = endee_client.get_index_stats()
    return jsonify({"success": True, "stats": stats})


@api.route("/ingest", methods=["POST"])
def ingest_document():
    """
    Ingest a text document into the vector database.

    Request body (JSON):
        - text (str): Document text to ingest
        - source (str, optional): Source name/label

    Returns:
        JSON with ingestion status and chunk count
    """
    from app.services.retrieval import retrieval_service

    data = request.get_json()

    if not data or "text" not in data:
        return jsonify(
            {"success": False, "message": "Request body must include 'text' field"}
        ), 400

    text = data["text"].strip()
    if not text:
        return jsonify(
            {"success": False, "message": "Text cannot be empty"}
        ), 400

    source = data.get("source", "uploaded_document")

    result = retrieval_service.ingest_document(text, source_name=source)

    status_code = 200 if result["success"] else 500
    return jsonify(result), status_code


@api.route("/search", methods=["POST"])
def semantic_search():
    """
    Perform semantic search against the vector database.

    Request body (JSON):
        - query (str): Search query text
        - top_k (int, optional): Number of results (default: 5)

    Returns:
        JSON with ranked search results and similarity scores
    """
    from app.services.retrieval import retrieval_service

    data = request.get_json()

    if not data or "query" not in data:
        return jsonify(
            {"success": False, "message": "Request body must include 'query' field"}
        ), 400

    query = data["query"].strip()
    if not query:
        return jsonify(
            {"success": False, "message": "Query cannot be empty"}
        ), 400

    top_k = data.get("top_k", 5)
    top_k = min(max(int(top_k), 1), 20)  # Clamp between 1 and 20

    result = retrieval_service.semantic_search(query, top_k=top_k)
    return jsonify(result)


@api.route("/chat", methods=["POST"])
def rag_chat():
    """
    RAG chatbot endpoint — retrieves context and generates AI answer.

    Request body (JSON):
        - question (str): User's question
        - top_k (int, optional): Number of context chunks (default: 5)

    Returns:
        JSON with AI-generated answer and source references
    """
    from app.services.retrieval import retrieval_service

    data = request.get_json()

    if not data or "question" not in data:
        return jsonify(
            {
                "success": False,
                "message": "Request body must include 'question' field",
            }
        ), 400

    question = data["question"].strip()
    if not question:
        return jsonify(
            {"success": False, "message": "Question cannot be empty"}
        ), 400

    top_k = data.get("top_k", 5)
    top_k = min(max(int(top_k), 1), 10)  # Clamp between 1 and 10

    result = retrieval_service.rag_answer(question, top_k=top_k)
    return jsonify(result)


@api.route("/ingest/sample", methods=["POST"])
def ingest_sample_data():
    """
    Ingest the bundled sample data file into the vector database.
    Useful for quick demo setup.
    """
    import os
    from app.services.retrieval import retrieval_service

    sample_path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "data",
        "sample_data.txt",
    )

    if not os.path.exists(sample_path):
        return jsonify(
            {"success": False, "message": "Sample data file not found"}
        ), 404

    with open(sample_path, "r", encoding="utf-8") as f:
        text = f.read()

    result = retrieval_service.ingest_document(text, source_name="sample_ai_ml_data")
    return jsonify(result)
