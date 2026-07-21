"""Charge les fichiers SECOM bruts dans DuckDB (schéma `raw`).

Produit deux tables :
    raw.secom_sensors  — une ligne par observation, colonnes sensor_000..sensor_589
    raw.secom_labels   — label (-1/1) et horodatage par observation

Usage :
    python -m ingestion.load_to_duckdb
"""

from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd

from ingestion.config import (
    DUCKDB_PATH,
    SECOM_DATA_FILE,
    SECOM_LABELS_FILE,
    WAREHOUSE_DIR,
)


def _read_sensors(path=SECOM_DATA_FILE) -> pd.DataFrame:
    """Lit secom.data (590 signaux séparés par espaces, 'NaN' = manquant)."""
    df = pd.read_csv(path, sep=r"\s+", header=None, na_values=["NaN"])
    df.columns = [f"sensor_{i:03d}" for i in range(df.shape[1])]
    df.insert(0, "obs_id", range(len(df)))
    return df


def _read_labels(path=SECOM_LABELS_FILE) -> pd.DataFrame:
    """Lit secom_labels.data : '<label> "DD/MM/YYYY HH:MM:SS"'.

    L'horodatage est entouré de guillemets et contient une espace, ce qui
    empêche un split par colonnes : on isole le label du reste ligne à ligne.
    """
    rows: list[tuple[int, str]] = []
    for line in Path(path).read_text().splitlines():
        line = line.strip()
        if not line:
            continue
        label_str, ts_str = line.split(maxsplit=1)
        rows.append((int(label_str), ts_str.strip().strip('"')))

    df = pd.DataFrame(rows, columns=["label", "ts_str"])
    df["measured_at"] = pd.to_datetime(df["ts_str"], format="%d/%m/%Y %H:%M:%S")
    # SECOM : -1 = conforme (pass), 1 = non conforme (fail).
    df["is_fail"] = (df["label"] == 1).astype(int)
    out = df[["label", "is_fail", "measured_at"]].copy()
    out.insert(0, "obs_id", range(len(out)))
    return out


def load_to_duckdb(db_path=DUCKDB_PATH) -> dict[str, int]:
    """Charge SECOM dans DuckDB. Retourne le nombre de lignes par table."""
    WAREHOUSE_DIR.mkdir(parents=True, exist_ok=True)
    sensors = _read_sensors()
    labels = _read_labels()

    con = duckdb.connect(str(db_path))
    try:
        con.execute("CREATE SCHEMA IF NOT EXISTS raw")
        con.register("sensors_df", sensors)
        con.register("labels_df", labels)
        con.execute("CREATE OR REPLACE TABLE raw.secom_sensors AS SELECT * FROM sensors_df")
        con.execute("CREATE OR REPLACE TABLE raw.secom_labels AS SELECT * FROM labels_df")
        counts = {
            "raw.secom_sensors": con.execute("SELECT count(*) FROM raw.secom_sensors").fetchone()[
                0
            ],
            "raw.secom_labels": con.execute("SELECT count(*) FROM raw.secom_labels").fetchone()[0],
        }
    finally:
        con.close()

    for table, n in counts.items():
        print(f"  ✓ {table}: {n:,} lignes")
    print(f"Base DuckDB : {db_path}")
    return counts


if __name__ == "__main__":
    load_to_duckdb()
