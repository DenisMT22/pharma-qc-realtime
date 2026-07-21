"""Chargement des features depuis le mart dbt (DuckDB)."""

from __future__ import annotations

from dataclasses import dataclass

import duckdb
import pandas as pd

from ml.config import DUCKDB_PATH, FEATURE_TABLE

META_COLS = ["obs_id", "measured_at", "measured_date", "hour_of_day", "day_of_week", "label"]
TARGET_COL = "is_fail"


@dataclass
class FeatureData:
    """Conteneur des features chargées."""

    X: pd.DataFrame  # signaux capteurs (peut contenir des NaN)
    y: pd.Series  # cible is_fail (0/1)
    meta: pd.DataFrame  # obs_id, measured_at, …
    feature_names: list[str]


def load_feature_frame(db_path=DUCKDB_PATH, table: str = FEATURE_TABLE) -> pd.DataFrame:
    """Lit la table de features complète depuis DuckDB."""
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        return con.execute(f"SELECT * FROM {table} ORDER BY obs_id").fetchdf()
    finally:
        con.close()


def load_features(db_path=DUCKDB_PATH, table: str = FEATURE_TABLE) -> FeatureData:
    """Charge et sépare features capteurs / cible / métadonnées."""
    df = load_feature_frame(db_path, table)
    sensor_cols = [c for c in df.columns if c.startswith("sensor_")]
    X = df[sensor_cols].copy()
    y = df[TARGET_COL].astype(int)
    meta = df[[c for c in META_COLS if c in df.columns]].copy()
    return FeatureData(X=X, y=y, meta=meta, feature_names=sensor_cols)
