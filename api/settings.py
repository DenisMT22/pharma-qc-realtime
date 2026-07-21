"""Paramètres applicatifs de l'API (chargés depuis l'environnement / .env)."""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    api_title: str = "Pharma QC Realtime API"
    api_version: str = "0.1.0"

    # La configuration du RAG (Ollama, embeddings, chemins) est centralisée
    # dans `rag/config.py` (source unique, lue depuis l'environnement).


_settings: Settings | None = None


def get_settings() -> Settings:
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings
