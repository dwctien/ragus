# RAGUS

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Next.js](https://img.shields.io/badge/Next.js-14-000000?logo=nextdotjs&logoColor=white)](https://nextjs.org/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.5-3178C6?logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![TailwindCSS](https://img.shields.io/badge/TailwindCSS-3.4-06B6D4?logo=tailwindcss&logoColor=white)](https://tailwindcss.com/)
[![ChromaDB](https://img.shields.io/badge/ChromaDB-Vector%20Store-5B21B6)](https://www.trychroma.com/)
[![Gemini](https://img.shields.io/badge/Gemini-Grounded%20Generation-4285F4?logo=googlegemini&logoColor=white)](https://ai.google.dev/)

RAGUS is an OCR-based Vietnamese RAG system for question answering on University of Science, VNU-HCM documents. The system processes scanned university PDFs using OCR, semantic retrieval, and grounded LLM generation with citations.

![RAGUS Demo](docs/demo.png)

## Features

- OCR pipeline for scanned university PDFs
- OCR-aware chunking and Vietnamese semantic retrieval
- ChromaDB vector search with persistent local indexing
- Gemini-based grounded answer generation with citations
- Retrieval inspection and debugging tools
- Downloadable PDF source references
- FastAPI backend + Next.js frontend

## System Architecture

```mermaid
flowchart LR
    subgraph Offline["Offline Indexing"]
        A[Scanned PDFs] --> B[OCR Extraction]
        B --> C[OCR-aware Chunking]
        C --> D[Embedding Generation]
        D --> E[(ChromaDB)]
    end

    subgraph Online["Online QA"]
        Q[User Query] --> R[Query Embedding]
        R --> E
        E --> K[Top-k Retrieval]
        K --> G[Gemini Generation]
        G --> P[Response Policy Layer]
        P --> O[Grounded Answer + Citations]
    end

    classDef input fill:#DBEAFE,stroke:#2563EB,color:#111827;
    classDef process fill:#DCFCE7,stroke:#16A34A,color:#111827;
    classDef storage fill:#FEF3C7,stroke:#D97706,color:#111827;
    classDef output fill:#FCE7F3,stroke:#DB2777,color:#111827;

    class A,Q input;
    class B,C,D,R,K,G,P process;
    class E storage;
    class O output;
```

## Tech Stack

| Layer | Technology |
| --- | --- |
| Frontend | Next.js 14, React 18, TypeScript, TailwindCSS |
| Backend | FastAPI, Pydantic, Uvicorn |
| OCR / PDF | `pdf2image`, `pytesseract`, `pypdf` |
| Embeddings | `sentence-transformers`, `BAAI/bge-m3` |
| Vector Store | ChromaDB |
| Generation | Google Gemini |

## Project Structure

```text
ragus/
├── backend/
│   ├── app/
│   │   ├── api/          # FastAPI routes
│   │   ├── rag/          # Retrieval, embeddings, chunking, guardrails
│   │   └── main.py
│   ├── data/             # Source PDFs and ChromaDB persistence
│   └── scripts/          # Ingestion and retrieval inspection tools
│
├── frontend/
│   ├── app/              # Next.js frontend
│   └── package.json
│
├── requirements.txt
└── README.md
```

## Setup & Installation

### Prerequisites

- Python 3.10 or newer.
- Node.js 18 or newer.
- Tesseract OCR installed and available on `PATH`.
- Poppler installed and available on `PATH` for PDF page rendering.
- A Gemini API key from Google AI Studio.

### Backend Setup

```bash
python -m venv .venv

# Windows PowerShell
.\.venv\Scripts\Activate.ps1

# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
```

Create `backend/.env`:

```env
GEMINI_API_KEY=your_gemini_api_key
EMBEDDING_MODEL_NAME=BAAI/bge-m3
RAG_EMBEDDING_MODEL_NAME=BAAI/bge-m3
RAG_CHROMA_COLLECTION_NAME=ragus_documents
```

The embedding model and ChromaDB collection can be configured through environment variables.

### Frontend Setup

```bash
cd frontend
npm install
```

Create `frontend/.env.local`:

```env
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
```

## Running Locally

### 1. Index Documents

Place source PDFs in `backend/data`, then run:

```bash
cd backend
python scripts/ingest_documents.py
```

This command parses PDFs, performs OCR, creates chunks, generates embeddings, and stores the index in the local ChromaDB directory.

### 2. Run Backend

```bash
cd backend
uvicorn app.main:app --reload --port 8000
```

Useful endpoints:

- `GET http://localhost:8000/health`
- `GET http://localhost:8000/files/{source_pdf_name}`
- API routes under `http://localhost:8000/api/v1`

### 3. Run Frontend

```bash
cd frontend
npm run dev
```

Open:

```text
http://localhost:3000
```

### 4. Re-index Documents

Re-run indexing whenever PDFs are added, removed, or updated:

```bash
cd backend
python scripts/ingest_documents.py
```

The ingestion script resets the configured ChromaDB collection before storing the newly generated chunks.

## Known Limitations

- OCR quality depends heavily on scan quality and document layout.
- Questions that require synthesizing evidence across multiple distant document sections may still produce incomplete or incorrect answers.
- Retrieved context can occasionally include semantically related but irrelevant information, especially for broad or ambiguous queries.
- Retrieval quality is sensitive to chunking strategy and top-k configuration; relevant evidence may exist in the index but fall outside the retrieved context window.

## Future Improvements

- Expand the document collection with more university materials and support additional formats such as HTML pages crawled from the university website.
- Add a user feedback/reporting mechanism for reviewing incorrect or uncertain answers and incorporating new rule-based handling in the response policy layer.
- Introduce response and retrieval caching to reduce repeated embedding and generation costs.
- Replace heuristic chunking with more robust semantic chunking strategies.
