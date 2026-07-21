"""Tests du mart dbt matérialisé dans DuckDB.

Ignorés si le pipeline (ingestion + dbt) n'a pas été exécuté — la construction
réelle est validée par `dbt build` dans le Makefile / la CI d'intégration.
"""

from __future__ import annotations

import duckdb
import pytest

MART = "main_marts.fct_sensor_features"


@pytest.fixture
def con(duckdb_path):
    if not duckdb_path.exists():
        pytest.skip("Base DuckDB absente : lancer `make ingest && make dbt`")
    connection = duckdb.connect(str(duckdb_path), read_only=True)
    # Vérifie que le mart existe, sinon skip.
    tables = connection.execute(
        "SELECT table_schema || '.' || table_name FROM information_schema.tables"
    ).fetchall()
    if MART not in {t[0] for t in tables}:
        connection.close()
        pytest.skip("Mart absent : lancer `make dbt`")
    yield connection
    connection.close()


def test_mart_row_count(con):
    n = con.execute(f"SELECT count(*) FROM {MART}").fetchone()[0]
    assert n == 1567


def test_mart_key_columns_present(con):
    cols = {c[0] for c in con.execute(f"DESCRIBE {MART}").fetchall()}
    assert {"obs_id", "measured_at", "is_fail", "hour_of_day"} <= cols
    # 590 signaux capteurs exposés.
    assert sum(c.startswith("sensor_") for c in cols) == 590


def test_mart_is_fail_binary_and_no_null_timestamp(con):
    distinct = {r[0] for r in con.execute(f"SELECT DISTINCT is_fail FROM {MART}").fetchall()}
    assert distinct == {0, 1}
    nulls = con.execute(f"SELECT count(*) FROM {MART} WHERE measured_at IS NULL").fetchone()[0]
    assert nulls == 0


def test_mart_fail_ratio_matches_secom(con):
    fails = con.execute(f"SELECT sum(is_fail) FROM {MART}").fetchone()[0]
    assert fails == 104  # valeur connue du dataset SECOM
