"""Lecture et découpage des fiches CAPA (markdown) en chunks indexables.

Chaque fiche possède un frontmatter YAML minimal (``deviation_id`` …) suivi de
sections ``## ``. On indexe une section par chunk : la granularité colle aux
citations attendues (un extrait = une section d'une déviation précise).

Volontairement sans dépendance externe (ni PyYAML ni LangChain) afin de rester
testable sans les paquets lourds du RAG.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

EXCERPT_MAX_CHARS = 280


@dataclass(frozen=True)
class CapaChunk:
    """Un fragment indexable issu d'une fiche CAPA."""

    text: str  # texte complet passé à l'embedding / au LLM
    source: str  # nom de fichier source (pour la citation)
    deviation_id: str  # identifiant de déviation
    section: str  # titre de la section d'origine
    excerpt: str  # extrait court affiché dans la citation


def parse_frontmatter(content: str) -> tuple[dict[str, str], str]:
    """Sépare le frontmatter (``--- … ---``) du corps. Parseur clé: valeur simple."""
    meta: dict[str, str] = {}
    lines = content.splitlines()
    if not lines or lines[0].strip() != "---":
        return meta, content
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            body = "\n".join(lines[i + 1 :]).lstrip("\n")
            return meta, body
        key, sep, value = lines[i].partition(":")
        if sep:
            meta[key.strip()] = value.strip()
    # Pas de délimiteur de fermeture : on renvoie le corps tel quel.
    return meta, content


def _split_sections(body: str) -> list[tuple[str, str]]:
    """Découpe le corps en (titre_section, contenu) sur les en-têtes ``## ``.

    Le contenu précédant la première section ``## `` (titre H1, préambule) est
    rattaché à une section « Résumé ».
    """
    sections: list[tuple[str, str]] = []
    current_title = "Résumé"
    current_lines: list[str] = []

    def flush() -> None:
        content = "\n".join(current_lines).strip()
        if content:
            sections.append((current_title, content))

    for line in body.splitlines():
        if line.startswith("## "):
            flush()
            current_title = line[3:].strip()
            current_lines = []
        else:
            current_lines.append(line)
    flush()
    return sections


def parse_capa_file(path: Path) -> list[CapaChunk]:
    """Parse une fiche CAPA en une liste de chunks (un par section)."""
    content = path.read_text(encoding="utf-8")
    meta, body = parse_frontmatter(content)
    deviation_id = meta.get("deviation_id", path.stem)

    chunks: list[CapaChunk] = []
    for title, section_body in _split_sections(body):
        # On préfixe l'identifiant pour ancrer chaque chunk à sa déviation.
        text = f"[{deviation_id}] {title}\n{section_body}"
        excerpt = section_body.replace("\n", " ").strip()
        if len(excerpt) > EXCERPT_MAX_CHARS:
            excerpt = excerpt[: EXCERPT_MAX_CHARS - 1].rstrip() + "…"
        chunks.append(
            CapaChunk(
                text=text,
                source=path.name,
                deviation_id=deviation_id,
                section=title,
                excerpt=excerpt,
            )
        )
    return chunks


def load_capa_chunks(capa_dir: Path) -> list[CapaChunk]:
    """Charge tous les chunks de toutes les fiches ``*.md`` du répertoire."""
    files = sorted(Path(capa_dir).glob("*.md"))
    chunks: list[CapaChunk] = []
    for path in files:
        chunks.extend(parse_capa_file(path))
    return chunks
