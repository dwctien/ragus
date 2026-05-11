from app.rag.prompts.templates import build_answer_prompt


def run_retrieval_pipeline(query: str) -> dict:
    # TODO: Retrieve top-k relevant chunks from Chroma.
    # TODO: Build grounded prompt with context chunks.
    # TODO: Call selected LLM provider and return citation-aware output.
    _prompt = build_answer_prompt(query=query, contexts=[])
    return {
        "answer": "TODO: retrieval pipeline not implemented.",
        "citations": [],
    }
