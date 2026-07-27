# PROGRESS — pharma-qc-realtime

> Suivi d'avancement du plan initial en 10 étapes.
> Statut au **2026-07-27** — les 10 étapes sont terminées.
> Légende : ✅ FAIT · 🟡 PARTIEL · ⬜ MANQUANT

## Vue d'ensemble

| # | Étape | Statut |
|---|-------|--------|
| 1 | Ingestion SECOM (+ corpus CAPA, DuckDB) | ✅ FAIT |
| 2 | Modèles dbt (staging → intermediate → marts) | ✅ FAIT |
| 3 | Entraînement + MLflow | ✅ FAIT |
| 4 | DAG Airflow (validé dans Docker) | ✅ FAIT |
| 5 | API FastAPI `/predict` | ✅ FAIT |
| 6 | RAG `/ask` (100 % local, Ollama) | ✅ FAIT |
| 7 | Docker / docker-compose | ✅ FAIT |
| 8 | CI + CD GitHub Actions | ✅ FAIT |
| 9 | README (chiffres réels + tuning du seuil) | ✅ FAIT |
| 10 | docs (validation.md + architecture.md) | ✅ FAIT |

**Les 10 étapes du plan initial sont terminées.** Baseline de validation :
commit `94150d6` (étape 9a — seuil calibré sur le recall).

---

## Détail par étape

### 1. Ingestion SECOM — ✅ FAIT
- [x] `ingestion/download_secom.py` (76 l) — téléchargement SECOM, gestion SSL/certifi. **Code réel.**
- [x] `ingestion/load_to_duckdb.py` (86 l) — parsing capteurs + labels horodatés → tables `raw.*`. **Code réel.**
- [x] `ingestion/generate_capa_corpus.py` (238 l) — 18 fiches CAPA synthétiques déterministes. **Code réel.**
- [x] `ingestion/config.py` — chemins & constantes.
- [x] Données présentes localement (`data/raw/secom.data`, `data/warehouse/pharma_qc.duckdb`) — non versionnées (gitignore).
- [x] Tests : `test_ingestion.py` (6 tests, tous passent).

### 2. Modèles dbt — ✅ FAIT
- [x] `dbt/models/sources.yml` + tests de source (unique/not_null).
- [x] `staging/stg_secom_sensors.sql`, `staging/stg_secom_labels.sql`. **Code réel.**
- [x] `intermediate/int_sensor_labeled.sql`. **Code réel.**
- [x] `marts/fct_sensor_features.sql` + `schema.yml` (tests unique/not_null/accepted_values). **Code réel.**
- [x] `dbt_project.yml`, `profiles.yml` configurés (DuckDB).
- [x] Déjà exécuté (présence de `dbt/target/` compilé).
- [x] Tests : `test_dbt_models.py` (4 tests, passent — valident le mart contre DuckDB).

### 3. Entraînement + MLflow — ✅ FAIT
- [x] `ml/train.py` (153 l) — pipeline sklearn (drop lacunaires → impute → VarianceThreshold → RobustScaler → IsolationForest) + logging MLflow. **Code réel.**
- [x] `ml/features.py`, `ml/transformers.py`, `ml/registry.py`, `ml/config.py`, `ml/score.py`, `ml/drift_report.py`. **Code réel.**
- [x] `ml/autoencoder.py` — variante Keras optionnelle.
- [x] Artefacts entraînés présents (`ml/artifacts/iforest.joblib`, `model_metadata.json`) + `mlruns/` — non versionnés (gitignore).
- [x] Rapport de drift déjà généré (`reports/drift_report.html`, `drift_summary.json`) — non versionné.
- [x] Tests : `test_ml_train.py` (7 tests, passent — dont round-trip de l'artefact entraîné et calibrage du seuil).
- [x] Seuil de décision calibré sur le recall (étape 9a, commit `94150d6`) — cf. §9.

> ⚠️ **Limitation connue et assumée** (non bloquante) : pas de test dédié pour
> `ml/score.py` ni `ml/drift_report.py`. Reportée aux « Pistes d'amélioration ».

### 4. DAG Airflow — ✅ FAIT (validé dans Docker)
- [x] `dags/qc_pipeline_dag.py` (119 l) — DAG complet : ingest → load → dbt → train → score → drift, imports paresseux. **Code réel.**
- [x] Test `test_dag_file_compiles` passe (compilation Python, sans Airflow).
- [x] **`test_dag_structure` n'est plus skippé dans Docker** : `pytest tests/test_dag.py` dans le conteneur Airflow → **2 passed** (Airflow 2.9.3, Python 3.11.9).
- [x] **DAG chargé par un vrai scheduler Airflow** : `airflow dags list` →
      `pharma_qc_pipeline | /opt/airflow/project/dags/qc_pipeline_dag.py | data-eng`.
- [x] UI Airflow exposée sur `http://localhost:8081` (8080 côté conteneur).
- ⚠️ En local (hors Docker) le test reste **skippé** : Airflow n'est volontairement pas installé dans le venv (conflits de dépendances macOS). C'est le comportement attendu.

### 5. API FastAPI `/predict` — ✅ FAIT
- [x] `api/schemas.py` — `Health/Predict/Ask` Request/Response + `Citation` (namespace `model_` déprotégé).
- [x] `api/settings.py` — settings pydantic depuis `.env`.
- [x] **`api/main.py`** — app FastAPI (`create_app`), routes `/health` et `/predict` branchées sur `ml/registry.load_model`, gestion 503 si modèle absent, modèle injectable (`Depends(get_model)`). **Code réel.**
- [x] Démarrage vérifié : `uvicorn api.main:app` → `/docs` HTTP 200, `/health` `{status:ok}`, `/predict` renvoie un score sur le vrai modèle (`IsolationForest-nfeat442`).
- [x] Tests : `test_api.py` (9 tests) via `TestClient` + faux modèle injecté (indépendants de l'artefact → verts en CI) + 1 test d'intégration sur le vrai modèle.
- [x] Config ruff : `Depends`/`Query`/… déclarés immuables (bugbear B008).
- ⏳ Route `/ask` = étape 6.

### 6. RAG `/ask` — ✅ FAIT (100 % local, aucune clé API)
- [x] Schémas `AskRequest`/`AskResponse`/`Citation` (dans `api/schemas.py`).
- [x] **`rag/config.py`** — config locale (Ollama host/model, embeddings, chemins, seuil de pertinence).
- [x] **`rag/documents.py`** — parsing frontmatter + découpage par section des fiches CAPA (sans dépendance lourde, testable).
- [x] **`rag/ingest.py`** — index ChromaDB via embeddings sentence-transformers locaux (`make rag-index` = `python -m rag.ingest`). **Code réel.**
- [x] **`rag/llm.py`** — client Ollama (httpx) avec `check_available()` : **message clair si service arrêté / modèle non téléchargé** (`OllamaError`).
- [x] **`rag/chain.py`** — chaîne retrieval + génération : citations obligatoires (dédupliquées) + **repli « contexte insuffisant »** sous le seuil de pertinence ; retriever/LLM injectables.
- [x] **Route `/ask`** dans `api/main.py` (answerer injectable, handler 503 si Ollama indisponible).
- [x] Génération 100 % locale : embeddings sentence-transformers + **Ollama** (`OLLAMA_MODEL`, défaut `llama3.2:3b`). Aucune dépendance à un fournisseur LLM externe (retirée de `requirements.txt`).
- [x] `.env.example` mis à jour (`OLLAMA_HOST`/`OLLAMA_MODEL`, plus de clé API) ; README : section installation Ollama + `ollama pull llama3.2:3b` + badge.
- [x] Tests : `test_rag.py` (14 tests) — parsing, prompt, garde-fous (fallback/seuil), citations, message Ollama injoignable, endpoint `/ask` (faux answerer) → verts sans ChromaDB/Ollama.
- [x] **VALIDÉ EN EXÉCUTION RÉELLE** (hôte et conteneur), pas seulement en tests :
      index construit (**126 chunks / 18 fiches**) puis question réelle
      « Quelle est la cause racine des dérives de température au pelliculage ? »
      → réponse correcte générée par **Ollama `llama3.2:3b` en local** :
      « défaillance du régulateur PID de la sonde d'air entrant », avec
      **3 citations** (DEV-2025-1017 / DEV-2025-1009 / DEV-2025-1001) dont les
      extraits pointent exactement la section « Analyse de cause racine ».
- [x] Découpage amélioré : les chunks « titre seul » sont supprimés et chaque
      chunk porte l'identifiant + le titre de la fiche (extraits de citation
      réellement informatifs). `RAG_TOP_K` par défaut porté à 6.
- [x] `OLLAMA_BASE_URL` (avec repli `OLLAMA_HOST`) pour viser Ollama sur l'hôte depuis Docker.
- ⚠️ Imports lourds (langchain/chroma/sentence-transformers) **paresseux** : l'API reste importable sans eux, et les tests restent verts sans ChromaDB/Ollama.
- ⚠️ Pin **`setuptools<81`** ajouté dans `requirements.txt` : au-delà, `pkg_resources` disparaît et l'import de `mlflow`/`dbt` casse la collecte pytest.

### 7. Docker / docker-compose — ✅ FAIT
- [x] **`Dockerfile`** — image API (python:3.11-slim + requirements), `uvicorn api.main:app`.
- [x] **`docker/airflow.Dockerfile`** — image Airflow 2.9.3 + deps pipeline (`docker/requirements-pipeline.txt`, non épinglées, gouvernées par les contraintes officielles Airflow).
- [x] **`docker-compose.yml`** — services `api` (8000) et `airflow` (8081→8080, `airflow standalone`).
- [x] **`.dockerignore`** — contexte de build minimal (exclut `.venv`, `mlruns`, caches).
- [x] **Accès à Ollama sur l'HÔTE** : `OLLAMA_BASE_URL=http://host.docker.internal:11434` + `extra_hosts: host.docker.internal:host-gateway` (portabilité Linux). **Vérifié depuis le conteneur** : `/api/tags` → `['llama3.2:3b']`.
- [x] **`POST /ask` depuis le conteneur → HTTP 200**, réponse sourcée (cause racine « défaillance du régulateur PID ») avec 3 citations (DEV-2025-1017 / 1009 / 1001).
- [x] `docker compose up -d` démarre les 2 services ; `docker compose ps` → `Up`.

**Contraintes d'environnement rencontrées (documentées dans le compose) :**
- Le port **8080** étant déjà pris par une autre stack Airflow locale, l'UI est mappée sur **8081**.
- **Aucun bind-mount** pour l'API : le partage de fichiers de Docker Desktop (macOS, projet sous `~/Documents`) échoue en lecture (`Errno 35 Resource deadlock avoided`) et ne fournit pas le verrouillage exigé par SQLite/ChromaDB (`disk I/O error`). On utilise donc des **volumes nommés** (`model_artifacts`, `capa_corpus`, `rag_index`, `hf_cache`), ce qui rend la stack plus portable.
- Peuplement : `docker compose cp ml/artifacts/. api:/app/ml/artifacts/` (modèle), puis dans le conteneur `python -m ingestion.generate_capa_corpus` et `python -m rag.ingest` (corpus déterministe + index, 126 chunks / 18 fiches — identique à l'hôte).

### 8. CI GitHub Actions — ✅ FAIT
- [x] **`.github/workflows/ci.yml`** — sur push/PR vers `main` : setup Python 3.11 (cache pip) → `pip install -r requirements.txt` → `ruff check` + `ruff format --check` → génération du corpus CAPA (déterministe, hors-ligne) → `pytest`.
- [x] **La CI reflète la réalité** : les tests nécessitant Airflow (`importorskip`), Ollama (erreur de connexion attendue), un modèle entraîné ou DuckDB se **skippent proprement** ; ils ne font pas échouer la CI. Les tests unitaires (faux modèle injecté) passent au vert.
- [x] Étape de génération du corpus CAPA ajoutée car les `.md` sont gitignorés (sinon le test de parsing du corpus réel échouerait sur un runner propre).
- [x] **Badge CI réparé** dans le README (`<user>` → `DenisMT22`, lien vers le workflow).
- [x] Concurrence : annulation des exécutions redondantes par branche/PR.
- [x] Suite locale validée verte : **38 passed, 1 skipped** (airflow).
- ⚠️ Slowdown local d'accès-fichier (agent de sécurité sur `~/Documents`, timeouts de lecture intermittents) : sans impact sur la CI GitHub (runner Linux propre) — cause identifiée, hors périmètre code.

**Volet CD (livraison) — ✅ FAIT :**
- [x] **`.github/workflows/cd.yml`** — sur `push`/merge vers `main` **uniquement** : build des images Docker `api` (Dockerfile) et `airflow` (docker/airflow.Dockerfile), puis **publication sur GHCR** (`ghcr.io`) taguées **SHA court + `latest`**, avec `GITHUB_TOKEN`, owner forcé en minuscules, cache Buildx GHA.
- [x] **Honnête** : aucun déploiement cloud (l'app est locale/on-prem) — seulement la publication d'images versionnées réutilisables.
- [x] README : section « Intégration & livraison continues (CI/CD) » distinguant CI (lint+tests à chaque push) et CD (build+publish sur main).
- [x] Syntaxe YAML des 2 workflows validée.

**Durcissement CI/CD — ✅ FAIT :**
- [x] CI : `timeout-minutes: 20` ; actions épinglées (`checkout@v4`, `setup-python@v5`).
- [x] CI : confirmé qu'**aucun test ne télécharge** (SECOM/UCI ni HuggingFace) — fixtures locales `tests/fixtures/` ; `ingestion.download_secom` n'est importé par aucun test.
- [x] CI : skips par **absence réelle** sur le runner — Airflow via `importorskip` (paquet absent), Ollama via test **offline-safe** (`127.0.0.1:1` → `OllamaError`), modèle/DuckDB via `.exists()`. Aucun test métier modifié.
- [x] CD : `permissions: packages: write` **au niveau du job** ; `timeout-minutes: 60`.
- [x] CD : étape de **libération d'espace disque** (runner ~14 Go, images > 3 Go) avant build ; build/push **séquentiel** API → *reclaim disk* → Airflow ; `setup-buildx-action` + **cache GHA** (scopes `api`/`airflow` séparés).

### 9. README — ✅ FAIT

**Volet 9a — tuning du seuil (commit `94150d6`) :**
- [x] Seuil du détecteur **calibré sur le recall** (`TARGET_RECALL`, `ml/train.py::select_threshold`), persisté dans `model_metadata.json` + journalisé MLflow, ajustable **sans ré-entraîner**. Appliqué à `ml/score.py` et `/predict`.
- [x] **Pas de pondération de classe** : IsolationForest est non supervisé — raison documentée dans `ml/config.py` et `docs/validation.md` §5.4.
- [x] **Table de compromis** produite (8 seuils : rappel / précision / taux de signalement / lift) ; point de fonctionnement retenu `TARGET_RECALL = 0,30` → rappel **0,298**, précision **0,101**, F1 **0,150**, signalement **19,7 %**, lift **1,52×**.
- [x] Compromis documenté honnêtement : viser 0,60 donnerait 48 % de lots signalés (plus un tri) ; le point retenu **domine** un réglage à 15 % (précision identique, rappel 0,231 → 0,298).
- [x] Limites assumées : précision 0,07–0,14 sur toute la plage, lift ≤ 2,1, ROC AUC 0,589 ; **seuil calibré in-sample** (métriques optimistes) — noté dans README et `docs/validation.md` §5.4 et §10.
- [x] Chiffres **cohérents** entre `README.md` et `docs/validation.md` (vérifié par recoupement).

**Volet 9b — finalisation du README (commit courant) :**
- [x] Section « Résultats » : chiffres réels, table de compromis, mention in-sample, monitoring de dérive Evidently.
- [x] **Cadrage engineering-first** : plateforme MLOps de bout en bout ; détecteur explicitement secondaire, remplaçable derrière une interface stable, et surveillé.
- [x] Mises en avant : **RAG 100 % local / on-prem** (confidentialité), stack **containerisée reproductible**, **validation GxP**, **CI/CD**.
- [x] Note **« aucune donnée sensible »** : SECOM public, corpus CAPA synthétique.
- [x] **Quickstart** (prérequis Ollama, parcours local, parcours conteneurisé, tableau des URLs localhost), **structure du projet**, **correspondance local → cloud**, badges CI **et CD**.
- [x] Exemple `/ask` **sourcé** (3 citations, garde-fou « contexte insuffisant »), corpus **18 fiches → 126 chunks**.
- [x] **Liens vérifiés** : 12 liens relatifs, 0 cassé (`docs/architecture.md` et `docs/validation.md` existent).

### 10. docs — ✅ FAIT
- [x] **`docs/validation.md`** — protocole de validation GxP (IQ/OQ/PQ, GAMP 5) : objet/périmètre, système & versions figées (baseline `94150d6`, repointée en 9b), données (SECOM 1567 obs / 6,64 % défauts, corpus CAPA déterministe), analyse de risque, **critères d'acceptation mesurables**, jeu de test figé, résultats réels (ROC AUC 0,589 assumé, RAG sourcé), **traçabilité** versions/hash/graine, gestion des changements. Langage auditeur qualité.
- [x] **`docs/architecture.md`** — 2 schémas **Mermaid** (pipeline data/service + chaîne conteneurisation & CI/CD → GHCR), **légende** par composant (rôle + techno), section **correspondance local → cloud** (Airflow→MWAA, DuckDB→Snowflake, volumes→S3, GHCR→ECR…). Mermaid validé structurellement (subgraph/end, crochets, guillemets équilibrés ; syntaxe GitHub-safe).
- [x] Liens README réparés (les deux fichiers existent et sont pointés).

---

## État des tests (pytest)

`.venv/bin/pytest` → **39 passés, 1 ignoré (skipped)**, 0 échec (40 collectés).

| Fichier | Tests | Résultat |
|---------|-------|----------|
| `test_rag.py` | 12 | ✅ tous passent |
| `test_api.py` | 9 | ✅ tous passent |
| `test_ml_train.py` | 7 | ✅ tous passent (dont 2 sur `select_threshold`, ajoutés en 9a) |
| `test_ingestion.py` | 6 | ✅ tous passent |
| `test_dbt_models.py` | 4 | ✅ tous passent |
| `test_dag.py` | 2 | 🟡 1 passe (`compiles`), 1 **skipped** (`structure` — airflow non installé hors conteneur) |

**Zones sans test dédié :** `ml/score.py`, `ml/drift_report.py`.

---

## Historique des actions (une par une, commit après chacune)

1. ✅ ~~Étape 5 — API `/predict`~~ (commit `7cbe2f7`)
2. ✅ ~~Étape 6 — RAG `/ask` local~~ (commit `17a95a2`, validé en exécution réelle)
3. ✅ ~~Étape 7 — Docker/compose~~ (API + Airflow, Ollama hôte via host.docker.internal)
4. ✅ ~~Étape 4 — DAG validé dans Docker~~ (test non skippé, DAG chargé par le scheduler)
5. ✅ ~~Étape 8 — CI GitHub Actions~~ (ruff + pytest, tests Airflow/Ollama skippés proprement, badge réparé)
6. ✅ ~~Étape 10 — docs~~ (`validation.md` GxP + `architecture.md` Mermaid)
7. ✅ ~~Étape 9a — tuning du seuil orienté recall~~ (commit `94150d6`, table de compromis, point retenu 19,7 % de signalement)
8. ✅ ~~Étape 9b — finalisation du README~~ (cadrage engineering-first, quickstart, structure, local→cloud, baseline repointée)

**Le plan initial en 10 étapes est terminé.**

## Pistes d'amélioration (hors plan initial)

Non bloquantes, identifiées et assumées — relèvent de la gestion des
changements (`docs/validation.md` §9) :

- **Calibrage du seuil sur un jeu disjoint** de celui d'évaluation : les
  métriques actuelles sont in-sample, donc optimistes.
- **Détecteur plus performant** (supervisé, autoencodeur, gradient boosting) —
  l'interface `ml/train.py` → artefact + métadonnées → `ml/score.py` / `/predict`
  est prévue pour le remplacement.
- **Tests dédiés** pour `ml/score.py` et `ml/drift_report.py`.
