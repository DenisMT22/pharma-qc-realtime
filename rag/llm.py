"""Client de génération local via Ollama (aucune API externe, aucune clé).

Vérifie au démarrage qu'Ollama est joignable et que le modèle demandé est
disponible, avec des messages d'erreur explicites (service arrêté / modèle
non téléchargé).
"""

from __future__ import annotations

import httpx

from rag.config import OLLAMA_BASE_URL, OLLAMA_MODEL, RAG_MAX_TOKENS


class OllamaError(RuntimeError):
    """Erreur de communication avec le service Ollama (message actionnable)."""


class OllamaClient:
    """Enveloppe minimale de l'API HTTP d'Ollama (`/api/tags`, `/api/generate`)."""

    def __init__(
        self,
        host: str = OLLAMA_BASE_URL,
        model: str = OLLAMA_MODEL,
        timeout: float = 120.0,
    ) -> None:
        self.host = host.rstrip("/")
        self.model = model
        self.timeout = timeout

    def check_available(self) -> None:
        """Lève ``OllamaError`` avec un message clair si Ollama/le modèle manque."""
        try:
            resp = httpx.get(f"{self.host}/api/tags", timeout=5.0)
            resp.raise_for_status()
        except (httpx.ConnectError, httpx.ConnectTimeout) as exc:
            raise OllamaError(
                f"Ollama injoignable sur {self.host}. Démarrez le service "
                f"(`ollama serve`) puis réessayez."
            ) from exc
        except httpx.HTTPError as exc:
            raise OllamaError(f"Ollama a répondu par une erreur : {exc}") from exc

        installed = {m.get("name", "") for m in resp.json().get("models", [])}
        # Ollama nomme les modèles avec un tag (ex. `llama3.2:3b`) ; on tolère
        # l'absence de tag côté configuration (`llama3.2` == `llama3.2:latest`).
        wanted = self.model if ":" in self.model else f"{self.model}:latest"
        if self.model not in installed and wanted not in installed:
            raise OllamaError(
                f"Modèle Ollama « {self.model} » absent. Téléchargez-le avec "
                f"`ollama pull {self.model}`."
            )

    def generate(self, prompt: str, system: str | None = None) -> str:
        """Appel de génération (non-streamé). Vérifie d'abord la disponibilité."""
        self.check_available()
        payload: dict = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {"num_predict": RAG_MAX_TOKENS, "temperature": 0.1},
        }
        if system:
            payload["system"] = system
        try:
            resp = httpx.post(f"{self.host}/api/generate", json=payload, timeout=self.timeout)
            resp.raise_for_status()
        except httpx.HTTPError as exc:
            raise OllamaError(f"Échec de génération Ollama : {exc}") from exc
        return resp.json().get("response", "").strip()
