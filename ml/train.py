"""Entraîne le détecteur d'anomalies (IsolationForest) et journalise dans MLflow.

Pipeline sklearn : filtrage des capteurs lacunaires → imputation médiane →
suppression variance nulle → mise à l'échelle robuste → IsolationForest.
Toutes les étapes de préparation sont encapsulées dans le pipeline pour éviter
toute fuite et garantir la reproductibilité au scoring.

Usage :
    python -m ml.train
"""

from __future__ import annotations

import json

import joblib
import mlflow
import mlflow.sklearn
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.feature_selection import VarianceThreshold
from sklearn.impute import SimpleImputer
from sklearn.metrics import (
    average_precision_score,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import RobustScaler

from ml.config import (
    ARTIFACTS_DIR,
    CONTAMINATION,
    MAX_FEATURES,
    MAX_MISSING_RATE,
    METADATA_PATH,
    MLFLOW_EXPERIMENT,
    MLFLOW_TRACKING_URI,
    MODEL_PATH,
    N_ESTIMATORS,
    RANDOM_SEED,
)
from ml.features import FeatureData, load_features
from ml.transformers import DropHighMissingColumns


def build_pipeline(
    contamination: float,
    n_estimators: int,
    seed: int,
    max_features: float = MAX_FEATURES,
    max_missing_rate: float = MAX_MISSING_RATE,
) -> Pipeline:
    """Construit le pipeline de détection d'anomalies.

    Étapes : filtrage des capteurs trop lacunaires → imputation médiane →
    suppression variance nulle → mise à l'échelle robuste → IsolationForest.
    """
    return Pipeline(
        steps=[
            ("drop_missing", DropHighMissingColumns(max_missing_rate=max_missing_rate)),
            ("impute", SimpleImputer(strategy="median")),
            ("variance", VarianceThreshold(threshold=0.0)),
            ("scale", RobustScaler()),
            (
                "iforest",
                IsolationForest(
                    n_estimators=n_estimators,
                    contamination=contamination,
                    max_features=max_features,
                    random_state=seed,
                    n_jobs=-1,
                ),
            ),
        ]
    )


def evaluate(pipeline: Pipeline, data: FeatureData) -> dict[str, float]:
    """Évalue le détecteur contre les labels SECOM (is_fail)."""
    y_true = data.y.to_numpy()
    # decision_function : élevé = normal ; on inverse pour un score d'anomalie.
    anomaly_score = -pipeline.decision_function(data.X)
    y_pred = (pipeline.predict(data.X) == -1).astype(int)
    return {
        "roc_auc": float(roc_auc_score(y_true, anomaly_score)),
        "average_precision": float(average_precision_score(y_true, anomaly_score)),
        "precision": float(precision_score(y_true, y_pred, zero_division=0)),
        "recall": float(recall_score(y_true, y_pred, zero_division=0)),
        "f1": float(f1_score(y_true, y_pred, zero_division=0)),
        "flagged_rate": float(np.mean(y_pred)),
    }


def train(
    contamination: float = CONTAMINATION,
    n_estimators: int = N_ESTIMATORS,
    seed: int = RANDOM_SEED,
) -> dict[str, float]:
    """Entraîne, évalue, journalise (MLflow) et sauvegarde le modèle."""
    data = load_features()
    print(
        f"Chargé : {data.X.shape[0]} obs × {data.X.shape[1]} capteurs "
        f"({int(data.y.sum())} non conformes)"
    )

    pipeline = build_pipeline(contamination, n_estimators, seed)
    pipeline.fit(data.X)  # non supervisé : y ignoré à l'entraînement
    metrics = evaluate(pipeline, data)

    n_kept = pipeline.named_steps["variance"].get_support().sum()
    params = {
        "contamination": contamination,
        "n_estimators": n_estimators,
        "random_state": seed,
        "n_features_in": data.X.shape[1],
        "n_features_kept": int(n_kept),
    }

    mlflow.set_tracking_uri(MLFLOW_TRACKING_URI)
    mlflow.set_experiment(MLFLOW_EXPERIMENT)
    with mlflow.start_run(run_name="isolation_forest"):
        mlflow.log_params(params)
        mlflow.log_metrics(metrics)
        mlflow.sklearn.log_model(pipeline, artifact_path="model")

    # Sauvegarde locale pour le scoring et l'API (sans dépendre du registry).
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipeline, MODEL_PATH)
    METADATA_PATH.write_text(
        json.dumps(
            {
                "feature_names": data.feature_names,
                "params": params,
                "metrics": metrics,
                "model": "IsolationForest",
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    print("Métriques (vs labels SECOM) :")
    for k, v in metrics.items():
        print(f"  {k:20s} {v:.4f}")
    print(f"Modèle sauvegardé : {MODEL_PATH}")
    return metrics


if __name__ == "__main__":
    train()
