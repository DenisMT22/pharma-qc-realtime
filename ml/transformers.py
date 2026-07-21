"""Transformers sklearn personnalisés pour le pipeline d'anomalies."""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin


class DropHighMissingColumns(BaseEstimator, TransformerMixin):
    """Supprime les colonnes dont le taux de valeurs manquantes dépasse un seuil.

    Nettoyage de qualité de données, sans utiliser la cible (aucune fuite).
    Le masque de colonnes est appris à `fit` puis appliqué tel quel à
    `transform`, garantissant la cohérence entraînement / scoring / API.
    """

    def __init__(self, max_missing_rate: float = 0.4):
        self.max_missing_rate = max_missing_rate

    def fit(self, X, y=None):
        arr = self._to_array(X)
        missing_rate = np.isnan(arr).mean(axis=0)
        self.support_ = missing_rate <= self.max_missing_rate
        self.n_features_in_ = arr.shape[1]
        return self

    def transform(self, X):
        arr = self._to_array(X)
        return arr[:, self.support_]

    @staticmethod
    def _to_array(X) -> np.ndarray:
        if isinstance(X, pd.DataFrame):
            return X.to_numpy(dtype=float)
        return np.asarray(X, dtype=float)
