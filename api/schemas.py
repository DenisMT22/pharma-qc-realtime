"""Schémas Pydantic (entrées / sorties) exposés dans l'OpenAPI."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class HealthResponse(BaseModel):
    # Les champs `model_*` sont volontaires ; on lève la protection Pydantic.
    model_config = ConfigDict(protected_namespaces=())

    status: str = Field(examples=["ok"])
    model_loaded: bool
    model_version: str | None = None


class PredictRequest(BaseModel):
    """Vecteur de capteurs pour une observation.

    Les clés absentes sont traitées comme manquantes (imputées par le modèle),
    ce qui reflète le comportement réel d'une ligne où certains capteurs
    peuvent ne pas remonter de valeur.
    """

    readings: dict[str, float] = Field(
        description="Mapping nom_de_capteur -> valeur (ex. {'sensor_000': 3030.1}).",
        examples=[{"sensor_000": 3030.1, "sensor_001": 2560.0, "sensor_002": 2187.7}],
    )
    obs_id: int | None = Field(default=None, description="Identifiant optionnel de l'observation.")


class PredictResponse(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    obs_id: int | None = None
    anomaly_score: float = Field(description="Score d'anomalie (élevé = plus anormal).")
    is_anomaly: bool = Field(description="Vrai si l'observation est signalée comme anomalie.")
    n_features_provided: int = Field(description="Nombre de capteurs renseignés dans la requête.")
    model_version: str


class AskRequest(BaseModel):
    question: str = Field(
        min_length=3,
        description="Question sur les déviations qualité ou les CAPA.",
        examples=["Quelle est la cause racine des dérives de température au pelliculage ?"],
    )


class Citation(BaseModel):
    source: str = Field(description="Fiche CAPA source (nom de fichier).")
    deviation_id: str | None = None
    excerpt: str = Field(description="Extrait du passage cité.")


class AskResponse(BaseModel):
    answer: str
    citations: list[Citation]
    context_found: bool = Field(
        description="Faux si le garde-fou a renvoyé 'contexte insuffisant'."
    )
