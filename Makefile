.PHONY: help setup ingest dbt train rag-index score drift test lint up down clean

PY ?= python3.11
VENV := .venv
BIN := $(VENV)/bin

help:
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
	  awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-12s\033[0m %s\n", $$1, $$2}'

setup: ## Crée le venv et installe les dépendances
	$(PY) -m venv $(VENV)
	$(BIN)/pip install --upgrade pip
	$(BIN)/pip install -r requirements.txt

ingest: ## Télécharge SECOM, génère le corpus CAPA, charge DuckDB
	$(BIN)/python -m ingestion.download_secom
	$(BIN)/python -m ingestion.generate_capa_corpus
	$(BIN)/python -m ingestion.load_to_duckdb

dbt: ## Exécute les transformations dbt
	cd dbt && ../$(BIN)/dbt build --profiles-dir .

train: ## Entraîne le détecteur d'anomalies + logging MLflow
	$(BIN)/python -m ml.train

score: ## Score les données et écrit la table anomalies
	$(BIN)/python -m ml.score

drift: ## Génère le rapport de drift Evidently
	$(BIN)/python -m ml.drift_report

rag-index: ## Construit l'index ChromaDB à partir des fiches CAPA
	$(BIN)/python -m rag.ingest

test: ## Lance la suite de tests
	$(BIN)/pytest

lint: ## Lint + format check (ruff)
	$(BIN)/ruff check .
	$(BIN)/ruff format --check .

up: ## Démarre les services (docker-compose)
	docker compose up --build

down: ## Arrête les services
	docker compose down

clean: ## Supprime artefacts régénérables
	rm -rf mlruns dbt/target dbt/logs rag/vectorstore/* data/warehouse/*.duckdb
