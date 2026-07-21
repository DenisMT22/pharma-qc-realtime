"""DAG Airflow : pipeline QC temps quasi-réel.

Enchaîne : ingestion SECOM + corpus CAPA -> chargement DuckDB ->
transformations dbt -> entraînement -> scoring -> rapport de drift Evidently.

Le DAG est planifié quotidiennement mais peut être déclenché à la demande.
Les callables importent les modules du projet à l'exécution afin que le
parsing du DAG reste léger.
"""

from __future__ import annotations

import sys
from datetime import datetime, timedelta
from pathlib import Path

from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.operators.python import PythonOperator

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

DBT_DIR = PROJECT_ROOT / "dbt"

default_args = {
    "owner": "data-eng",
    "retries": 1,
    "retry_delay": timedelta(minutes=5),
}


# --- Callables (imports paresseux) ----------------------------------------


def _download_secom():
    from ingestion.download_secom import download_secom

    download_secom()


def _generate_capa():
    from ingestion.generate_capa_corpus import generate_capa_corpus

    generate_capa_corpus()


def _load_duckdb():
    from ingestion.load_to_duckdb import load_to_duckdb

    load_to_duckdb()


def _train():
    from ml.train import train

    train()


def _score():
    from ml.score import score

    score()


def _drift():
    from ml.drift_report import build_drift_report

    build_drift_report()


with DAG(
    dag_id="pharma_qc_pipeline",
    description="Ingestion SECOM -> dbt -> scoring anomalies -> drift Evidently",
    default_args=default_args,
    start_date=datetime(2025, 1, 1),
    schedule="@daily",
    catchup=False,
    tags=["pharma", "qc", "anomaly-detection"],
) as dag:
    download_secom = PythonOperator(
        task_id="download_secom",
        python_callable=_download_secom,
    )

    generate_capa = PythonOperator(
        task_id="generate_capa_corpus",
        python_callable=_generate_capa,
    )

    load_duckdb = PythonOperator(
        task_id="load_to_duckdb",
        python_callable=_load_duckdb,
    )

    dbt_build = BashOperator(
        task_id="dbt_build",
        bash_command=f"cd {DBT_DIR} && dbt build --profiles-dir .",
    )

    train_model = PythonOperator(
        task_id="train_model",
        python_callable=_train,
    )

    score_batch = PythonOperator(
        task_id="score_batch",
        python_callable=_score,
    )

    drift_report = PythonOperator(
        task_id="drift_report",
        python_callable=_drift,
    )

    # Ingestion (téléchargement + corpus) -> chargement -> dbt -> ML -> drift.
    [download_secom, generate_capa] >> load_duckdb >> dbt_build >> train_model
    train_model >> score_batch >> drift_report
