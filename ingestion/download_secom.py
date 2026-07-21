"""Télécharge le dataset SECOM (UCI) de façon programmatique.

SECOM : 1567 observations, 590 signaux de capteurs de production, plus un
fichier de labels (-1 = conforme / 1 = non conforme) avec horodatage.

Usage :
    python -m ingestion.download_secom
"""

from __future__ import annotations

import ssl
import sys
import urllib.error
import urllib.request
from pathlib import Path

from ingestion.config import (
    RAW_DIR,
    SECOM_BASE_URLS,
    SECOM_DATA_FILE,
    SECOM_LABELS_FILE,
)

_FILES = {
    "secom.data": SECOM_DATA_FILE,
    "secom_labels.data": SECOM_LABELS_FILE,
}


def _ssl_context() -> ssl.SSLContext:
    """Contexte SSL basé sur le bundle CA de `certifi` si disponible.

    Contourne l'absence de certificats racine des builds Python.framework
    macOS (SSL: CERTIFICATE_VERIFY_FAILED).
    """
    try:
        import certifi

        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return ssl.create_default_context()


def _download_one(filename: str, dest: Path, timeout: int = 60) -> None:
    """Télécharge `filename` depuis le premier miroir UCI qui répond."""
    ctx = _ssl_context()
    last_err: Exception | None = None
    for base in SECOM_BASE_URLS:
        url = f"{base}/{filename}"
        try:
            with urllib.request.urlopen(url, timeout=timeout, context=ctx) as resp:
                data = resp.read()
            dest.write_bytes(data)
            print(f"  ✓ {filename} ← {url} ({len(data):,} octets)")
            return
        except (urllib.error.URLError, TimeoutError) as err:  # noqa: PERF203
            last_err = err
            print(f"  … échec {url} ({err})", file=sys.stderr)
    raise RuntimeError(f"Impossible de télécharger {filename}") from last_err


def download_secom(force: bool = False) -> None:
    """Télécharge les fichiers SECOM dans `data/raw/` (idempotent)."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    print("Téléchargement SECOM depuis UCI…")
    for filename, dest in _FILES.items():
        if dest.exists() and not force:
            print(f"  ✓ {filename} déjà présent ({dest.stat().st_size:,} octets) — ignoré")
            continue
        _download_one(filename, dest)
    print("Terminé.")


if __name__ == "__main__":
    download_secom(force="--force" in sys.argv)
