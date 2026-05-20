from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    APP_NAME: str = "RAGUS API"
    APP_VERSION: str = "0.1.0"
    API_V1_PREFIX: str = "/api/v1"
    BACKEND_CORS_ORIGINS: list[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]

    OPENAI_API_KEY: str = ""
    GEMINI_API_KEY: str = ""

    RAG_CHROMA_PERSIST_DIRECTORY: str = str(BACKEND_DIR / "data" / "chroma")
    RAG_CHROMA_COLLECTION_NAME: str = "ragus_documents"
    RAG_EMBEDDING_MODEL_NAME: str = "BAAI/bge-m3"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


settings = Settings()
