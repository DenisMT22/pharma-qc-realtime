"""Application FastAPI : service de scoring d'anomalies QC.

Expose :
    GET  /health   — état du service et version du modèle chargé
    POST /predict  — score d'anomalie pour un vecteur de capteurs

La route ``/ask`` (RAG) sera ajoutée à l'étape 6.

Démarrage local :
    uvicorn api.main:app --reload
    → documentation interactive : http://localhost:8000/docs
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse

from api.schemas import HealthResponse, PredictRequest, PredictResponse
from api.settings import get_settings
from ml.registry import LoadedModel, ModelNotTrainedError, load_model


def model_version(model: LoadedModel) -> str:
    """Identifiant lisible et déterministe du modèle chargé."""
    params = model.metadata.get("params", {})
    name = model.metadata.get("model", "model")
    n_features = params.get("n_features_kept", len(model.feature_names))
    return f"{name}-nfeat{n_features}"


def get_model() -> LoadedModel:
    """Dépendance FastAPI : fournit le modèle entraîné.

    Isolée pour permettre son override dans les tests (injection d'un faux
    modèle léger), de sorte que la suite API ne dépende pas de l'artefact réel.
    """
    return load_model()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.api_title,
        version=settings.api_version,
        description=(
            "Détection d'anomalies QC en temps quasi-réel sur ligne "
            "pharmaceutique (dataset SECOM). Modèle : IsolationForest."
        ),
    )

    @app.exception_handler(ModelNotTrainedError)
    async def _model_not_trained_handler(_: Request, exc: ModelNotTrainedError):
        return JSONResponse(status_code=503, content={"detail": str(exc)})

    @app.get("/health", response_model=HealthResponse, tags=["service"])
    def health() -> HealthResponse:
        """État du service. ``model_loaded`` est faux si le modèle est absent."""
        try:
            model = load_model()
        except ModelNotTrainedError:
            return HealthResponse(status="degraded", model_loaded=False, model_version=None)
        return HealthResponse(status="ok", model_loaded=True, model_version=model_version(model))

    @app.post("/predict", response_model=PredictResponse, tags=["scoring"])
    def predict(req: PredictRequest, model: LoadedModel = Depends(get_model)) -> PredictResponse:
        """Score une observation. Les capteurs absents sont imputés par le modèle.

        Les clés inconnues (hors capteurs du modèle) sont ignorées ;
        ``n_features_provided`` ne compte que les capteurs valides fournis.
        """
        provided = {k: v for k, v in req.readings.items() if k in model.feature_names}
        row = {name: provided.get(name, np.nan) for name in model.feature_names}
        X = pd.DataFrame([row], columns=model.feature_names)

        anomaly_score = float(-model.pipeline.decision_function(X)[0])
        is_anomaly = bool(model.pipeline.predict(X)[0] == -1)

        return PredictResponse(
            obs_id=req.obs_id,
            anomaly_score=anomaly_score,
            is_anomaly=is_anomaly,
            n_features_provided=len(provided),
            model_version=model_version(model),
        )

    return app


app = create_app()


if __name__ == "__main__":  # pragma: no cover
    import uvicorn

    uvicorn.run("api.main:app", host="0.0.0.0", port=8000, reload=True)
