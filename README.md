# pharma-qc-realtime

[![CI](https://github.com/DenisMT22/pharma-qc-realtime/actions/workflows/ci.yml/badge.svg)](https://github.com/DenisMT22/pharma-qc-realtime/actions/workflows/ci.yml)
[![CD](https://github.com/DenisMT22/pharma-qc-realtime/actions/workflows/cd.yml/badge.svg)](https://github.com/DenisMT22/pharma-qc-realtime/actions/workflows/cd.yml)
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
> pipeline orchestré, API de scoring, et assistant RAG déviations / CAPA —
> **100 % local, sans aucune API externe**.

## Démo

**[Voir la démo vidéo (≈4 min)](https://drive.google.com/file/d/18Jp3g3mh3HYkp0DrH1lwHhQCw6uqiG5C/view?usp=sharing)**

— pipeline orchestré par Airflow, API de détection d'anomalies QC (`/predict`), assistant RAG réglementaire local et sourcé (`/ask`), monitoring de dérive Evidently, et CI/CD.

## Ce que ce projet démontre

Ce dépôt est une **plateforme MLOps de bout en bout**, pas une compétition de
modélisation. L'objet du travail est la chaîne complète — ingestion,
transformation versionnée, entraînement traçable, orchestration, service,
monitoring de dérive, conteneurisation, CI/CD, documentation de validation —
et la capacité à la reproduire d'une commande.

| Axe | Ce qui est mis en œuvre |
| --- | --- |
| **Confidentialité (on-prem)** | RAG **100 % local** : embeddings `sentence-transformers` et génération **Ollama** sur l'hôte. Aucune clé d'API, aucun appel réseau externe, aucune donnée qui sort de la machine. |
| **Reproductibilité** | Stack **containerisée** (`docker compose`), dépendances épinglées, graine fixe, transformations dbt versionnées, artefacts et métriques tracés dans MLflow. |
| **Qualité pharma (GxP)** | Protocole de validation **IQ / OQ / PQ** en langage auditeur, critères d'acceptation mesurables, jeu de test figé, traçabilité — [`docs/validation.md`](docs/validation.md). |
| **CI / CD** | GitHub Actions : `ruff` + `pytest` sur chaque push ; build et publication des images sur **GHCR** sur `main`. |
| **Modèle sous surveillance** | Le détecteur est **volontairement secondaire** et **monitoré** : rapport de dérive **Evidently** intégré au DAG, seuil de décision explicite et réglable sans ré-entraînement. |

> **Aucune donnée sensible.** Le jeu **SECOM** est un dataset **public** (UCI
> Machine Learning Repository) servant de proxy de capteurs de ligne ; le corpus
> de déviations / CAPA est **entièrement synthétique** et généré de façon
> déterministe. Aucune donnée patient, produit ou industrielle réelle n'est
> présente dans ce dépôt.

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

Schémas détaillés (Mermaid) et correspondance local → cloud :
[`docs/architecture.md`](docs/architecture.md).

## Démarrage rapide

### Prérequis

- **Python 3.11** et **make** (parcours local), ou **Docker Desktop** (parcours conteneurisé).
- **Ollama** sur la machine hôte — requis pour `/ask` uniquement.

```bash
# Installer Ollama : https://ollama.com/download (macOS / Linux / Windows)
ollama pull llama3.2:3b   # LLM local, léger, adapté à un portable
ollama serve              # démarré automatiquement en général
```

Ollama tourne **sur l'hôte**, pas dans un conteneur : les services y accèdent via
`http://host.docker.internal:11434`. Le modèle est configurable par `OLLAMA_MODEL`
dans le `.env` (défaut `llama3.2:3b`).

### Parcours local

```bash
make setup            # venv (python3.11) + requirements
cp .env.example .env  # aucune clé API requise (RAG 100 % local)
make ingest           # SECOM + corpus CAPA + DuckDB
make dbt              # transformations
make train            # entraînement + calibrage du seuil + MLflow
make rag-index        # embeddings → ChromaDB
make test             # suite de tests
```

Autres cibles : `make score` (table d'anomalies), `make drift` (rapport
Evidently), `make lint` (ruff), `make clean` (artefacts régénérables).
`make help` liste tout.

### Parcours conteneurisé

```bash
make up               # docker compose up --build (API + Airflow)
```

Les volumes sont **nommés** (pas de bind-mount) — voir la note dans
[`docker-compose.yml`](docker-compose.yml). Peupler les données du conteneur :

```bash
docker compose cp ml/artifacts/. api:/app/ml/artifacts/     # modèle pour /predict
docker compose exec api python -m ingestion.generate_capa_corpus
docker compose exec api python -m rag.ingest                # index pour /ask
```

Le conteneur API tourne en **utilisateur non privilégié** (`appuser`, UID 10001).
Si vous avez lancé la stack **avant** ce durcissement, les volumes nommés
existants appartiennent à `root` et l'API ne pourra plus y écrire. Une seule
commande suffit à les migrer (aucune donnée perdue) :

```bash
docker compose down
docker run --rm -u 0 \
  -v pharma-qc-realtime_rag_index:/v/rag_index \
  -v pharma-qc-realtime_hf_cache:/v/hf_cache \
  -v pharma-qc-realtime_capa_corpus:/v/capa_corpus \
  -v pharma-qc-realtime_model_artifacts:/v/model_artifacts \
  alpine chown -R 10001:10001 /v/rag_index /v/hf_cache /v/capa_corpus /v/model_artifacts
```

Alternative radicale : `docker compose down -v` puis tout régénérer (l'index RAG
et le cache d'embeddings sont reconstructibles).

### URLs

| Service | URL |
| --- | --- |
| API — documentation OpenAPI | <http://localhost:8000/docs> |
| API — état du service | <http://localhost:8000/health> |
| Airflow (UI) | <http://localhost:8081> |
| MLflow (`mlflow ui`, local) | <http://localhost:5000> |

> Airflow est exposé sur **8081** et non 8080, ce port étant souvent déjà pris.

## Endpoints

| Méthode | Route      | Description                                        |
| ------- | ---------- | -------------------------------------------------- |
| GET     | `/health`  | État du service                                    |
| POST    | `/predict` | Score d'anomalie pour un vecteur de capteurs       |
| POST    | `/ask`     | Question QC / CAPA, réponse avec citations         |

### Exemple `/ask` — réponse sourcée

```bash
curl -s localhost:8000/ask -H 'content-type: application/json' \
  -d '{"question":"Quelle est la cause racine des dérives de température au pelliculage ?"}'
```

```jsonc
{
  "answer": "Les dérives de température au pelliculage ont pour cause racine une
             défaillance du régulateur PID de la sonde d'air entrant …",
  "citations": [
    { "source": "DEV-2025-1001.md", "deviation_id": "DEV-2025-1001",
      "excerpt": "Analyse de cause racine : dérive du régulateur PID …" },
    { "source": "DEV-2025-1009.md", "deviation_id": "DEV-2025-1009", "excerpt": "…" },
    { "source": "DEV-2025-1017.md", "deviation_id": "DEV-2025-1017", "excerpt": "…" }
  ],
  "context_found": true
}
```

Extrait d'une **exécution réelle** (Ollama `llama3.2:3b` local) — cas de
non-régression figé dans [`docs/validation.md`](docs/validation.md) §6. Les
citations sont déterministes ; la formulation de `answer` varie d'une exécution
à l'autre, la génération étant assurée par un LLM.

**Garde-fou** : sur une question hors-sujet, l'API répond « contexte
insuffisant » avec `context_found: false` et **aucune citation**, plutôt que
d'inventer. Une citation n'est jamais produite sans passage source.

## RAG 100 % local (confidentialité)

Le RAG (`/ask`) ne dépend d'**aucune API externe ni clé** : les embeddings
tournent en local (`sentence-transformers`, modèle `all-MiniLM-L6-v2`) et la
génération via **Ollama** sur la machine hôte. C'est un choix **on-prem
délibéré** : dans un contexte pharmaceutique, les déviations et CAPA sont des
données réglementées qui ne doivent pas transiter par un service tiers.

Corpus indexé : **18 fiches de déviation → 126 chunks**, régénérables à
l'identique (graine fixe). L'API vérifie qu'Ollama est joignable avant de
répondre et renvoie un `503` explicite sinon.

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

Suite de tests : **39 réussis, 1 ignoré** (Airflow, hors conteneur), 0 échec.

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
optimistes, pas une estimation de performance sur données nouvelles.

**Position assumée.** La performance de ce détecteur n'est **pas** l'argument de
ce projet. C'est un composant **remplaçable** — modèle supervisé, autoencodeur,
gradient boosting — branché derrière une interface stable (`ml/train.py` →
artefact + métadonnées → `ml/score.py` et `/predict`). Ce qui est démontré ici,
c'est la **plateforme** qui permet de le remplacer sans rien casser : entraîner,
tracer, versionner, servir, **surveiller la dérive** et documenter. Le détecteur
est un **outil d'aide au tri**, pas un test libératoire — cf.
[`docs/validation.md`](docs/validation.md) §5.4.

### Monitoring de dérive

Un rapport **Evidently** ([`ml/drift_report.py`](ml/drift_report.py), tâche du
DAG Airflow, sortie dans [`reports/`](reports/)) compare la distribution
courante des capteurs à la référence d'entraînement. C'est le filet de sécurité
qui rend le modèle exploitable malgré ses performances modestes : une dérive des
entrées est détectée **indépendamment** de la qualité du détecteur.

```bash
make drift    # génère le rapport HTML
```

## Pistes d'amélioration

Limites connues, **identifiées et assumées** plutôt que passées sous silence.
Aucune n'est bloquante pour le périmètre déclaré ; toutes relèvent de la gestion
des changements ([`docs/validation.md`](docs/validation.md) §9).

| Piste | Pourquoi | État |
| --- | --- | --- |
| **Calibrage du seuil in-sample** | Le seuil est calibré sur le jeu qui sert aussi à rapporter les métriques : rappel et précision sont **optimistes**, ce sont des valeurs de caractérisation. | Documenté (§5.4 de la validation), non corrigé |
| **Séparation calibrage / évaluation** | Un jeu de calibrage **disjoint** donnerait une estimation honnête de la performance sur données nouvelles. C'est le correctif direct du point précédent. | À faire |
| **Détecteur plus performant** | ROC AUC 0,589 sur SECOM : le modèle est le maillon faible, pas la plateforme. Un modèle supervisé, un autoencodeur ou du gradient boosting se branche derrière la même interface (`ml/train.py` → artefact + métadonnées → `ml/score.py` et `/predict`). | À faire, sans impact structurel |
| **Tests dédiés `ml/score.py` et `ml/drift_report.py`** | Ces deux modules n'ont pas de test propre ; ils sont exercés indirectement via le DAG et les artefacts. | À faire |
| **Montée de version des dépendances** | Les pins garantissent la reproductibilité mais accumulent des CVE connues (cf. [Sécurité](#sécurité)). Les correctifs imposent des sauts majeurs. | Chantier distinct |

## Validation GxP

Voir [`docs/validation.md`](docs/validation.md) : périmètre et classification
GAMP 5, versions figées, analyse de risque, qualifications **IQ / OQ / PQ** avec
critères d'acceptation mesurables, justification du point de fonctionnement
(§5.4), jeu de test figé, traçabilité et gestion des changements.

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

## Structure du projet

```
pharma-qc-realtime/
├── ingestion/        # téléchargement SECOM, corpus CAPA synthétique, chargement DuckDB
├── dbt/              # transformations versionnées (staging → intermediate → marts)
├── ml/               # features, entraînement + calibrage du seuil, scoring, drift
│   └── artifacts/    # modèle sérialisé + model_metadata.json (params, métriques, seuil)
├── rag/              # découpage, embeddings locaux, index ChromaDB, chaîne de réponse
│   └── vectorstore/  # index ChromaDB (régénérable)
├── api/              # FastAPI : /health, /predict, /ask (schemas, settings)
├── dags/             # DAG Airflow : ingestion → dbt → scoring → drift
├── docker/           # Dockerfile Airflow (l'API utilise ./Dockerfile)
├── docs/             # architecture.md (Mermaid, local→cloud) + validation.md (GxP)
├── tests/            # pytest + fixtures locales (aucun test ne télécharge)
├── reports/          # rapports de dérive Evidently
└── data/             # raw/ · capa/ · warehouse/ (DuckDB) — régénérables
```

## Correspondance local → cloud

L'architecture est volontairement « cloud-ready » : chaque brique locale a un
équivalent managé, la migration se faisant brique par brique.

| Brique locale | Équivalent cloud (ex. AWS) | Alternatives |
| --- | --- | --- |
| **Airflow** (docker compose) | **Amazon MWAA** | Cloud Composer (GCP), Astronomer |
| **DuckDB** | **Snowflake** | BigQuery, Amazon Redshift |
| **MLflow** (fichier local) | **MLflow Tracking Server** + artefacts S3 | SageMaker, Vertex AI |
| **ChromaDB** (local) | **OpenSearch** / `pgvector` sur RDS | Pinecone, Weaviate |
| **Ollama** (LLM local) | Endpoint auto-hébergé (EKS/GPU) pour **rester on-prem**, ou Bedrock | vLLM, TGI |
| **Images GHCR** | **Amazon ECR** | Google Artifact Registry |

Détail et schémas : [`docs/architecture.md`](docs/architecture.md).

## Sécurité

Posture assumée : **application locale / on-prem de démonstration**, sans
authentification ni TLS. Elle n'est pas destinée à être exposée sur un réseau.

- **Aucun secret dans le dépôt ni dans l'historique Git** : pas de clé d'API
  (le RAG est local), `.env` ignoré et jamais committé, `.env.example` ne
  contient que de la configuration non sensible.
- **Aucun identifiant en dur** : Airflow tourne en mode `standalone` (mot de
  passe admin et clé Fernet générés aléatoirement au premier démarrage, stockés
  dans un volume) — **mode démo jetable**, à remplacer en production par de
  vrais secrets et un exécuteur adapté.
- **Ports liés à `127.0.0.1`** : API et UI Airflow ne sont pas joignables depuis
  le réseau local.
- **Conteneur API non privilégié** (`appuser`, UID 10001) ; l'image Airflow
  officielle tourne déjà sous l'utilisateur `airflow`.
- **CI au moindre privilège** (`contents: read`) ; la CD n'obtient
  `packages: write` qu'au niveau du job.

### Dépendances

Les versions sont **épinglées** pour la reproductibilité, ce qui a une
contrepartie assumée : elles datent et `pip-audit` remonte des vulnérabilités
connues (notamment `mlflow`, `langchain`, `starlette`, `transformers`). Leur
exploitabilité ici est **faible** — pas de serveur MLflow exposé, pas d'upload
de fichiers, pas de `StaticFiles`, service non exposé au réseau — mais elle
n'est pas nulle.

```bash
pip-audit -r requirements.txt    # rapport de vulnérabilités
```

Une montée de version est un **chantier distinct** : les correctifs impliquent
des sauts majeurs (`langchain` 0.2 → 1.x, `mlflow` 2.x → 3.x, `starlette`
0.37 → 1.x) qui cassent des API et exigent un cycle de tests complet. À traiter
au titre de la gestion des changements ([`docs/validation.md`](docs/validation.md) §9).

## Auteur

**Denis Mutombo Tshituka** — ML Engineer | Architecte en Intelligence Artificielle (RNCP 7) | Data Science & Engineering • MLOps

- LinkedIn : https://www.linkedin.com/in/denis-mutombo-tshituka-66a5183a0/
- GitHub : https://github.com/DenisMT22

## Données & licence

- **SECOM** : UCI Machine Learning Repository — jeu **public** de données
  capteurs de production. Aucune donnée réelle d'entreprise.
- **Corpus CAPA** : **synthétique**, généré de façon déterministe, à but
  pédagogique — ne reflète aucun produit ni aucune déviation réels.
- Code sous licence [MIT](LICENSE).
