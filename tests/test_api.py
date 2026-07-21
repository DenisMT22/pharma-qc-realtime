"""Tests de l'API FastAPI (route /predict, /health, OpenAPI).

Les tests unitaires injectent un faux modèle léger via ``dependency_overrides``
pour ne dépendre ni de l'artefact entraîné ni de DuckDB — ils tournent donc en
CI sans étape d'entraînement préalable. Un test d'intégration (marqué) vérifie
en plus le vrai modèle lorsqu'il est présent.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from sklearn.ensemble import IsolationForest
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline

from api.main import app, get_model
from ml.registry import LoadedModel

FEATURES = [f"sensor_{i:03d}" for i in range(5)]


def _fake_model() -> LoadedModel:
    """Pipeline IsolationForest entraîné sur des données synthétiques."""
    rng = np.random.RandomState(0)
    X = pd.DataFrame(rng.randn(60, len(FEATURES)), columns=FEATURES)
    pipeline = Pipeline(
        [
            ("impute", SimpleImputer(strategy="median")),
            ("iforest", IsolationForest(random_state=0, contamination=0.1)),
        ]
    )
    pipeline.fit(X)
    return LoadedModel(
        pipeline=pipeline,
        feature_names=FEATURES,
        metadata={"model": "IsolationForest", "params": {"n_features_kept": len(FEATURES)}},
    )


@pytest.fixture
def client() -> TestClient:
    app.dependency_overrides[get_model] = _fake_model
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()


def test_openapi_exposes_predict():
    schema = TestClient(app).get("/openapi.json").json()
    assert "/predict" in schema["paths"]
    assert "/health" in schema["paths"]


def test_docs_available():
    assert TestClient(app).get("/docs").status_code == 200


def test_predict_returns_score(client):
    resp = client.post("/predict", json={"readings": {"sensor_000": 0.2, "sensor_001": -0.5}})
    assert resp.status_code == 200
    body = resp.json()
    assert isinstance(body["anomaly_score"], float)
    assert isinstance(body["is_anomaly"], bool)
    assert body["n_features_provided"] == 2
    assert body["model_version"] == "IsolationForest-nfeat5"


def test_predict_echoes_obs_id(client):
    resp = client.post("/predict", json={"readings": {"sensor_000": 1.0}, "obs_id": 42})
    assert resp.status_code == 200
    assert resp.json()["obs_id"] == 42


def test_predict_ignores_unknown_sensors(client):
    resp = client.post(
        "/predict",
        json={"readings": {"sensor_000": 1.0, "sensor_999": 3.0, "not_a_sensor": 1.0}},
    )
    assert resp.status_code == 200
    # Seul sensor_000 est un capteur connu du modèle.
    assert resp.json()["n_features_provided"] == 1


def test_predict_empty_readings_imputed(client):
    resp = client.post("/predict", json={"readings": {}})
    assert resp.status_code == 200
    assert resp.json()["n_features_provided"] == 0


def test_predict_flags_extreme_outlier(client):
    """Un vecteur très éloigné de la distribution d'entraînement est signalé."""
    resp = client.post(
        "/predict",
        json={"readings": {name: 50.0 for name in FEATURES}},
    )
    assert resp.status_code == 200
    assert resp.json()["is_anomaly"] is True


def test_predict_rejects_missing_readings(client):
    # `readings` est requis : corps vide -> 422 (validation Pydantic).
    assert client.post("/predict", json={}).status_code == 422


# --- Intégration : vrai modèle si l'artefact existe -------------------------


@pytest.mark.integration
def test_health_with_real_model():
    from ml.config import MODEL_PATH

    if not MODEL_PATH.exists():
        pytest.skip("Modèle non entraîné : lancer `make train`")
    resp = TestClient(app).get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["model_loaded"] is True
    assert body["status"] == "ok"
    assert body["model_version"]
