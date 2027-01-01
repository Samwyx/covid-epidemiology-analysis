"""Tests for data loading helpers that do not require the large CSV."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from covid_epi.io import EXPECTED_N_COLUMNS, country_rows, load_owid
from covid_epi.snapshot import FILES, OWID_COMMIT, RAW_BASE_URL


def test_snapshot_urls_are_pinned_to_commit():
    assert OWID_COMMIT in RAW_BASE_URL
    for meta in FILES.values():
        assert OWID_COMMIT in meta["url"]
        assert meta["url"].startswith("https://raw.githubusercontent.com/owid/covid-19-data/")
        assert len(meta["sha256"]) == 64


def test_country_rows_drops_owid_aggregates():
    df = pd.DataFrame(
        {
            "iso_code": ["USA", "OWID_WRL", "FRA", "OWID_EUR"],
            "location": ["United States", "World", "France", "Europe"],
        }
    )
    countries = country_rows(df)
    assert list(countries["iso_code"]) == ["USA", "FRA"]


def test_load_owid_missing_file(tmp_path: Path):
    missing = tmp_path / "missing.csv"
    with pytest.raises(FileNotFoundError, match="download_owid"):
        load_owid(missing)


def test_load_owid_rejects_wrong_column_count(tmp_path: Path):
    path = tmp_path / "tiny.csv"
    pd.DataFrame({"iso_code": ["USA"], "date": ["2020-01-01"]}).to_csv(path, index=False)
    with pytest.raises(ValueError, match=str(EXPECTED_N_COLUMNS)):
        load_owid(path)
