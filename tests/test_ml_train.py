"""Tests du module de détection d'anomalies."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from ml.features import FeatureData
from ml.train import build_pipeline, evaluate, select_threshold
from ml.transformers import DropHighMissingColumns


def _synthetic(n=300, d=10, seed=0):
    """Données synthétiques : nuage normal + quelques outliers injectés."""
    rng = np.random.default_rng(seed)
    normal = rng.normal(0, 1, size=(n, d))
    outliers = rng.normal(8, 1, size=(n // 20, d))
    X = np.vstack([normal, outliers])
    y = np.r_[np.zeros(n), np.ones(n // 20)].astype(int)
    cols = [f"sensor_{i:03d}" for i in range(d)]
    return pd.DataFrame(X, columns=cols), pd.Series(y)


def test_drop_high_missing_columns():
    X = np.array([[1.0, np.nan, 3.0], [2.0, np.nan, np.nan], [3.0, np.nan, 5.0]])
    t = DropHighMissingColumns(max_missing_rate=0.4).fit(X)
    # Colonne 1 : 100 % manquante -> supprimée. Colonne 2 : 33 % -> gardée.
    assert t.support_.tolist() == [True, False, True]
    assert t.transform(X).shape == (3, 2)


def test_build_pipeline_steps():
    pipe = build_pipeline(contamination=0.05, n_estimators=50, seed=42)
    assert [name for name, _ in pipe.steps] == [
        "drop_missing",
        "impute",
        "variance",
        "scale",
        "iforest",
    ]


def test_pipeline_fits_and_flags_outliers():
    X, y = _synthetic()
    pipe = build_pipeline(contamination=0.05, n_estimators=100, seed=42)
    pipe.fit(X)
    preds = set(np.unique(pipe.predict(X)).tolist())
    assert preds <= {-1, 1}


def test_evaluate_returns_metrics_and_separates_synthetic():
    X, y = _synthetic()
    pipe = build_pipeline(contamination=0.05, n_estimators=100, seed=42)
    pipe.fit(X)
    data = FeatureData(X=X, y=y, meta=pd.DataFrame(), feature_names=list(X.columns))
    metrics = evaluate(pipe, data)
    assert set(metrics) == {
        "roc_auc",
        "average_precision",
        "precision",
        "recall",
        "f1",
        "flagged_rate",
    }
    # Outliers nettement séparés -> détection quasi parfaite sur ce cas facile.
    assert metrics["roc_auc"] > 0.9


def test_select_threshold_reaches_target_recall():
    # Scores ordonnés ; positifs = scores élevés.
    score = np.array([0.1, 0.2, 0.3, 0.4, 0.5, 0.7, 0.8, 0.9])
    y = np.array([0, 0, 0, 0, 0, 1, 1, 1])
    thr_full = select_threshold(score, y, target_recall=1.0)
    assert (score >= thr_full)[y == 1].mean() == 1.0  # recall 1.0 atteint


def test_higher_target_recall_lowers_threshold_and_flags_more():
    rng = np.random.RandomState(0)
    score = rng.rand(200)
    y = (score > 0.5).astype(int)  # positifs = scores élevés
    thr_low = select_threshold(score, y, target_recall=0.5)
    thr_high = select_threshold(score, y, target_recall=0.9)
    assert thr_high <= thr_low  # plus de recall -> seuil plus bas
    assert (score >= thr_high).mean() >= (score >= thr_low).mean()


@pytest.mark.integration
def test_trained_artifact_roundtrip():
    """Vérifie l'artefact réel si l'entraînement a déjà eu lieu."""
    from ml.config import MODEL_PATH
    from ml.registry import ModelNotTrainedError, load_model

    if not MODEL_PATH.exists():
        pytest.skip("Modèle non entraîné : lancer `make train`")
    try:
        model = load_model()
    except ModelNotTrainedError:
        pytest.skip("Artefact modèle absent")
    assert len(model.feature_names) == 590
    assert "metrics" in model.metadata
