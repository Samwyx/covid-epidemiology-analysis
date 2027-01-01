"""Load the pinned OWID COVID-19 snapshot from ``data/raw``."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = REPO_ROOT / "data" / "raw"
RAW_DATA_PATH = RAW_DIR / "owid-covid-data.csv"
CODEBOOK_PATH = RAW_DIR / "owid-covid-codebook.csv"

EXPECTED_N_COLUMNS = 67


def load_owid(path: Path | str | None = None, parse_dates: bool = True) -> pd.DataFrame:
    """Read ``owid-covid-data.csv`` and optionally parse the ``date`` column.

    Parameters
    ----------
    path:
        CSV path. Defaults to ``data/raw/owid-covid-data.csv``.
    parse_dates:
        If True, convert ``date`` to datetime.

    Raises
    ------
    FileNotFoundError
        If the snapshot has not been downloaded yet.
    ValueError
        If the file does not have the expected 67 columns.
    """
    csv_path = Path(path) if path is not None else RAW_DATA_PATH
    if not csv_path.exists():
        raise FileNotFoundError(
            f"{csv_path} not found. Run `python data/download_owid.py` first."
        )

    df = pd.read_csv(csv_path, parse_dates=["date"] if parse_dates else None)
    if df.shape[1] != EXPECTED_N_COLUMNS:
        raise ValueError(
            f"Expected {EXPECTED_N_COLUMNS} columns in {csv_path.name}, "
            f"found {df.shape[1]}."
        )
    return df


def load_codebook(path: Path | str | None = None) -> pd.DataFrame:
    """Read the OWID codebook that documents each column."""
    csv_path = Path(path) if path is not None else CODEBOOK_PATH
    if not csv_path.exists():
        raise FileNotFoundError(
            f"{csv_path} not found. Run `python data/download_owid.py` first."
        )
    return pd.read_csv(csv_path)


def country_rows(df: pd.DataFrame) -> pd.DataFrame:
    """Keep ISO country/territory rows and drop OWID aggregates.

    OWID-defined regions (World, continents, income groups) use ``iso_code``
    values that start with ``OWID_``. Those rows are useful for global totals
    but should not be mixed into country-level rate comparisons.
    """
    iso = df["iso_code"].astype("string")
    return df.loc[~iso.str.startswith("OWID_", na=False)].copy()
