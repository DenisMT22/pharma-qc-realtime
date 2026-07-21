"""Paramètres applicatifs de l'API (chargés depuis l'environnement / .env)."""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    api_title: str = "Pharma QC Realtime API"
    api_version: str = "0.1.0"

    # RAG (utilisé par /ask).
    llm_api_key: str = ""
    rag_model: str = "remote-llm-model"
    rag_max_tokens: int = 1024
    rag_top_k: int = 4
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    chroma_dir: str = "rag/vectorstore"
    capa_dir: str = "data/capa"


_settings: Settings | None = None


def get_settings() -> Settings:
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings
