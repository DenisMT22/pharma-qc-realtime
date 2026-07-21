"""Tests d'ingestion : parsing SECOM et génération du corpus CAPA."""

from __future__ import annotations

import pandas as pd

from ingestion.generate_capa_corpus import generate_capa_corpus
from ingestion.load_to_duckdb import _read_labels, _read_sensors


def test_read_sensors_shape_and_names(sample_sensors_file):
    df = _read_sensors(sample_sensors_file)
    assert df.shape == (3, 6)  # obs_id + 5 capteurs
    assert list(df.columns[:2]) == ["obs_id", "sensor_000"]
    assert df["obs_id"].tolist() == [0, 1, 2]


def test_read_sensors_handles_missing_values(sample_sensors_file):
    df = _read_sensors(sample_sensors_file)
    # Deux 'NaN' présents dans la fixture.
    assert df.filter(like="sensor_").isna().sum().sum() == 2


def test_read_labels_parses_quoted_timestamps(sample_labels_file):
    df = _read_labels(sample_labels_file)
    assert df.shape == (3, 4)
    assert df["measured_at"].isna().sum() == 0
    assert df["measured_at"].iloc[0] == pd.Timestamp("2008-07-19 11:55:00")


def test_read_labels_is_fail_mapping(sample_labels_file):
    df = _read_labels(sample_labels_file)
    # label 1 -> is_fail 1 ; label -1 -> is_fail 0
    assert df["is_fail"].tolist() == [0, 1, 0]


def test_generate_capa_corpus_is_deterministic(tmp_path):
    a = generate_capa_corpus(n=18, seed=42, out_dir=tmp_path / "a")
    b = generate_capa_corpus(n=18, seed=42, out_dir=tmp_path / "b")
    assert len(a) == 18
    # Même graine -> mêmes contenus.
    for pa, pb in zip(sorted(a), sorted(b), strict=True):
        assert open(pa, encoding="utf-8").read() == open(pb, encoding="utf-8").read()


def test_generate_capa_corpus_frontmatter(tmp_path):
    paths = generate_capa_corpus(n=3, seed=1, out_dir=tmp_path)
    content = open(paths[0], encoding="utf-8").read()
    assert content.startswith("---")
    for key in ("deviation_id:", "capa_id:", "product:", "severity:"):
        assert key in content
    assert "## Actions correctives" in content
    assert "## Vérification d'efficacité" in content
