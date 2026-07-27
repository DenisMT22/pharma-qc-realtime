# Protocole de validation — pharma-qc-realtime

> **Nature du document.** Protocole de validation de type GxP (inspiré des
> phases IQ / OQ / PQ et du cadre GAMP 5) appliqué à un pipeline de détection
> d'anomalies qualité et à un assistant documentaire (RAG) déviations / CAPA.
>
> **Avertissement portée.** Projet **portfolio à but pédagogique**. Le jeu de
> données **SECOM** (UCI) sert de **proxy** de capteurs de ligne ; le corpus
> **CAPA est synthétique** et ne reflète aucun produit, lot ou incident réel.
> Ce document illustre une **démarche** de validation ; il ne constitue pas la
> validation d'un système en environnement de production réglementé.

---

## 1. Objet et périmètre

| Élément | Description |
| --- | --- |
| **Objet** | Démontrer, de façon tracée et reproductible, que le pipeline QC (ingestion → transformation → détection d'anomalies → service) et l'assistant RAG se comportent conformément à des critères d'acceptation prédéfinis. |
| **Dans le périmètre** | Ingestion SECOM, modèles dbt/DuckDB, entraînement IsolationForest + suivi MLflow, rapport de dérive (drift) Evidently, API FastAPI `/predict`, RAG `/ask` (100 % local), orchestration Airflow, conteneurisation Docker, chaîne CI/CD. |
| **Hors périmètre** | Déploiement en production, données patients/produits réels, qualification de l'infrastructure hôte, signature électronique 21 CFR Part 11, gestion opérationnelle des accès. |
| **Classification GAMP 5** | Catégorie 5 (logiciel développé sur mesure) pour le code applicatif ; composants tiers (scikit-learn, dbt, FastAPI, Ollama…) traités comme catégorie 3/4 (produits configurés), validés par leur usage. |

## 2. Système validé et versions (traçabilité)

**Baseline validée — commit Git :** `94150d6` (`main`).
La validation se rapporte à un état figé du dépôt ; toute modification ultérieure
relève de la gestion des changements (§9).

| Composant | Version figée |
| --- | --- |
| Python | 3.11.9 |
| scikit-learn | 1.5.1 |
| DuckDB | 1.0.0 |
| dbt-core / dbt-duckdb | 1.8.5 / 1.8.3 |
| MLflow | 2.15.1 |
| Evidently | 0.4.33 |
| FastAPI | 0.111.1 |
| LangChain / ChromaDB | 0.2.12 / 0.5.5 |
| sentence-transformers | 3.0.1 (embeddings `all-MiniLM-L6-v2`, local) |
| Ollama (génération) | modèle `llama3.2:3b`, exécuté en local / on-prem |

Les versions sont épinglées dans `requirements.txt` (et `docker/requirements-pipeline.txt`
pour l'image Airflow). L'empreinte exacte de l'environnement est reproductible
via `pip install -r requirements.txt` sur Python 3.11.

**Artefacts de modèle** (traçabilité de la version entraînée) :
- `ml/artifacts/iforest.joblib` — pipeline sklearn sérialisé ;
- `ml/artifacts/model_metadata.json` — paramètres, métriques et liste ordonnée
  des features retenues (`feature_names`) ; sert de source de vérité au scoring.
- Suivi d'expérience : MLflow (`mlruns/`), expérience `pharma-qc-anomaly`.

## 3. Données

| Jeu | Origine | Volumétrie | Rôle |
| --- | --- | --- | --- |
| **SECOM** | UCI Machine Learning Repository | 1 567 observations, 590 signaux capteurs | Proxy de mesures de ligne. Labels −1/1 → `is_fail` (0/1). |
| **Corpus CAPA** | **Synthétique**, généré de façon déterministe (graine 42) | 18 fiches déviation/CAPA en markdown | Base documentaire du RAG `/ask`. |

- **Intégrité (principes ALCOA+).** Données brutes conservées telles quelles ;
  transformations traçables et versionnées (dbt) ; scoring **sans fuite**
  (préparation encapsulée dans le pipeline sklearn) ; corpus CAPA **reproductible
  à l'identique** (graine fixe → mêmes fiches, 126 chunks indexés).
- **Répartition observée sur le mart `fct_sensor_features`** : 1 567 observations,
  **104 non-conformités** (`is_fail = 1`), soit un **taux de défaut de 6,64 %**
  (jeu fortement déséquilibré — pris en compte dans les critères §5).

## 4. Analyse de risque (synthèse)

| Risque | Criticité | Maîtrise |
| --- | --- | --- |
| Fuite de données (leakage) au scoring | Élevée | Imputation/mise à l'échelle **incluses dans le pipeline** entraîné ; ordre des features figé par `model_metadata.json`. |
| Non-reproductibilité | Élevée | Graines fixes (42), versions épinglées, corpus déterministe, conteneurs. |
| Confidentialité des données (RAG) | Élevée | RAG **100 % local/on-prem** : embeddings locaux + génération Ollama, **aucune donnée envoyée à une API externe**. |
| Hallucination du RAG | Moyenne | Réponse **contrainte au contexte récupéré**, **citations obligatoires**, repli « contexte insuffisant » sous seuil de pertinence. |
| Dérive des données (data drift) | Moyenne | Rapport Evidently périodique (`ml/drift_report.py`) intégré au DAG. |
| Modèle indisponible / non entraîné | Faible | API renvoie `503` explicite ; `/health` expose `model_loaded`. |

## 5. Critères d'acceptation mesurables

> Les critères sont **binaires (réussite/échec)** et vérifiables. La performance
> de détection est **rapportée honnêtement** : SECOM est déséquilibré et le
> détecteur est **non supervisé** (IsolationForest) ; les seuils PQ portent donc
> sur la **reproductibilité et la fonction**, la performance statistique étant
> **observée et documentée**, non garantie.

### 5.1 Qualification d'installation (IQ)

| Réf. | Critère | Méthode | Statut |
| --- | --- | --- | --- |
| IQ-1 | Environnement installable sur Python 3.11 à partir de `requirements.txt` | `pip install -r requirements.txt` sans erreur | ✅ |
| IQ-2 | Images Docker construites (API + Airflow) | `docker compose build` | ✅ |
| IQ-3 | Versions conformes au §2 | Inspection des pins | ✅ |

### 5.2 Qualification opérationnelle (OQ)

| Réf. | Critère mesurable | Méthode | Statut |
| --- | --- | --- | --- |
| OQ-1 | Ingestion → mart dbt produit **1 567 lignes**, clé `obs_id` unique et non nulle, `is_fail ∈ {0,1}` | Tests dbt + `tests/test_dbt_models.py` | ✅ |
| OQ-2 | L'entraînement produit un artefact + métadonnées, features retenues = **442/590** | `ml/train.py`, `model_metadata.json` | ✅ |
| OQ-3 | `POST /predict` renvoie `200` avec `anomaly_score` (float) et `is_anomaly` (bool) pour un vecteur de capteurs ; `503` si modèle absent | `tests/test_api.py` (TestClient) | ✅ |
| OQ-4 | `POST /ask` renvoie une réponse **avec ≥ 1 citation** quand le contexte est pertinent, **ou** le repli « contexte insuffisant » (`context_found=false`, 0 citation) sinon | `tests/test_rag.py` + essai réel (§7) | ✅ |
| OQ-5 | Le RAG n'émet **aucun appel réseau externe** (embeddings locaux, génération Ollama sur l'hôte) | Revue de code + exécution hors-ligne | ✅ |
| OQ-6 | DAG Airflow **valide** (7 tâches attendues, sans cycle) et chargé par le scheduler | `tests/test_dag.py` dans le conteneur Airflow | ✅ |
| OQ-7 | Suite de tests **verte** ; les tests dépendants d'Airflow/Ollama/artefacts se **skippent proprement** | `pytest` (CI) | ✅ (39 réussis, 1 ignoré) |

### 5.3 Qualification de performance (PQ)

| Réf. | Critère | Valeur cible | Valeur observée (baseline `94150d6`) | Statut |
| --- | --- | --- | --- | --- |
| PQ-1 | **Reproductibilité** : ré-entraînement à graine fixe → mêmes hyperparamètres et même nombre de features | Identique | contamination 0,07 · n_estimators 300 · seed 42 · 442 features | ✅ |
| PQ-2 | **Taux de signalement** opérationnellement soutenable (charge d'inspection) | ≤ 25 % | **19,7 %** (`flagged_rate`) | ✅ |
| PQ-3 | **Rappel** sur les non-conformités SECOM étiquetées | ≥ 25 % au point de fonctionnement retenu | **29,8 %** (recall) | ✅ |
| PQ-4 | **ROC AUC** du score d'anomalie vs labels | Rapporté | **0,589** | ⚠️ Observé, modeste |
| PQ-5 | **Precision / F1** | Rapporté | 0,101 / 0,150 | ⚠️ Observé, modeste |
| PQ-6 | **Corpus RAG** indexé de façon déterministe | 18 fiches | **126 chunks / 18 fiches** | ✅ |

### 5.4 Point de fonctionnement : justification du seuil

Le détecteur est **non supervisé** (IsolationForest) : il n'existe donc **pas de
pondération de classe** applicable. Le seul levier de réglage est le **seuil**
appliqué au score d'anomalie (`ml/train.py::select_threshold`), calibré par
`TARGET_RECALL` (`ml/config.py`) et enregistré dans `model_metadata.json`. Le
seuil est modifiable **sans ré-entraîner** le modèle.

Balayage réalisé sur le jeu de référence (1 567 obs., 104 non conformes, taux de
base **6,64 %**) :

| `TARGET_RECALL` | Seuil | Rappel | Précision | Taux de signalement | F1 | Lift |
| --- | --- | --- | --- | --- | --- | --- |
| 0,20 | −0,0074 | 0,202 | 0,115 | 11,6 % | 0,147 | 1,74 |
| **0,30 (retenu)** | **−0,0146** | **0,298** | **0,101** | **19,7 %** | **0,150** | **1,52** |
| 0,40 | −0,0193 | 0,404 | 0,092 | 29,0 % | 0,150 | 1,39 |
| 0,50 | −0,0231 | 0,500 | 0,087 | 38,2 % | 0,148 | 1,31 |
| 0,60 | −0,0267 | 0,596 | 0,082 | 48,3 % | 0,144 | 1,24 |
| 0,70 | −0,0304 | 0,702 | 0,078 | 59,5 % | 0,141 | 1,18 |
| 0,80 | −0,0352 | 0,798 | 0,072 | 74,1 % | 0,131 | 1,08 |
| 0,90 | −0,0402 | 0,894 | 0,068 | 87,1 % | 0,127 | 1,03 |

**Décision d'ingénierie (contrôle qualité).** En QC, rater une non-conformité
coûte plus cher qu'une fausse alerte : le réglage est donc orienté vers la
**sur-détection**. Mais la sur-détection n'est utile que si la charge
d'inspection reste tenable — viser un rappel de 0,60 conduirait à signaler
**48 % des lots**, ce qui ne constitue plus un tri. Le point retenu
(`TARGET_RECALL = 0,30`) place le système à **19,7 % de lots signalés pour 29,8 %
des non-conformités retrouvées**, soit **1,52× mieux que l'inspection
aléatoire**. Ce point **domine** le réglage à 15 % de signalement (précision
identique à 0,102, mais rappel 0,298 contre 0,231) : le rappel supplémentaire est
obtenu **sans perte de précision**.

> **Interprétation PQ-4/PQ-5.** Les performances de discrimination restent
> **modestes** et **assumées** : détection **non supervisée** sur un jeu public
> **déséquilibré** et bruité (590 capteurs, 6,6 % de défauts). La précision reste
> comprise entre 0,07 et 0,14 sur **toute** la plage de seuils et le lift
> n'excède jamais 2,1 : le seuil déplace le curseur rappel/précision, il **ne
> crée pas d'information**. Le système est validé comme **outil d'aide au
> tri/priorisation**, **non** comme test de conformité libératoire. Le
> remplacement du détecteur par un modèle supervisé relève d'un changement §9.

> **Limitation méthodologique (calibrage in-sample).** Le seuil est calibré sur
> le **même** jeu étiqueté que celui utilisé pour rapporter les métriques §5.3.
> Les valeurs de rappel et de précision sont donc **optimistes** et doivent être
> lues comme des valeurs de **caractérisation**, non comme une estimation de
> performance sur données nouvelles. Une séparation calibrage / évaluation
> (jeu de calibrage disjoint) est identifiée comme **amélioration** au titre du
> §9 et n'est pas couverte par la présente qualification.

## 6. Jeu de test figé

- **Données de référence figées** : SECOM (1 567 obs.), labels associés ;
  graine `RANDOM_SEED=42` pour toute étape stochastique (split, modèle, corpus).
- **Fixtures de test versionnées** : `tests/fixtures/sample_secom.data`,
  `tests/fixtures/sample_secom_labels.data` (échantillons committés, hors réseau).
- **Corpus CAPA figé** : régénérable à l'identique (`python -m ingestion.generate_capa_corpus`),
  déterministe → même contenu, même indexation (126 chunks).
- **Cas de test RAG figé (référence de non-régression)** :
  - Question : « Quelle est la cause racine des dérives de température au pelliculage ? »
  - Réponse attendue (fond) : **défaillance du régulateur PID de la sonde d'air
    entrant** ; citations attendues parmi `DEV-2025-1001 / 1009 / 1017`.

## 7. Résultats de référence (baseline `94150d6`)

- **Modèle** : IsolationForest ; 442/590 features retenues ; ROC AUC 0,589 ;
  average precision 0,120. Au **point de fonctionnement retenu** (§5.4,
  `TARGET_RECALL = 0,30`, seuil −0,0146) : precision 0,101 ; recall 0,298 ;
  F1 0,150 ; taux de signalement 19,7 %.
- **API** : `/health`, `/predict`, `/ask` opérationnels ; `/predict` vérifié sur
  le modèle réel ; documentation OpenAPI exposée.
- **RAG (essai réel, Ollama `llama3.2:3b` local)** : sur la question figée (§6),
  réponse correcte identifiant la cause racine **avec 3 citations** pointant les
  sections « Analyse de cause racine » des fiches attendues ; garde-fou « contexte
  insuffisant » vérifié sur question hors-sujet.
- **Orchestration** : DAG `pharma_qc_pipeline` (7 tâches) validé et chargé par un
  scheduler Airflow réel (conteneur) ; test de structure **non ignoré** dans ce
  contexte.
- **Tests** : **39 réussis, 1 ignoré** (Airflow, hors conteneur) — 0 échec.

## 8. Traçabilité

| Exigence | Élément traçant |
| --- | --- |
| Version du code | Commit Git `94150d6` (baseline) ; historique par étape. |
| Version de l'environnement | `requirements.txt` (pins) ; images Docker taguées par **SHA court + latest** sur GHCR. |
| Version du modèle | `ml/artifacts/model_metadata.json` (params + metrics + `feature_names`) ; run MLflow (`mlruns/`). |
| Point de fonctionnement | `TARGET_RECALL` (`ml/config.py`) ; **seuil** persisté dans `model_metadata.json` et journalisé comme métrique MLflow ; justification §5.4. |
| Version des données | SECOM (source UCI) ; corpus CAPA déterministe (graine 42). |
| Exécution des tests | Journal CI GitHub Actions (`.github/workflows/ci.yml`). |
| Reproductibilité de build | `.github/workflows/cd.yml` → images publiées et versionnées. |

## 9. Gestion des changements

Toute évolution (montée de version d'une dépendance, changement
d'hyperparamètres, modification d'un modèle dbt, du prompt RAG, du seuil de
pertinence, etc.) doit :
1. être portée par un **commit dédié** (traçabilité) ;
2. passer la **CI** (lint + tests verts) ;
3. donner lieu, si elle affecte un critère du §5, à une **ré-exécution** des
   qualifications concernées et à la **mise à jour de la baseline** (§2) et des
   valeurs observées (§5/§7).

## 10. Limitations et statut

- Performance de détection **modeste et assumée** (proxy non supervisé,
  déséquilibre) — usage **aide au tri**, non libératoire (cf. §5.3).
- **Seuil calibré in-sample** : métriques de caractérisation, optimistes ;
  pas d'estimation de performance sur données nouvelles (cf. §5.4).
- Corpus CAPA **synthétique** — non représentatif d'un système qualité réel.
- Périmètre **hors production** ; pas de Part 11 / signatures électroniques.

**Statut de la baseline `94150d6` : critères IQ, OQ et PQ (reproductibilité +
fonction) satisfaits ; performance statistique documentée. Système jugé apte à
la démonstration au regard du périmètre déclaré.**

## 11. Approbation (gabarit)

| Rôle | Nom | Date | Visa |
| --- | --- | --- | --- |
| Auteur / Data engineer | | | |
| Revue qualité (QA) | | | |
| Approbation | | | |

*Gabarit de signatures — non renseigné dans le cadre de ce projet portfolio.*
