# 🧠 Endee AI — Semantic Search & RAG Chatbot

> A production-ready AI-powered semantic search engine and RAG (Retrieval Augmented Generation) chatbot built with **Endee** vector database, Flask, and Sentence-Transformers.

![Python](https://img.shields.io/badge/Python-3.9+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.1-000000?style=for-the-badge&logo=flask&logoColor=white)
![Endee](https://img.shields.io/badge/Endee-Vector_DB-6366f1?style=for-the-badge)
![License](https://img.shields.io/badge/License-Apache_2.0-green?style=for-the-badge)

---

## 📋 Table of Contents

- [Problem Statement](#-problem-statement)
- [Solution Overview](#-solution-overview)
- [System Architecture](#-system-architecture)
- [How Endee is Used](#-how-endee-is-used-as-vector-database)
- [Features](#-features)
- [Tech Stack](#-tech-stack)
- [Setup Instructions](#-setup-instructions)
- [How to Run](#-how-to-run)
- [API Reference](#-api-reference)
- [Sample Outputs](#-sample-outputs)
- [Project Structure](#-project-structure)
- [Future Improvements](#-future-improvements)

---

## 🎯 Problem Statement

Traditional keyword-based search fails to understand the **meaning** behind user queries. When users search for "How do machines learn from data?", keyword search won't match documents about "neural network training" or "backpropagation algorithms" — even though they're semantically related.

Additionally, modern AI applications need to **ground LLM responses in factual data** to reduce hallucination and provide accurate, sourced answers.

## 💡 Solution Overview

This project solves both problems with a unified platform:

1. **Semantic Search** — Converts documents and queries into vector embeddings, storing them in Endee for fast similarity retrieval. Returns relevant results even when exact keywords don't match.

2. **RAG Chatbot** — Retrieves relevant document chunks from Endee, then uses an LLM (OpenAI GPT) to generate accurate, contextually-grounded answers with source citations.

3. **Document Ingestion** — A pipeline that chunks text, generates embeddings using sentence-transformers, and stores them in Endee with metadata for retrieval.

---

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────┐
│                   Web Browser (UI)                   │
│         Search │ Chat │ Document Ingestion            │
└────────┬───────┴──────┴───────┬──────────────────────┘
         │        HTTP API       │
         ▼                       ▼
┌─────────────────────────────────────────────────────┐
│              Flask Backend (Python)                   │
│                                                       │
│  ┌──────────┐  ┌──────────────┐  ┌───────────────┐  │
│  │ Routes   │  │ Retrieval    │  │ Embedding     │  │
│  │ (API)    │→ │ Service      │→ │ Service       │  │
│  └──────────┘  │ (RAG Logic)  │  │ (Sentence-    │  │
│                └──────┬───────┘  │  Transformers) │  │
│                       │          └───────────────┘  │
│                       ▼                              │
│          ┌─────────────────────┐                    │
│          │ Endee Client        │                    │
│          │ (Python SDK)        │                    │
│          └──────────┬──────────┘                    │
└─────────────────────┼───────────────────────────────┘
                      │ HTTP :8080
                      ▼
         ┌─────────────────────┐
         │   Endee Vector DB   │
         │   (Docker Server)   │
         │                     │
         │  Index: semantic_   │
         │  search             │
         │  Dim: 384 (cosine)  │
         │  Precision: INT8    │
         └─────────────────────┘
```

---

## 🗄️ How Endee is Used as Vector Database

Endee serves as the **core retrieval engine** for this project:

| Operation | Endee API | Purpose |
|-----------|-----------|---------|
| **Create Index** | `client.create_index(name, dimension=384, space_type="cosine", precision=INT8)` | One-time setup of the vector index |
| **Store Vectors** | `index.upsert([{id, vector, meta}])` | Store document chunk embeddings with metadata |
| **Similarity Search** | `index.query(vector, top_k=5)` | Find the most similar documents to a query |

**Why Endee?**
- ⚡ High-performance C++ engine with AVX2/AVX512 optimization
- 📊 Handles up to 1B vectors on a single node
- 🔍 Cosine similarity with INT8 quantization for speed
- 🏷️ Metadata storage alongside vectors for filtering
- 🐳 Easy Docker deployment with persistent volumes

---

## ✨ Features

- 🔍 **Semantic Search** — AI-powered search beyond keyword matching
- 💬 **RAG Chatbot** — Context-grounded AI answers with source citations
- 📥 **Document Ingestion** — Automatic chunking, embedding, and storage
- 📊 **Database Stats** — Real-time Endee connection and index monitoring
- 🎨 **Premium UI** — Dark glassmorphism design with animations
- 🔌 **REST API** — Clean JSON endpoints for integration
- 🧩 **Modular** — Clean service-oriented architecture
- 📱 **Responsive** — Works on desktop and mobile

---

## 🛠️ Tech Stack

| Component | Technology |
|-----------|-----------|
| **Vector Database** | Endee (Docker) |
| **Backend** | Flask 3.1, Python 3.9+ |
| **Embeddings** | Sentence-Transformers (`all-MiniLM-L6-v2`, 384-dim) |
| **LLM (RAG)** | OpenAI GPT-3.5-turbo (optional) |
| **Frontend** | HTML5, Vanilla CSS, JavaScript |
| **Deployment** | Docker Compose |

---

## 📦 Setup Instructions

### Prerequisites

- **Python 3.9+** installed
- **Docker** and Docker Compose installed
- (Optional) OpenAI API key for RAG chat

### Step 1: Clone the Repository

```bash
git clone https://github.com/your-username/endee-ai-semantic-search.git
cd endee-ai-semantic-search
```

### Step 2: Start Endee Vector Database

```bash
docker compose up -d
```

Verify it's running:
```bash
docker ps
# Should show: endee-server
```

### Step 3: Set Up Python Environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate
```

### Step 4: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 5: Configure Environment

```bash
cp .env.example .env
```

Edit `.env` and set your configuration:
- `ENDEE_HOST` — Endee server host (default: `localhost`)
- `OPENAI_API_KEY` — Your OpenAI key (optional, for RAG chat)

---

## 🚀 How to Run

### Start the Application

```bash
python -m app.main
```

The server starts at **http://localhost:5000**

### Quick Demo

1. Open http://localhost:5000
2. Go to **Ingest** tab → Click **"Load Sample Data"**
3. Go to **Search** tab → Try: *"How do neural networks learn?"*
4. Go to **Chat** tab → Ask: *"What is retrieval augmented generation?"*

---

## 📡 API Reference

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/health` | GET | Health check |
| `/api/stats` | GET | Index statistics |
| `/api/ingest` | POST | Ingest text document |
| `/api/ingest/sample` | POST | Load sample data |
| `/api/search` | POST | Semantic search |
| `/api/chat` | POST | RAG chatbot |

### Example: Semantic Search

```bash
curl -X POST http://localhost:5000/api/search \
  -H "Content-Type: application/json" \
  -d '{"query": "vector databases for AI", "top_k": 5}'
```

### Example: RAG Chat

```bash
curl -X POST http://localhost:5000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"question": "What is semantic search?"}'
```

---

## 📸 Sample Outputs

### Search Results
```json
{
  "success": true,
  "query": "How do machines learn?",
  "results": [
    {
      "id": "abc123",
      "score": 0.8742,
      "text": "Machine learning is a subset of artificial intelligence...",
      "source": "sample_ai_ml_data"
    }
  ],
  "total": 5
}
```

### RAG Chat Response
```json
{
  "success": true,
  "question": "What is RAG?",
  "answer": "RAG (Retrieval-Augmented Generation) is an AI framework...",
  "sources": [
    {"source": "sample_ai_ml_data", "score": 0.9123}
  ],
  "model": "gpt-3.5-turbo"
}
```

---

## 📂 Project Structure

```
endee-ai-semantic-search/
│
├── app/
│   ├── __init__.py
│   ├── main.py              # Flask app entry point
│   ├── config.py             # Environment configuration
│   ├── routes.py             # REST API endpoints
│   ├── services/
│   │   ├── __init__.py
│   │   ├── endee_client.py   # Endee SDK wrapper
│   │   ├── embedding.py      # Sentence-transformers service
│   │   └── retrieval.py      # RAG & search orchestrator
│   └── static/
│       ├── index.html         # SPA frontend
│       ├── css/style.css      # Glassmorphism theme
│       └── js/app.js          # Frontend logic
│
├── data/
│   └── sample_data.txt        # Sample AI/ML knowledge base
│
├── requirements.txt
├── docker-compose.yml
├── .env.example
├── .gitignore
└── README.md
```

---

## 🔮 Future Improvements

- [ ] **File Upload** — PDF, DOCX, and Markdown file upload and parsing
- [ ] **Streaming Chat** — Server-Sent Events for real-time response streaming
- [ ] **Multi-Index** — Support multiple knowledge base indexes
- [ ] **Authentication** — User auth with API key management
- [ ] **Hybrid Search** — Combine dense and sparse vectors using Endee's hybrid capabilities
- [ ] **Payload Filtering** — Metadata-based filtering on search results
- [ ] **Analytics Dashboard** — Query logs, usage metrics, and performance monitoring
- [ ] **Model Selection** — Switch between embedding models at runtime
- [ ] **Kubernetes Deployment** — Helm chart for production deployment
- [ ] **Evaluation Pipeline** — Automated retrieval quality benchmarks

---

## 📄 License

This project is licensed under the Apache License 2.0. See [LICENSE](LICENSE) for details.

---

<p align="center">
  Built with ❤️ using <a href="https://github.com/endee-io/endee">Endee</a> Vector Database
</p>
