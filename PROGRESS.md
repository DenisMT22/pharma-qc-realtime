# PROGRESS — pharma-qc-realtime

> Suivi d'avancement du plan initial en 10 étapes.
> Statut au **2026-07-21** (audit après `git init`).
> Légende : ✅ FAIT · 🟡 PARTIEL · ⬜ MANQUANT

## Vue d'ensemble

| # | Étape | Statut |
|---|-------|--------|
| 1 | Ingestion SECOM (+ corpus CAPA, DuckDB) | ✅ FAIT |
| 2 | Modèles dbt (staging → intermediate → marts) | ✅ FAIT |
| 3 | Entraînement + MLflow | ✅ FAIT |
| 4 | DAG Airflow | 🟡 PARTIEL |
| 5 | API FastAPI `/predict` | ✅ FAIT |
| 6 | RAG `/ask` (100 % local, Ollama) | ✅ FAIT |
| 7 | Docker / docker-compose | ⬜ MANQUANT |
| 8 | CI GitHub Actions | ⬜ MANQUANT |
| 9 | README | ✅ FAIT |
| 10 | docs/validation.md | ⬜ MANQUANT |

**Reste à faire : étapes 4 (finir), 5 (finir), 6, 7, 8, 10.**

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
- [x] Tests : `test_ml_train.py` (5 tests, passent — dont round-trip de l'artefact entraîné).
- [ ] ⚠️ Pas de test dédié pour `ml/score.py` ni `ml/drift_report.py` (fonctions non couvertes).

### 4. DAG Airflow — 🟡 PARTIEL
- [x] `dags/qc_pipeline_dag.py` (119 l) — DAG complet : ingest → load → dbt → train → score → drift, imports paresseux. **Code réel.**
- [x] Test `test_dag_file_compiles` passe (compilation Python).
- [ ] ⚠️ **Airflow non installé** dans le venv → `test_dag_structure` **SKIPPED** (structure/cycles non vérifiés). Dépendance isolée dans `requirements-airflow.txt`, non installée.
- [ ] DAG jamais exécuté dans un vrai scheduler Airflow (pas de `airflow_home` local).
- **Pour clôturer** : installer `requirements-airflow.txt` (venv séparé) et faire passer `test_dag_structure`, ou documenter l'exécution via docker-compose (étape 7).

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
- ⚠️ Imports lourds (langchain/chroma/sentence-transformers) **paresseux** ; non installés dans ce venv (via `make setup`). L'exécution réelle du RAG nécessite `make setup` + `make rag-index` + Ollama lancé.

### 7. Docker / docker-compose — ⬜ MANQUANT
- [ ] ⬜ Aucun `Dockerfile`, aucun `docker-compose.yml` (recherche globale négative).
- [ ] ⬜ `make up` / `make down` référencent `docker compose` sans fichier compose → échoueraient.
- **Pour clôturer** : `Dockerfile` API + `docker-compose.yml` (API + éventuellement Airflow/MLflow).

### 8. CI GitHub Actions — ⬜ MANQUANT
- [ ] ⬜ `.github/` **vide** (pas de `workflows/ci.yml`).
- [ ] ⬜ Le badge CI du README pointe vers un workflow inexistant.
- **Pour clôturer** : `.github/workflows/ci.yml` (ruff check + format --check + pytest).

### 9. README — ✅ FAIT
- [x] `README.md` complet : objectif, stack, architecture ASCII, démarrage, endpoints, licence. **Rédigé.**
- [ ] ⚠️ Section « Résultats » = placeholder (à remplir après entraînement).
- [ ] ⚠️ Renvoie vers `docs/architecture.md` et `docs/validation.md` qui **n'existent pas encore**.

### 10. docs/validation.md — ⬜ MANQUANT
- [ ] ⬜ `docs/` ne contient que `img/.gitkeep`.
- [ ] ⬜ Ni `docs/validation.md` ni `docs/architecture.md` (tous deux liés depuis le README).
- **Pour clôturer** : `docs/validation.md` (objectif, données, critères d'acceptation, jeu de test figé, traçabilité GxP) + `docs/architecture.md`.

---

## État des tests (pytest)

`.venv/bin/pytest` → **16 passés, 1 ignoré (skipped)**, 0 échec.

| Fichier | Tests | Résultat |
|---------|-------|----------|
| `test_ingestion.py` | 6 | ✅ tous passent |
| `test_dbt_models.py` | 4 | ✅ tous passent |
| `test_ml_train.py` | 5 | ✅ tous passent |
| `test_dag.py` | 2 | 🟡 1 passe (`compiles`), 1 **skipped** (`structure` — airflow non installé) |

**Zones sans aucun test :** API (non implémentée), RAG (non implémenté), `ml/score.py`, `ml/drift_report.py`.

---

## Prochaines actions (étapes MANQUANTES/PARTIELLES, une par une, commit après chacune)

1. **Étape 5** — App FastAPI `api/main.py` + `/health` + `/predict` + tests.
2. **Étape 6** — RAG : `rag/ingest.py`, chaîne + `/ask` + tests.
3. **Étape 7** — `Dockerfile` + `docker-compose.yml`.
4. **Étape 8** — `.github/workflows/ci.yml`.
5. **Étape 10** — `docs/validation.md` (+ `docs/architecture.md`).
6. **Étape 4** — finaliser le DAG (test structure avec airflow installé / via compose).
