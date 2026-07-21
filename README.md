# pharma-qc-realtime

[![CI](https://github.com/<user>/pharma-qc-realtime/actions/workflows/ci.yml/badge.svg)](https://github.com/<user>/pharma-qc-realtime/actions/workflows/ci.yml)
[![Python 3.11](https://img.shields.io/badge/python-3.11-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Code style: Ruff](https://img.shields.io/badge/ruff-lint%20%2B%20format-D7FF64?logo=ruff&logoColor=black)](https://github.com/astral-sh/ruff)
[![Tests: pytest](https://img.shields.io/badge/tests-pytest-0A9EDC?logo=pytest&logoColor=white)](https://docs.pytest.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

![Airflow](https://img.shields.io/badge/Apache%20Airflow-017CEE?logo=apacheairflow&logoColor=white)
![dbt](https://img.shields.io/badge/dbt-FF694B?logo=dbt&logoColor=white)
![DuckDB](https://img.shields.io/badge/DuckDB-FFF000?logo=duckdb&logoColor=black)
![MLflow](https://img.shields.io/badge/MLflow-0194E2?logo=mlflow&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-F7931E?logo=scikitlearn&logoColor=white)
![Evidently](https://img.shields.io/badge/Evidently-ED0400)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![LangChain](https://img.shields.io/badge/LangChain-1C3C3C?logo=langchain&logoColor=white)
![ChromaDB](https://img.shields.io/badge/Chroma-FF6F61)
![LLM](https://img.shields.io/badge/LLM-API%20distante-D97757)
![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white)

> Détection d'anomalies QC en temps quasi-réel sur ligne pharmaceutique :
> pipeline orchestré, API de scoring, et assistant RAG déviations / CAPA.

Projet portfolio data/ML. Le dataset **SECOM** (UCI Machine Learning Repository)
sert de proxy réaliste de capteurs de ligne de production ; le corpus CAPA est
**synthétique** et à but pédagogique.

## Objectif

1. Ingérer des données capteurs (SECOM) et les transformer (dbt / DuckDB).
2. Entraîner un détecteur d'anomalies (IsolationForest) + suivi MLflow.
3. Orchestrer ingestion → transformation → scoring → drift (Airflow).
4. Servir les prédictions via une API FastAPI (`/predict`).
5. Répondre aux questions QC / CAPA via un RAG avec citations (`/ask`).

## Stack

| Domaine            | Outil                                          |
| ------------------ | ---------------------------------------------- |
| Langage            | Python 3.11                                    |
| Orchestration      | Apache Airflow                                 |
| Détection anomalie | scikit-learn (IsolationForest), Keras (opt.)   |
| Transformation     | dbt + DuckDB (compatible Snowflake)            |
| Tracking ML        | MLflow                                         |
| Drift              | Evidently                                      |
| API                | FastAPI + Pydantic                             |
| RAG                | LangChain + ChromaDB + LLM distant (API)       |
| Embeddings         | sentence-transformers (local, hors-ligne)      |
| Conteneurs         | Docker + docker-compose                        |
| CI                 | GitHub Actions (ruff + pytest)                 |

## Architecture

```
SECOM (UCI) ──► ingestion ──► DuckDB ──► dbt (staging → intermediate → marts)
                                                │
                          ┌─────────────────────┼──────────────────┐
                          ▼                     ▼                  ▼
                    ml/score (IForest)   Evidently (drift)      MLflow
                          │
                          ▼
                    FastAPI  /predict

Corpus CAPA (.md) ─► embeddings locaux ─► ChromaDB ─► LangChain ─► FastAPI /ask
```

Schéma détaillé : [`docs/architecture.md`](docs/architecture.md).

## Démarrage rapide

```bash
make setup            # venv (python3.11) + requirements
cp .env.example .env  # renseigner LLM_API_KEY
make ingest           # SECOM + corpus CAPA + DuckDB
make dbt              # transformations
make train            # entraînement + MLflow
make rag-index        # embeddings → ChromaDB
make test             # suite de tests
make up               # docker-compose (API + services)
```

## Endpoints

| Méthode | Route      | Description                                        |
| ------- | ---------- | -------------------------------------------------- |
| GET     | `/health`  | État du service                                    |
| POST    | `/predict` | Score d'anomalie pour un vecteur de capteurs       |
| POST    | `/ask`     | Question QC / CAPA, réponse avec citations         |

Documentation OpenAPI interactive : `http://localhost:8000/docs`.

## Résultats

_À compléter après entraînement : nombre de features retenues, contamination,
précision / rappel sur les labels SECOM, exemple de rapport de drift, latence
`/predict` et `/ask`._

## Validation GxP

Voir [`docs/validation.md`](docs/validation.md) : objectif, données, critères
d'acceptation, jeu de test figé, traçabilité.

## Données & licence

- **SECOM** : UCI Machine Learning Repository (données capteurs de production).
- **Corpus CAPA** : synthétique, à but pédagogique — ne reflète aucun produit réel.
- Code sous licence [MIT](LICENSE).
