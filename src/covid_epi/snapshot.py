"""Pinned OWID GitHub snapshot used throughout this project."""

OWID_REPO = "owid/covid-19-data"
OWID_COMMIT = "dc00e7296b17ab5548092c9e388b6fac6751f095"
OWID_COMMIT_DATE = "2026-03-23"
LAST_DATA_UPDATE = "2024-08-19"
DATA_END_DATE = "2024-08-14"

RAW_BASE_URL = (
    f"https://raw.githubusercontent.com/{OWID_REPO}/{OWID_COMMIT}/public/data"
)

FILES = {
    "owid-covid-data.csv": {
        "url": f"{RAW_BASE_URL}/owid-covid-data.csv",
        "sha256": "8473d0f0fdf962e1ffbd5b85b18726fc96a49bab109e271186c339725a12b10c",
    },
    "owid-covid-codebook.csv": {
        "url": f"{RAW_BASE_URL}/owid-covid-codebook.csv",
        "sha256": "d7e681ccf6694c0020b3936ef9d28004e0eeb904909fde07494ed9adf756067c",
    },
}
