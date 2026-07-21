"""Configuration du module ML (détection d'anomalies)."""

from __future__ import annotations

import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DUCKDB_PATH = Path(
    os.getenv("DUCKDB_PATH", PROJECT_ROOT / "data" / "warehouse" / "pharma_qc.duckdb")
)
FEATURE_TABLE = "main_marts.fct_sensor_features"
SCORED_TABLE = "main_marts.anomaly_scores"

ARTIFACTS_DIR = PROJECT_ROOT / "ml" / "artifacts"
MODEL_PATH = ARTIFACTS_DIR / "iforest.joblib"
METADATA_PATH = ARTIFACTS_DIR / "model_metadata.json"

MLFLOW_TRACKING_URI = os.getenv("MLFLOW_TRACKING_URI", f"file:{PROJECT_ROOT / 'mlruns'}")
MLFLOW_EXPERIMENT = os.getenv("MLFLOW_EXPERIMENT", "pharma-qc-anomaly")

# Hyperparamètres IsolationForest.
CONTAMINATION = float(os.getenv("IFOREST_CONTAMINATION", "0.07"))
N_ESTIMATORS = int(os.getenv("IFOREST_N_ESTIMATORS", "300"))
MAX_FEATURES = float(os.getenv("IFOREST_MAX_FEATURES", "0.5"))
MAX_MISSING_RATE = float(os.getenv("MAX_MISSING_RATE", "0.4"))
RANDOM_SEED = int(os.getenv("RANDOM_SEED", "42"))
