"""Chaîne RAG : récupération de fiches CAPA + génération locale avec citations.

Le retriever et le LLM sont injectables (paramètres ``retriever`` / ``generate``)
afin de tester la logique — filtrage de pertinence, repli « contexte
insuffisant », construction des citations — sans ChromaDB ni Ollama.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from functools import lru_cache

from rag.config import (
    INSUFFICIENT_CONTEXT_MESSAGE,
    RAG_MIN_RELEVANCE,
    RAG_TOP_K,
)

SYSTEM_PROMPT = (
    "Tu es un assistant qualité pharmaceutique. Réponds à la question en "
    "t'appuyant EXCLUSIVEMENT sur les extraits de fiches déviation / CAPA "
    "fournis. Cite les identifiants de déviation (ex. DEV-2025-1001) dans ta "
    "réponse. Si les extraits ne permettent pas de répondre, dis-le clairement "
    "sans inventer."
)


@dataclass(frozen=True)
class Hit:
    """Résultat de récupération : un chunk CAPA et son score de pertinence."""

    text: str
    source: str
    deviation_id: str
    excerpt: str
    score: float


@dataclass(frozen=True)
class Citation:
    source: str
    deviation_id: str | None
    excerpt: str


@dataclass(frozen=True)
class RagAnswer:
    answer: str
    citations: list[Citation] = field(default_factory=list)
    context_found: bool = False


# Type des dépendances injectables.
Retriever = Callable[[str, int], list[Hit]]
Generator = Callable[[str, str], str]  # (prompt, system) -> texte


def build_prompt(question: str, hits: list[Hit]) -> str:
    """Assemble le contexte cité et la question en un prompt unique."""
    blocks = []
    for i, h in enumerate(hits, start=1):
        blocks.append(f"[Extrait {i} — {h.deviation_id} — source {h.source}]\n{h.text}")
    context = "\n\n".join(blocks)
    return (
        f"Extraits de fiches déviation / CAPA :\n\n{context}\n\n"
        f"Question : {question}\n\n"
        "Réponse (en citant les identifiants de déviation pertinents) :"
    )


def _dedup_citations(hits: list[Hit]) -> list[Citation]:
    """Une citation par (déviation, source), en conservant le meilleur extrait."""
    seen: set[tuple[str, str]] = set()
    citations: list[Citation] = []
    for h in hits:
        key = (h.deviation_id, h.source)
        if key in seen:
            continue
        seen.add(key)
        citations.append(
            Citation(source=h.source, deviation_id=h.deviation_id or None, excerpt=h.excerpt)
        )
    return citations


def answer(
    question: str,
    *,
    retriever: Retriever | None = None,
    generate: Generator | None = None,
    top_k: int = RAG_TOP_K,
    min_relevance: float = RAG_MIN_RELEVANCE,
) -> RagAnswer:
    """Répond à ``question`` avec citations obligatoires, ou repli si contexte nul.

    Garde-fous :
      - aucun extrait au-dessus du seuil de pertinence -> « contexte insuffisant » ;
      - sinon, génération contrainte au contexte + citations dédupliquées.
    """
    retriever = retriever or _default_retriever
    generate = generate or _default_generate

    hits = retriever(question, top_k)
    relevant = [h for h in hits if h.score >= min_relevance]

    if not relevant:
        return RagAnswer(answer=INSUFFICIENT_CONTEXT_MESSAGE, citations=[], context_found=False)

    prompt = build_prompt(question, relevant)
    text = generate(prompt, SYSTEM_PROMPT)
    return RagAnswer(
        answer=text,
        citations=_dedup_citations(relevant),
        context_found=True,
    )


# --- Implémentations réelles (imports lourds paresseux) --------------------


@lru_cache(maxsize=1)
def _vectorstore():
    """Construit (une fois) le vector store Chroma + embeddings locaux."""
    from langchain_chroma import Chroma
    from langchain_huggingface import HuggingFaceEmbeddings

    from rag.config import CHROMA_DIR, COLLECTION_NAME, EMBEDDING_MODEL

    embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)
    return Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=embeddings,
        persist_directory=str(CHROMA_DIR),
    )


def _default_retriever(question: str, top_k: int) -> list[Hit]:
    store = _vectorstore()
    results = store.similarity_search_with_relevance_scores(question, k=top_k)
    hits: list[Hit] = []
    for doc, score in results:
        meta = doc.metadata or {}
        hits.append(
            Hit(
                text=doc.page_content,
                source=meta.get("source", "?"),
                deviation_id=meta.get("deviation_id", ""),
                excerpt=meta.get("excerpt", doc.page_content[:280]),
                score=float(score),
            )
        )
    return hits


def _default_generate(prompt: str, system: str) -> str:
    from rag.llm import OllamaClient

    return OllamaClient().generate(prompt, system=system)
