# Architecture — pharma-qc-realtime

Détection d'anomalies QC en temps quasi-réel (proxy SECOM) + assistant RAG
déviations / CAPA **100 % local**, pipeline orchestré et conteneurisé.

## Pipeline de données et de service

```mermaid
flowchart TD
    %% ---------- Sources ----------
    subgraph SRC["Sources"]
        SECOM["SECOM - UCI<br/>590 capteurs + labels"]
        CAPADOC["Corpus CAPA<br/>synthetique - markdown"]
    end

    %% ---------- Ingestion ----------
    subgraph ING["Ingestion - Python"]
        DL["download_secom"]
        GEN["generate_capa_corpus"]
        LOAD["load_to_duckdb"]
    end

    %% ---------- Entrepot / dbt ----------
    subgraph WH["Transformation - dbt + DuckDB"]
        RAW["schema raw<br/>secom_sensors / secom_labels"]
        MART["mart<br/>fct_sensor_features"]
    end

    %% ---------- ML ----------
    subgraph MLBLK["Detection d'anomalies - scikit-learn"]
        TRAIN["train - IsolationForest"]
        ART["artefacts<br/>iforest.joblib + metadata"]
        MLF["MLflow<br/>suivi d'experiences"]
        SCORE["score - table anomalies"]
        DRIFT["drift - Evidently"]
    end

    %% ---------- RAG ----------
    subgraph RAGBLK["RAG local - deviations / CAPA"]
        EMB["embeddings<br/>all-MiniLM-L6-v2"]
        CHROMA["ChromaDB<br/>index vectoriel"]
        OLLAMA["Ollama - llama3.2:3b<br/>generation locale"]
    end

    %% ---------- API ----------
    subgraph APIBLK["API - FastAPI"]
        HEALTH["GET /health"]
        PREDICT["POST /predict"]
        ASK["POST /ask"]
    end

    %% ---------- Flux principal ----------
    SECOM --> DL --> LOAD
    CAPADOC --> GEN
    LOAD --> RAW --> MART
    MART --> TRAIN --> ART
    TRAIN --> MLF
    MART --> SCORE
    ART --> SCORE
    MART --> DRIFT
    ART --> PREDICT
    GEN --> EMB --> CHROMA
    ASK -->|"1 - recherche"| CHROMA
    CHROMA -->|"2 - contexte cite"| ASK
    ASK -->|"3 - prompt"| OLLAMA
    OLLAMA -->|"4 - reponse"| ASK

    %% ---------- Orchestration ----------
    AIRFLOW["DAG Airflow<br/>pharma_qc_pipeline"]
    AIRFLOW -.->|"orchestre"| DL
    AIRFLOW -.->|"orchestre"| GEN
    AIRFLOW -.->|"orchestre"| LOAD
    AIRFLOW -.->|"orchestre"| MART
    AIRFLOW -.->|"orchestre"| TRAIN
    AIRFLOW -.->|"orchestre"| SCORE
    AIRFLOW -.->|"orchestre"| DRIFT
```

## Conteneurisation et chaîne CI/CD

```mermaid
flowchart LR
    DEV["Developpeur<br/>git push"] --> GH["GitHub"]
    GH -->|"push + PR"| CI["CI - GitHub Actions<br/>ruff + pytest"]
    GH -->|"push main"| CD["CD - GitHub Actions<br/>docker build"]
    CD --> GHCR["GHCR<br/>images taguees SHA + latest"]
    GHCR --> COMPOSE["docker compose<br/>service api + service airflow"]
    HOST["Hote - Ollama<br/>llama3.2:3b"] -.->|"host.docker.internal:11434"| COMPOSE
```

## Légende des composants

| Composant | Rôle (une ligne) | Techno |
| --- | --- | --- |
| **Ingestion** | Télécharge SECOM, génère le corpus CAPA, charge les tables brutes | Python |
| **DuckDB** | Entrepôt analytique local (schéma `raw` puis marts) | DuckDB |
| **dbt** | Transformations SQL versionnées et testées (`staging → intermediate → marts`) | dbt-duckdb |
| **IsolationForest** | Détecteur d'anomalies **non supervisé** sur les signaux capteurs | scikit-learn |
| **MLflow** | Suivi des expériences : paramètres, métriques, artefacts | MLflow |
| **Evidently** | Rapport de dérive des données (data drift) entre fenêtres | Evidently |
| **Airflow** | Orchestration du DAG `pharma_qc_pipeline` (ingest → dbt → ML → drift) | Apache Airflow |
| **FastAPI** | API REST : `/health`, `/predict` (scoring), `/ask` (RAG) | FastAPI + Pydantic |
| **Embeddings** | Vectorisation **locale, hors-ligne** des fiches CAPA | sentence-transformers (all-MiniLM-L6-v2) |
| **ChromaDB** | Base vectorielle : recherche des passages CAPA pertinents | ChromaDB |
| **Ollama** | Génération de la réponse `/ask` **en local / on-prem** (aucune API externe) | Ollama · llama3.2:3b |
| **Docker / compose** | Conteneurisation reproductible (API + Airflow) | Docker |
| **CI** | Qualité à chaque push/PR : lint + tests | GitHub Actions |
| **CD** | Build + publication des images versionnées sur `main` | GitHub Actions |
| **GHCR** | Registre d'images (tags SHA court + `latest`) | GitHub Container Registry |

> **Note confidentialité.** Le chemin `/ask` (embeddings + génération) ne fait
> **aucun appel réseau externe** : les fiches CAPA ne quittent jamais la machine.
> Ollama tourne sur l'**hôte** ; les conteneurs l'atteignent via
> `host.docker.internal:11434` (variable `OLLAMA_BASE_URL`).

## Correspondance local → cloud (transposabilité)

L'architecture est volontairement « cloud-ready » : chaque brique locale a un
équivalent managé, sans changement du code métier.

| Brique locale | Équivalent cloud (ex. AWS) | Alternatives |
| --- | --- | --- |
| **Airflow** (docker compose) | **Amazon MWAA** (Managed Workflows for Apache Airflow) | Cloud Composer (GCP), Astronomer |
| **DuckDB** | **Snowflake** | BigQuery, Amazon Redshift |
| **Volumes nommés** (data, index, artefacts) | **Amazon S3** (data lake / artefacts) | GCS, Azure Blob |
| **MLflow (fichier local)** | **MLflow Tracking Server + artefacts S3** | Amazon SageMaker, Vertex AI |
| **ChromaDB (local)** | **Service vectoriel managé** (OpenSearch, `pgvector` sur RDS) | Pinecone, Weaviate |
| **Ollama (LLM local)** | **Endpoint LLM** — auto-hébergé (EKS/GPU) pour rester on-prem, ou Amazon Bedrock | vLLM, TGI |
| **Images (GHCR)** | **Amazon ECR** | Google Artifact Registry |
| **API (docker compose)** | **Amazon ECS / Fargate** | EKS, Cloud Run |

> Le choix **on-prem** (DuckDB + Ollama) est adapté à des données QC sensibles ;
> la migration vers le cloud se fait **brique par brique** selon les contraintes
> de confidentialité et d'échelle.

---

Voir aussi : [protocole de validation GxP](validation.md) · [README](../README.md).
