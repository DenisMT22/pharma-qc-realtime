"""Construit l'index ChromaDB des fiches CAPA avec des embeddings locaux.

Embeddings : sentence-transformers (all-MiniLM-L6-v2) exécutés en local, sans
appel réseau une fois le modèle téléchargé. Aucune clé API.

Usage :
    python -m rag.ingest
"""

from __future__ import annotations

import shutil
from pathlib import Path

from rag.config import (
    CAPA_DIR,
    CHROMA_DIR,
    COLLECTION_NAME,
    EMBEDDING_MODEL,
)
from rag.documents import load_capa_chunks


def _reset_store_dir(chroma_dir: Path) -> None:
    """Vide le répertoire d'index (hors ``.gitkeep``) pour une reconstruction propre."""
    if chroma_dir.exists():
        for entry in chroma_dir.iterdir():
            if entry.name == ".gitkeep":
                continue
            if entry.is_dir():
                shutil.rmtree(entry)
            else:
                entry.unlink()
    chroma_dir.mkdir(parents=True, exist_ok=True)


def build_index(
    capa_dir: Path = CAPA_DIR,
    chroma_dir: Path = CHROMA_DIR,
    embedding_model: str = EMBEDDING_MODEL,
) -> int:
    """(Re)construit l'index vectoriel et retourne le nombre de chunks indexés."""
    # Imports lourds différés : le module reste importable sans ces paquets.
    from langchain_chroma import Chroma
    from langchain_core.documents import Document
    from langchain_huggingface import HuggingFaceEmbeddings

    chunks = load_capa_chunks(capa_dir)
    if not chunks:
        raise RuntimeError(
            f"Aucune fiche CAPA trouvée dans {capa_dir}. "
            "Lancez `make ingest` (génération du corpus) d'abord."
        )

    _reset_store_dir(chroma_dir)

    documents = [
        Document(
            page_content=c.text,
            metadata={
                "source": c.source,
                "deviation_id": c.deviation_id,
                "section": c.section,
                "excerpt": c.excerpt,
            },
        )
        for c in chunks
    ]

    embeddings = HuggingFaceEmbeddings(model_name=embedding_model)
    Chroma.from_documents(
        documents=documents,
        embedding=embeddings,
        collection_name=COLLECTION_NAME,
        persist_directory=str(chroma_dir),
    )
    print(
        f"  ✓ Index CAPA : {len(documents)} chunks "
        f"({len({c.source for c in chunks})} fiches) -> {chroma_dir}"
    )
    return len(documents)


if __name__ == "__main__":
    build_index()
