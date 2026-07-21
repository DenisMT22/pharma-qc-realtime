"""Chargement du modèle entraîné et de ses métadonnées."""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache

import joblib
from sklearn.pipeline import Pipeline

from ml.config import METADATA_PATH, MODEL_PATH


@dataclass
class LoadedModel:
    pipeline: Pipeline
    feature_names: list[str]
    metadata: dict


class ModelNotTrainedError(RuntimeError):
    """Levé lorsque l'artefact modèle est absent."""


@lru_cache(maxsize=1)
def load_model() -> LoadedModel:
    """Charge le pipeline + métadonnées (mis en cache)."""
    if not MODEL_PATH.exists() or not METADATA_PATH.exists():
        raise ModelNotTrainedError(
            f"Modèle introuvable ({MODEL_PATH}). Lancer `make train` d'abord."
        )
    pipeline = joblib.load(MODEL_PATH)
    metadata = json.loads(METADATA_PATH.read_text(encoding="utf-8"))
    return LoadedModel(
        pipeline=pipeline,
        feature_names=metadata["feature_names"],
        metadata=metadata,
    )
