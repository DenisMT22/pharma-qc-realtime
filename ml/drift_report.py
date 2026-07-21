"""Rapport de dérive des données (drift) avec Evidently.

Compare une fenêtre de référence (observations les plus anciennes) à une
fenêtre courante (observations les plus récentes) sur un sous-ensemble de
capteurs, et produit un rapport HTML + un résumé du taux de colonnes dérivées.

Usage :
    python -m ml.drift_report
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from evidently.metric_preset import DataDriftPreset
from evidently.report import Report

from ml.config import PROJECT_ROOT
from ml.features import load_features

REPORTS_DIR = PROJECT_ROOT / "reports"
HTML_PATH = REPORTS_DIR / "drift_report.html"
SUMMARY_PATH = REPORTS_DIR / "drift_summary.json"

# Nombre de capteurs les plus variables retenus pour un rapport lisible.
TOP_N_SENSORS = 20


def _select_columns(X: pd.DataFrame, top_n: int) -> list[str]:
    """Sélectionne les capteurs les plus informatifs (variance décroissante)."""
    variances = X.var(numeric_only=True).sort_values(ascending=False)
    return variances.head(top_n).index.tolist()


def build_drift_report(top_n: int = TOP_N_SENSORS, html_path: Path = HTML_PATH) -> dict:
    """Construit le rapport de drift et retourne un résumé."""
    data = load_features()
    df = data.X.copy()
    df["_measured_at"] = data.meta["measured_at"].to_numpy()
    df = df.sort_values("_measured_at").drop(columns="_measured_at").reset_index(drop=True)

    cols = _select_columns(df, top_n)
    mid = len(df) // 2
    reference = df.iloc[:mid][cols]
    current = df.iloc[mid:][cols]

    report = Report(metrics=[DataDriftPreset()])
    report.run(reference_data=reference, current_data=current)

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    report.save_html(str(html_path))

    result = report.as_dict()["metrics"][0]["result"]
    summary = {
        "n_columns": int(result["number_of_columns"]),
        "n_drifted_columns": int(result["number_of_drifted_columns"]),
        "share_drifted_columns": float(result["share_of_drifted_columns"]),
        "dataset_drift": bool(result["dataset_drift"]),
        "reference_rows": int(len(reference)),
        "current_rows": int(len(current)),
    }
    SUMMARY_PATH.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print(f"Rapport de drift : {html_path}")
    print(
        f"  {summary['n_drifted_columns']}/{summary['n_columns']} colonnes dérivées "
        f"({summary['share_drifted_columns']:.0%}) — drift dataset : {summary['dataset_drift']}"
    )
    return summary


if __name__ == "__main__":
    build_drift_report()
