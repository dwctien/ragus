# RAGUS

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Next.js](https://img.shields.io/badge/Next.js-14-000000?logo=nextdotjs&logoColor=white)](https://nextjs.org/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.5-3178C6?logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![TailwindCSS](https://img.shields.io/badge/TailwindCSS-3.4-06B6D4?logo=tailwindcss&logoColor=white)](https://tailwindcss.com/)
[![ChromaDB](https://img.shields.io/badge/ChromaDB-Vector%20Store-5B21B6)](https://www.trychroma.com/)
[![Gemini](https://img.shields.io/badge/Gemini-Grounded%20Generation-4285F4?logo=googlegemini&logoColor=white)](https://ai.google.dev/)
[![License](https://img.shields.io/badge/License-Not%20specified-lightgrey.svg)](#license)

> OCR-based Vietnamese RAG system for grounded question answering on University of Science, VNU-HCM documents.

RAGUS is an OCR-first Retrieval-Augmented Generation system designed for Vietnamese university documents from the University of Science, VNU-HCM. It answers questions using scanned PDFs such as regulations, scholarship policies, tuition rules, training rules, student handbook content, and general university information.

The project focuses on practical document-grounded QA: OCR extraction from image-based PDFs, OCR-aware chunking, dense vector retrieval with ChromaDB, Gemini-based answer generation, citations, downloadable source PDFs, and response guardrails for uncertainty handling.

## Features

- OCR pipeline for scanned, image-based university PDFs.
- Vietnamese semantic retrieval using `BAAI/bge-m3` sentence embeddings.
- ChromaDB-backed vector index with persistent local storage.
- Gemini-based grounded answer generation.
- Source citations with document name and page metadata.
- Downloadable PDF source files served by the backend.
- Retrieval inspection scripts for manual debugging and top-k review.
- OCR-aware chunking to reduce fragmentation caused by noisy page text.
- Response policy layer for uncertainty handling and grounded answers.
- Next.js chat frontend with TypeScript and TailwindCSS.
- FastAPI backend with modular ingestion, retrieval, guardrail, and API layers.

## System Architecture

```mermaid
flowchart LR
    A[Scanned university PDFs] --> B[PDF page rendering]
    B --> C[OCR extraction]
    C --> D[OCR-aware chunking]
    D --> E[BAAI/bge-m3 embeddings]
    E --> F[(ChromaDB)]

    U[User question] --> Q[Query embedding]
    Q --> F
    F --> R[Top-k retrieved chunks]
    R --> G[Gemini grounded generation]
    G --> P[Response policy layer]
    P --> O[Answer with citations]

    O --> S[Downloadable PDF sources]
```

## Workflow

### Offline Indexing

The indexing path converts scanned PDF sources into searchable vector representations:

```text
PDF -> page images -> OCR -> OCR-aware chunking -> embeddings -> ChromaDB
```

```mermaid
flowchart TD
    A[PDF documents in backend/data] --> B[Render pages as images]
    B --> C[Run OCR per page]
    C --> D[Normalize OCR text]
    D --> E[Create OCR-aware chunks]
    E --> F[Generate BAAI/bge-m3 embeddings]
    F --> G[Store chunks, metadata, and vectors in ChromaDB]
```

### Online Retrieval

The runtime path retrieves relevant evidence and generates a grounded response:

```text
query -> embedding -> retrieval -> Gemini answer -> response policy layer -> answer + citations
```

```mermaid
flowchart TD
    Q[User query] --> E[Generate query embedding]
    E --> R[Retrieve top-k chunks from ChromaDB]
    R --> I[Inspect source metadata]
    I --> G[Generate grounded answer with Gemini]
    G --> P[Apply response policy and uncertainty handling]
    P --> A[Return answer, citations, and source links]
```

## OCR Challenges

RAGUS is built around the reality that many university documents are scanned PDFs rather than selectable text. This introduces several constraints:

- OCR noise can produce misspellings, broken Vietnamese diacritics, irregular spacing, and page artifacts.
- Tables often lose their original row-column structure during OCR.
- Retrieval can find semantically related text, but it does not fully reconstruct complex document layouts.
- Policy tables, such as IELTS graduation requirement tables, may require careful source inspection because OCR text may flatten columns or separate related values.

The system mitigates these issues with OCR-aware chunking, source citations, and retrieval inspection, but it does not claim perfect document understanding.

## Retrieval Inspection

The project includes a manual retrieval debugging workflow for evaluating what the vector store returns before the LLM generates an answer.

Typical inspection tasks include:

- Running manual Vietnamese queries against the ChromaDB index.
- Reviewing top-k retrieved chunks, scores, source filenames, page numbers, and chunk IDs.
- Checking whether OCR-aware chunking keeps policy clauses and related context together.
- Comparing generated answers against retrieved evidence and original PDF pages.
- Identifying cases where OCR noise or table flattening affects retrieval quality.

Example:

```bash
cd backend
python scripts/inspect_retrieval.py "Chuẩn IELTS đầu ra của hệ đại trà là bao nhiêu?" --top-k 5
```

For repeatable notes and manual checks, see `eval/manual_retrieval_tests.md`.

## Tech Stack

| Layer | Technology |
| --- | --- |
| Frontend | Next.js 14, React 18, TypeScript, TailwindCSS |
| Backend | FastAPI, Pydantic, Uvicorn |
| OCR / PDF | `pdf2image`, `pytesseract`, `pypdf` |
| Embeddings | `sentence-transformers`, `BAAI/bge-m3` |
| Vector Store | ChromaDB |
| Generation | Google Gemini |
| Evaluation / Debugging | Manual retrieval scripts, top-k inspection |

## Project Structure

```text
ragus/
+-- backend/
|   +-- app/
|   |   +-- api/                 # FastAPI routes
|   |   +-- core/                # Configuration
|   |   +-- models/              # Request/response models
|   |   +-- rag/
|   |   |   +-- chunking/        # OCR-aware chunking
|   |   |   +-- embeddings/      # BAAI/bge-m3 embedding service
|   |   |   +-- guardrails/      # Response policy layer
|   |   |   +-- ingestion/       # Ingestion pipeline
|   |   |   +-- parsers/         # PDF/OCR parsing
|   |   |   +-- prompts/         # Grounded QA prompts
|   |   |   +-- retrieval/       # Retrieval and answer pipeline
|   |   |   +-- vectorstore/     # ChromaDB client
|   |   +-- main.py              # FastAPI application
|   +-- data/                    # Source PDFs and local ChromaDB index
|   +-- scripts/                 # Ingestion, OCR, embedding, retrieval tests
+-- eval/
|   +-- manual_retrieval_tests.md
+-- frontend/
|   +-- app/                     # Next.js app router UI
|   +-- package.json
|   +-- tailwind.config.ts
+-- requirements.txt
+-- README.md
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

`RAG_EMBEDDING_MODEL_NAME` is used by the current backend configuration. `EMBEDDING_MODEL_NAME` is included as a conventional alias for environments that map model names externally.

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

## Example Questions

- Sinh viên năm cuối có cần đủ 14 tín chỉ để xét học bổng không?
- Điểm rèn luyện có dùng để xét tốt nghiệp không?
- Trường được thành lập vào năm nào?
- Chuẩn IELTS đầu ra của hệ đại trà là bao nhiêu?

## Known Limitations

- OCR quality depends on scan resolution, page layout, font quality, and Vietnamese diacritic recognition.
- Table-heavy documents may lose structural information during OCR, especially when rows and columns are visually dense.
- Retrieval identifies relevant chunks but does not guarantee complete reconstruction of complex tables or multi-page policy logic.
- Answers should be treated as grounded assistance, not an official substitute for university regulations.
- The project is intended to run locally. The `BAAI/bge-m3` embedding model is larger than typical 512MB free-tier deployment limits, so local runtime is the recommended operating mode for reliable indexing and retrieval.
- No benchmark claims are made; quality should be assessed with targeted retrieval inspection and source verification.

## Future Improvements

- Add table-aware OCR or layout parsing for policy tables.
- Add reranking after initial vector retrieval.
- Add automated evaluation sets for common student-policy questions.
- Improve citation granularity with page-level snippets and highlighted source spans.
- Support incremental indexing instead of resetting the full collection.
- Add optional deployment profiles with smaller embedding models for constrained environments.
- Add richer admin tools for document ingestion and retrieval diagnostics.

## License

No open-source license file is currently included. Add a `LICENSE` file before distributing, reusing, or accepting external contributions.
