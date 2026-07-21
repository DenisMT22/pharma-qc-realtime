"""Tests du RAG : parsing CAPA, chaîne de réponse, garde-fous, client Ollama.

La logique (récupération -> filtrage de pertinence -> repli / citations) est
testée avec des faux retriever/LLM injectés : aucun besoin de ChromaDB,
sentence-transformers ni Ollama. Les tests restent donc verts en CI.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from api.main import app, get_answerer
from rag.chain import Citation, Hit, RagAnswer, answer, build_prompt
from rag.config import CAPA_DIR, INSUFFICIENT_CONTEXT_MESSAGE
from rag.documents import load_capa_chunks, parse_frontmatter

# --- Parsing des fiches CAPA ------------------------------------------------


def test_parse_frontmatter_extracts_fields():
    content = "---\ndeviation_id: DEV-2025-1001\nseverity: mineure\n---\n# Titre\nCorps."
    meta, body = parse_frontmatter(content)
    assert meta["deviation_id"] == "DEV-2025-1001"
    assert meta["severity"] == "mineure"
    assert body.startswith("# Titre")


def test_parse_frontmatter_without_frontmatter():
    meta, body = parse_frontmatter("Pas de frontmatter ici.")
    assert meta == {}
    assert body == "Pas de frontmatter ici."


def test_load_capa_chunks_real_corpus():
    chunks = load_capa_chunks(CAPA_DIR)
    assert len(chunks) > 0
    first = chunks[0]
    assert first.deviation_id.startswith("DEV-")
    assert first.source.endswith(".md")
    assert first.excerpt  # extrait non vide pour la citation
    # L'identifiant de déviation est ancré dans le texte du chunk.
    assert first.deviation_id in first.text


# --- Construction du prompt -------------------------------------------------


def _hit(dev="DEV-2025-1001", src="DEV-2025-1001.md", score=0.9, text="contenu", excerpt="ex"):
    return Hit(text=text, source=src, deviation_id=dev, excerpt=excerpt, score=score)


def test_build_prompt_contains_question_and_context():
    prompt = build_prompt("Quelle cause racine ?", [_hit(text="Défaillance PID.")])
    assert "Quelle cause racine ?" in prompt
    assert "Défaillance PID." in prompt
    assert "DEV-2025-1001" in prompt


# --- Chaîne de réponse (retriever + LLM injectés) ---------------------------


def test_answer_fallback_when_no_hits():
    result = answer("question", retriever=lambda q, k: [], generate=lambda p, s: "NE DOIT PAS")
    assert result.context_found is False
    assert result.answer == INSUFFICIENT_CONTEXT_MESSAGE
    assert result.citations == []


def test_answer_fallback_when_below_relevance_threshold():
    low = [_hit(score=0.05)]
    called = False

    def _gen(prompt, system):
        nonlocal called
        called = True
        return "réponse"

    result = answer("q", retriever=lambda q, k: low, generate=_gen, min_relevance=0.25)
    assert result.context_found is False
    assert called is False  # le LLM n'est pas appelé si contexte insuffisant


def test_answer_with_relevant_hits_builds_citations():
    hits = [
        _hit(dev="DEV-2025-1001", excerpt="Dérive température.", score=0.8),
        _hit(dev="DEV-2025-1002", src="DEV-2025-1002.md", excerpt="Fuite air.", score=0.6),
    ]
    captured = {}

    def _gen(prompt, system):
        captured["prompt"] = prompt
        captured["system"] = system
        return "Réponse citant DEV-2025-1001."

    result = answer("q", retriever=lambda q, k: hits, generate=_gen, min_relevance=0.25)
    assert result.context_found is True
    assert result.answer == "Réponse citant DEV-2025-1001."
    assert isinstance(result.citations[0], Citation)
    ids = {c.deviation_id for c in result.citations}
    assert ids == {"DEV-2025-1001", "DEV-2025-1002"}
    assert captured["system"]  # un system prompt est bien transmis


def test_answer_dedups_citations_by_deviation():
    hits = [
        _hit(dev="DEV-2025-1001", excerpt="Section 1", score=0.9),
        _hit(dev="DEV-2025-1001", excerpt="Section 2", score=0.7),
    ]
    result = answer("q", retriever=lambda q, k: hits, generate=lambda p, s: "ok")
    assert len(result.citations) == 1
    assert result.citations[0].excerpt == "Section 1"  # meilleur extrait conservé


# --- Client Ollama : message clair si service injoignable -------------------


def test_ollama_client_reports_unreachable_service():
    from rag.llm import OllamaClient, OllamaError

    client = OllamaClient(host="http://127.0.0.1:1", model="llama3.2:3b")
    with pytest.raises(OllamaError) as exc:
        client.check_available()
    assert "injoignable" in str(exc.value).lower()


# --- Endpoint /ask (answerer injecté) ---------------------------------------


@pytest.fixture
def client() -> TestClient:
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_ask_endpoint_returns_answer_with_citations(client):
    def _fake_answerer(question: str) -> RagAnswer:
        return RagAnswer(
            answer="Cause racine : défaillance PID (DEV-2025-1001).",
            citations=[
                Citation(source="DEV-2025-1001.md", deviation_id="DEV-2025-1001", excerpt="…")
            ],
            context_found=True,
        )

    app.dependency_overrides[get_answerer] = lambda: _fake_answerer
    resp = client.post("/ask", json={"question": "Cause racine dérive température ?"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["context_found"] is True
    assert body["citations"][0]["deviation_id"] == "DEV-2025-1001"


def test_ask_endpoint_fallback_without_context(client):
    def _fake_answerer(question: str) -> RagAnswer:
        return RagAnswer(answer=INSUFFICIENT_CONTEXT_MESSAGE, citations=[], context_found=False)

    app.dependency_overrides[get_answerer] = lambda: _fake_answerer
    resp = client.post("/ask", json={"question": "Question hors sujet total ?"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["context_found"] is False
    assert body["citations"] == []


def test_ask_endpoint_validates_question_length(client):
    # `question` a min_length=3 -> 422 si trop courte.
    assert client.post("/ask", json={"question": "a"}).status_code == 422
