def build_answer_prompt(query: str, contexts: list[str]) -> str:
    # TODO: Create strict citation-grounded prompt template.
    # TODO: Include Vietnamese academic/policy response style rules.
    context_block = "\n\n".join(contexts)
    return (
        "You are a university policy assistant. Answer only from provided context.\n"
        f"Question: {query}\n"
        f"Context:\n{context_block}\n"
        "If context is insufficient, state uncertainty."
    )
