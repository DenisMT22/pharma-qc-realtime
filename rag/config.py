"""Configuration du module RAG (100 % local : embeddings locaux + Ollama).

Aucune clé API ni service externe : les embeddings tournent en local
(sentence-transformers) et la génération via Ollama sur la machine hôte.
"""

from __future__ import annotations

import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# --- Corpus & index ---
CAPA_DIR = Path(os.getenv("CAPA_DIR", PROJECT_ROOT / "data" / "capa"))
CHROMA_DIR = Path(os.getenv("CHROMA_DIR", PROJECT_ROOT / "rag" / "vectorstore"))
COLLECTION_NAME = "capa"

# --- Embeddings (locaux, hors-ligne) ---
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")

# --- Génération (Ollama, local) ---
# Depuis un conteneur, pointer vers l'hôte : http://host.docker.internal:11434
# (variable OLLAMA_BASE_URL, injectée par docker-compose). En local, la valeur
# par défaut vise le service Ollama de la machine. OLLAMA_HOST reste accepté
# comme alias rétro-compatible.
OLLAMA_BASE_URL = (
    os.getenv("OLLAMA_BASE_URL") or os.getenv("OLLAMA_HOST") or "http://localhost:11434"
)
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:3b")

# --- Récupération ---
RAG_TOP_K = int(os.getenv("RAG_TOP_K", "6"))
RAG_MAX_TOKENS = int(os.getenv("RAG_MAX_TOKENS", "1024"))
# Score de pertinence minimal (0..1) pour juger un contexte suffisant.
RAG_MIN_RELEVANCE = float(os.getenv("RAG_MIN_RELEVANCE", "0.25"))

# Message de repli lorsque le contexte récupéré est insuffisant.
INSUFFICIENT_CONTEXT_MESSAGE = (
    "Contexte insuffisant : aucune fiche déviation / CAPA pertinente n'a été "
    "trouvée pour répondre à cette question."
)
