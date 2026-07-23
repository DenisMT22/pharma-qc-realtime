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


def _extract_title(body: str) -> str:
    """Retourne le titre H1 (``# …``) de la fiche, ou une chaîne vide."""
    for line in body.splitlines():
        if line.startswith("# ") and not line.startswith("## "):
            return line[2:].strip()
    return ""


def _split_sections(body: str) -> list[tuple[str, str]]:
    """Découpe le corps en (titre_section, contenu) sur les en-têtes ``## ``.

    Les lignes de titre H1 (``# …``) sont ignorées : elles n'ont pas de valeur
    de contenu propre et pollueraient la recherche par des chunks « titre seul ».
    Le préambule éventuel (hors H1) est rattaché à une section « Contexte ».
    """
    sections: list[tuple[str, str]] = []
    current_title = "Contexte"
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
        elif line.startswith("# "):
            continue  # titre H1 : ignoré (repris via _extract_title)
        else:
            current_lines.append(line)
    flush()
    return sections


def parse_capa_file(path: Path) -> list[CapaChunk]:
    """Parse une fiche CAPA en une liste de chunks (un par section utile)."""
    content = path.read_text(encoding="utf-8")
    meta, body = parse_frontmatter(content)
    deviation_id = meta.get("deviation_id", path.stem)
    title = _extract_title(body)

    chunks: list[CapaChunk] = []
    for section, section_body in _split_sections(body):
        # Chaque chunk porte l'identifiant + le titre de la fiche (contexte pour
        # l'embedding) suivi du contenu réel de la section.
        header = f"[{deviation_id}] {title} — {section}".strip(" —")
        text = f"{header}\n{section_body}"
        excerpt = section_body.replace("\n", " ").strip()
        if len(excerpt) > EXCERPT_MAX_CHARS:
            excerpt = excerpt[: EXCERPT_MAX_CHARS - 1].rstrip() + "…"
        chunks.append(
            CapaChunk(
                text=text,
                source=path.name,
                deviation_id=deviation_id,
                section=section,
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
