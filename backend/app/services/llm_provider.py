from typing import Protocol


class LLMProvider(Protocol):
    def generate(self, prompt: str) -> str:
        ...


class OpenAIProvider:
    def generate(self, prompt: str) -> str:
        # TODO: Implement OpenAI completion/chat call.
        raise NotImplementedError("OpenAI provider is not implemented yet.")


class GeminiProvider:
    def generate(self, prompt: str) -> str:
        # TODO: Implement Gemini completion/chat call.
        raise NotImplementedError("Gemini provider is not implemented yet.")
