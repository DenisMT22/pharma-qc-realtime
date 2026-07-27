"""Application FastAPI : service de scoring d'anomalies QC + RAG CAPA.

Expose :
    GET  /health   — état du service et version du modèle chargé
    POST /predict  — score d'anomalie pour un vecteur de capteurs
    POST /ask       — question déviations / CAPA, réponse locale avec citations

Le RAG est 100 % local (embeddings sentence-transformers + génération Ollama),
sans clé API ni service externe.

Démarrage local :
    uvicorn api.main:app --reload
    → documentation interactive : http://localhost:8000/docs
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np
import pandas as pd
from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse

from api.schemas import (
    AskRequest,
    AskResponse,
    Citation,
    HealthResponse,
    PredictRequest,
    PredictResponse,
)
from api.settings import get_settings
from ml.registry import LoadedModel, ModelNotTrainedError, load_model
from rag.chain import RagAnswer
from rag.chain import answer as rag_answer
from rag.llm import OllamaError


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


def get_answerer() -> Callable[[str], RagAnswer]:
    """Dépendance FastAPI : fournit la fonction de réponse RAG.

    Injectable dans les tests pour éviter toute dépendance à ChromaDB / Ollama.
    """
    return rag_answer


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

    @app.exception_handler(OllamaError)
    async def _ollama_error_handler(_: Request, exc: OllamaError):
        # Service de génération local indisponible : message actionnable.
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
        # Décision au seuil calibré sur le recall (métadonnées) ; repli sur le
        # seuil interne d'IsolationForest si aucun seuil n'est enregistré.
        threshold = model.metadata.get("threshold")
        if threshold is None:
            is_anomaly = bool(model.pipeline.predict(X)[0] == -1)
        else:
            is_anomaly = bool(anomaly_score >= threshold)

        return PredictResponse(
            obs_id=req.obs_id,
            anomaly_score=anomaly_score,
            is_anomaly=is_anomaly,
            n_features_provided=len(provided),
            model_version=model_version(model),
        )

    @app.post("/ask", response_model=AskResponse, tags=["rag"])
    def ask(
        req: AskRequest,
        answerer: Callable[[str], RagAnswer] = Depends(get_answerer),
    ) -> AskResponse:
        """Répond à une question déviations / CAPA avec citations obligatoires.

        Si aucun extrait pertinent n'est trouvé, renvoie le repli « contexte
        insuffisant » (``context_found=false``, sans citation). Retourne 503 si
        le service de génération local (Ollama) est indisponible.
        """
        result = answerer(req.question)
        return AskResponse(
            answer=result.answer,
            citations=[
                Citation(
                    source=c.source,
                    deviation_id=c.deviation_id,
                    excerpt=c.excerpt,
                )
                for c in result.citations
            ],
            context_found=result.context_found,
        )

    return app


app = create_app()


if __name__ == "__main__":  # pragma: no cover
    import uvicorn

    uvicorn.run("api.main:app", host="0.0.0.0", port=8000, reload=True)
