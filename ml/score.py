"""Scoring batch : calcule les scores d'anomalie et écrit la table résultats.

Usage :
    python -m ml.score
"""

from __future__ import annotations

import duckdb
import pandas as pd

from ml.config import DUCKDB_PATH, SCORED_TABLE
from ml.features import load_features
from ml.registry import load_model


def score_frame() -> pd.DataFrame:
    """Retourne un DataFrame obs_id / measured_at / score / flag / is_fail."""
    model = load_model()
    data = load_features()
    X = data.X[model.feature_names]  # aligne l'ordre des colonnes

    anomaly_score = -model.pipeline.decision_function(X)
    # Seuil calibré sur le recall (métadonnées) ; repli sur le seuil interne
    # d'IsolationForest si absent.
    threshold = model.metadata.get("threshold")
    if threshold is None:
        is_anomaly = (model.pipeline.predict(X) == -1).astype(int)
    else:
        is_anomaly = (anomaly_score >= threshold).astype(int)

    out = data.meta[["obs_id", "measured_at"]].copy()
    out["anomaly_score"] = anomaly_score
    out["is_anomaly"] = is_anomaly
    out["is_fail"] = data.y.to_numpy()
    return out


def score(db_path=DUCKDB_PATH, table: str = SCORED_TABLE) -> int:
    """Score et écrit la table `anomaly_scores`. Retourne le nb de lignes."""
    scored = score_frame()
    con = duckdb.connect(str(db_path))
    try:
        con.register("scored_df", scored)
        con.execute(f"CREATE OR REPLACE TABLE {table} AS SELECT * FROM scored_df")
        n = con.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
        flagged = con.execute(f"SELECT sum(is_anomaly) FROM {table}").fetchone()[0]
    finally:
        con.close()
    print(f"  ✓ {table}: {n:,} lignes, {int(flagged)} anomalies signalées")
    return n


if __name__ == "__main__":
    score()
