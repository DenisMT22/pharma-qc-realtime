"""Autoencoder Keras (optionnel) pour la détection d'anomalies.

Alternative non supervisée à IsolationForest : on entraîne un autoencoder à
reconstruire les observations conformes ; l'erreur de reconstruction sert de
score d'anomalie. TensorFlow n'est pas installé par défaut (voir
requirements.txt) — ce module est donc facultatif et non bloquant.

Usage :
    pip install tensorflow==2.16.2
    python -m ml.autoencoder
"""

from __future__ import annotations

import numpy as np
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler

from ml.features import load_features


def _require_tensorflow():
    try:
        import tensorflow as tf  # noqa: F401

        return tf
    except ImportError as err:  # pragma: no cover - dépend de l'environnement
        raise ImportError(
            "TensorFlow requis pour l'autoencoder. " "Installer : pip install tensorflow==2.16.2"
        ) from err


def build_autoencoder(n_features: int, seed: int = 42):
    """Construit un autoencoder symétrique dense (goulot d'étranglement)."""
    tf = _require_tensorflow()
    tf.random.set_seed(seed)
    from tensorflow import keras
    from tensorflow.keras import layers

    inputs = keras.Input(shape=(n_features,))
    x = layers.Dense(128, activation="relu")(inputs)
    x = layers.Dense(32, activation="relu")(x)
    bottleneck = layers.Dense(8, activation="relu")(x)
    x = layers.Dense(32, activation="relu")(bottleneck)
    x = layers.Dense(128, activation="relu")(x)
    outputs = layers.Dense(n_features, activation="linear")(x)

    model = keras.Model(inputs, outputs, name="qc_autoencoder")
    model.compile(optimizer="adam", loss="mse")
    return model


def train_autoencoder(epochs: int = 20, seed: int = 42):
    """Entraîne l'autoencoder sur les observations conformes."""
    _require_tensorflow()
    data = load_features()

    imputer = SimpleImputer(strategy="median")
    scaler = StandardScaler()
    X = scaler.fit_transform(imputer.fit_transform(data.X))

    # Entraînement sur les seules observations conformes.
    X_ok = X[data.y.to_numpy() == 0]

    model = build_autoencoder(X.shape[1], seed=seed)
    model.fit(X_ok, X_ok, epochs=epochs, batch_size=32, validation_split=0.1, verbose=0)

    recon = model.predict(X, verbose=0)
    recon_error = np.mean((X - recon) ** 2, axis=1)
    print(f"Autoencoder entraîné. Erreur de reconstruction moyenne : {recon_error.mean():.4f}")
    return model, recon_error


if __name__ == "__main__":  # pragma: no cover
    train_autoencoder()
