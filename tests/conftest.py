"""Fixtures partagées pour la suite de tests."""

from __future__ import annotations

from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent / "fixtures"
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DUCKDB_PATH = PROJECT_ROOT / "data" / "warehouse" / "pharma_qc.duckdb"


@pytest.fixture
def sample_sensors_file() -> Path:
    return FIXTURES / "sample_secom.data"


@pytest.fixture
def sample_labels_file() -> Path:
    return FIXTURES / "sample_secom_labels.data"


@pytest.fixture
def duckdb_path() -> Path:
    return DUCKDB_PATH
