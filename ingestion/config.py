"""Chemins et constantes partagés par les scripts d'ingestion."""

from __future__ import annotations

import os
from pathlib import Path

# Racine du projet (dossier parent de `ingestion/`).
PROJECT_ROOT = Path(__file__).resolve().parent.parent

RAW_DIR = PROJECT_ROOT / "data" / "raw"
CAPA_DIR = Path(os.getenv("CAPA_DIR", PROJECT_ROOT / "data" / "capa"))
WAREHOUSE_DIR = PROJECT_ROOT / "data" / "warehouse"
DUCKDB_PATH = Path(os.getenv("DUCKDB_PATH", WAREHOUSE_DIR / "pharma_qc.duckdb"))

# Fichiers SECOM bruts.
SECOM_DATA_FILE = RAW_DIR / "secom.data"
SECOM_LABELS_FILE = RAW_DIR / "secom_labels.data"

# Sources UCI (miroir historique + miroir statique de secours).
SECOM_BASE_URLS = [
    "https://archive.ics.uci.edu/ml/machine-learning-databases/secom",
    "https://archive.ics.uci.edu/static/public/179",
]

RANDOM_SEED = int(os.getenv("RANDOM_SEED", "42"))
