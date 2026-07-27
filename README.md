# pharma-qc-realtime

[![CI](https://github.com/DenisMT22/pharma-qc-realtime/actions/workflows/ci.yml/badge.svg)](https://github.com/DenisMT22/pharma-qc-realtime/actions/workflows/ci.yml)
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
![Ollama](https://img.shields.io/badge/Ollama-local%20LLM-000000?logo=ollama&logoColor=white)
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
| RAG                | LangChain + ChromaDB + Ollama (LLM local)      |
| Embeddings         | sentence-transformers (local, hors-ligne)      |
| Conteneurs         | Docker + docker-compose                        |
| CI / CD            | GitHub Actions (ruff + pytest ; build → GHCR)  |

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
                                                          │
                                                    Ollama (LLM local)
```

Schéma détaillé : [`docs/architecture.md`](docs/architecture.md).

## RAG 100 % local (Ollama)

Le RAG (`/ask`) ne dépend d'**aucune API externe ni clé** : les embeddings
tournent en local (sentence-transformers) et la génération via **Ollama** sur la
machine hôte — utile pour la **confidentialité des données** (on-prem).

Prérequis (à installer une seule fois) :

```bash
# 1. Installer Ollama : https://ollama.com/download (macOS/Linux/Windows)
# 2. Télécharger le modèle par défaut (léger, adapté à un portable) :
ollama pull llama3.2:3b
# 3. Vérifier que le service tourne (démarré automatiquement, sinon) :
ollama serve
```

Le modèle est configurable via la variable `OLLAMA_MODEL` du `.env`
(défaut `llama3.2:3b`). L'API vérifie au démarrage d'une requête `/ask`
qu'Ollama est joignable et renvoie un message clair sinon (503).

## Démarrage rapide

```bash
make setup            # venv (python3.11) + requirements
cp .env.example .env  # aucune clé API requise (RAG 100 % local)
ollama pull llama3.2:3b  # LLM local pour /ask (voir section ci-dessus)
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

## Intégration & livraison continues (CI / CD)

Deux workflows GitHub Actions, aux rôles distincts :

| Workflow | Fichier | Déclencheur | Rôle |
| -------- | ------- | ----------- | ---- |
| **CI** | [`.github/workflows/ci.yml`](.github/workflows/ci.yml) | chaque `push` et chaque `pull_request` | Qualité : `ruff` (lint + format) puis `pytest`. Les tests nécessitant Airflow, Ollama, un modèle entraîné ou DuckDB se skippent proprement. |
| **CD** | [`.github/workflows/cd.yml`](.github/workflows/cd.yml) | `push` / merge vers `main` **uniquement** | Livraison : build des images Docker (`api` + `airflow`) et publication sur **GHCR** (`ghcr.io`), taguées par **SHA court** et **`latest`**. |

La **CD ne déploie pas** sur un cloud : l'application est **locale / on-prem**
(cf. RAG 100 % local). Elle se limite à publier des images versionnées et
réutilisables via `GITHUB_TOKEN` (`packages: write`).

Images publiées (owner en minuscules) :

```
ghcr.io/denismt22/pharma-qc-api:latest
ghcr.io/denismt22/pharma-qc-airflow:latest
```

## Résultats

Détecteur : IsolationForest (contamination 0,07 · 300 arbres · seed 42),
**442 / 590** capteurs retenus après filtrage. Jeu SECOM : 1 567 observations,
104 non conformes (**taux de base 6,64 %**).

| Métrique | Valeur |
| --- | --- |
| ROC AUC | 0,589 |
| Average precision | 0,120 |
| Rappel | **0,298** |
| Précision | 0,101 |
| F1 | 0,150 |
| Taux de signalement | **19,7 %** |
| Lift vs inspection aléatoire | **1,52×** |

### Réglage du seuil : sur-détecter, mais rester inspectable

En contrôle qualité, rater une non-conformité coûte plus cher qu'une fausse
alerte : le seuil de décision est donc **orienté rappel**. IsolationForest étant
non supervisé, il n'y a pas de pondération de classe — le seul levier est le
seuil appliqué au score d'anomalie, calibré via `TARGET_RECALL` et persisté dans
`model_metadata.json` (ajustable **sans ré-entraîner**).

| `TARGET_RECALL` | Rappel | Précision | Taux de signalement | Lift |
| --- | --- | --- | --- | --- |
| 0,20 | 0,202 | 0,115 | 11,6 % | 1,74 |
| **0,30 (retenu)** | **0,298** | **0,101** | **19,7 %** | **1,52** |
| 0,40 | 0,404 | 0,092 | 29,0 % | 1,39 |
| 0,60 | 0,596 | 0,082 | 48,3 % | 1,24 |
| 0,90 | 0,894 | 0,068 | 87,1 % | 1,03 |

**Compromis retenu.** Sur-détecter n'a de valeur que si la charge d'inspection
reste tenable : viser un rappel de 0,60 reviendrait à signaler **48 % des lots**,
ce qui n'est plus un tri. Le point retenu signale **19,7 % des lots pour 29,8 %
des non-conformités retrouvées**, soit **1,52× mieux que l'inspection
aléatoire**. Il domine par ailleurs un réglage à 15 % de signalement (précision
identique, rappel 0,231 → 0,298) : le rappel gagné ne coûte aucune précision.

**Limites assumées.** La précision reste entre 0,07 et 0,14 sur *toute* la plage
de seuils et le lift ne dépasse jamais 2,1 : le seuil déplace le curseur, il ne
crée pas d'information. SECOM est un jeu public réputé difficile (590 capteurs
bruités, forte asymétrie de classes). Le seuil est de plus **calibré sur le jeu
d'évaluation** (in-sample) : les chiffres sont des valeurs de caractérisation,
optimistes. Le détecteur est un **outil d'aide au tri**, pas un test libératoire
— cf. [`docs/validation.md`](docs/validation.md) §5.4.

## Validation GxP

Voir [`docs/validation.md`](docs/validation.md) : objectif, données, critères
d'acceptation, jeu de test figé, traçabilité.

## Données & licence

- **SECOM** : UCI Machine Learning Repository (données capteurs de production).
- **Corpus CAPA** : synthétique, à but pédagogique — ne reflète aucun produit réel.
- Code sous licence [MIT](LICENSE).
