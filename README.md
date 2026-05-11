# RAGUS

RAGUS is a monorepo starter for a Vietnamese university-policy Retrieval-Augmented Generation (RAG) question-answering system.

## Purpose

- Provide a clean baseline for policy document ingestion and citation-grounded QA.
- Separate frontend and backend concerns for scalable development.
- Support multiple LLM providers (OpenAI/Gemini) via an abstraction layer.

## Architecture Overview

- `frontend/`: Next.js + TypeScript + Tailwind chat client and upload UI placeholders.
- `backend/`: FastAPI service with modular RAG structure.
- `backend/app/rag/ingestion/`: Ingestion pipeline (parse -> chunk -> embed -> index).
- `backend/app/rag/retrieval/`: Retrieval pipeline for context fetch and answer generation.
- `backend/app/rag/vectorstore/`: ChromaDB integration placeholders.
- `backend/app/rag/prompts/`: Prompt templates for grounded, citation-based answers.
- `docs/`: Project documentation.

## Getting Started

### 1) Backend (FastAPI)

From repository root:

```bash
python -m venv .venv
source .venv/Scripts/activate
pip install -r requirements.txt
cp .env.example .env
cd backend
uvicorn app.main:app --reload --port 8000
```

Backend API base URL:

- `http://localhost:8000`
- Health check: `GET /health`
- API prefix: `/api/v1`

### 2) Frontend (Next.js)

In a new terminal from repository root:

```bash
cd frontend
npm install
npm run dev
```

Frontend URL:

- `http://localhost:3000`

## Current Scope

This scaffold intentionally contains placeholders and TODOs only. Full business logic for parsing, embedding, retrieval, and LLM calls is not implemented yet.
