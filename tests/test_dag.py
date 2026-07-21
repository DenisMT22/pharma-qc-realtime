"""Test structurel du DAG Airflow (ignoré si Airflow n'est pas installé)."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

DAG_FILE = Path(__file__).resolve().parent.parent / "dags" / "qc_pipeline_dag.py"


def test_dag_file_compiles():
    """Le fichier DAG doit être un module Python valide (sans Airflow)."""
    import py_compile

    py_compile.compile(str(DAG_FILE), doraise=True)


@pytest.mark.integration
def test_dag_structure():
    """Vérifie l'ID, le nombre de tâches et l'absence de cycle."""
    pytest.importorskip("airflow")
    spec = importlib.util.spec_from_file_location("qc_pipeline_dag", DAG_FILE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    dag = module.dag
    assert dag.dag_id == "pharma_qc_pipeline"
    task_ids = {t.task_id for t in dag.tasks}
    assert task_ids == {
        "download_secom",
        "generate_capa_corpus",
        "load_to_duckdb",
        "dbt_build",
        "train_model",
        "score_batch",
        "drift_report",
    }
    # load_to_duckdb dépend des deux tâches d'ingestion.
    load_task = dag.get_task("load_to_duckdb")
    assert {t.task_id for t in load_task.upstream_list} == {
        "download_secom",
        "generate_capa_corpus",
    }
    # Détection de cycle (API stable inter-versions Airflow).
    from airflow.utils.dag_cycle_tester import check_cycle

    check_cycle(dag)  # lève AirflowDagCycleException si cycle
