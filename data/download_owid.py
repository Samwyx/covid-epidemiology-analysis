#!/usr/bin/env python3
"""Download the pinned OWID COVID-19 CSV and codebook into ``data/raw``.

The OWID GitHub repository is archived and no longer updated. This script
fetches files from a fixed commit so every clone of this project analyses the
same snapshot. Downloads are checked against SHA-256 hashes recorded in
``covid_epi.snapshot``.
"""

from __future__ import annotations

import argparse
import hashlib
import sys
import urllib.error
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from covid_epi.snapshot import FILES, OWID_COMMIT  # noqa: E402

RAW_DIR = REPO_ROOT / "data" / "raw"
CHUNK_SIZE = 1024 * 1024
USER_AGENT = "covid-epidemiology-analysis/0.1 (reproducible OWID snapshot download)"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(CHUNK_SIZE), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download_file(url: str, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = destination.with_suffix(destination.suffix + ".part")
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=120) as response, tmp_path.open(
            "wb"
        ) as out:
            while True:
                chunk = response.read(CHUNK_SIZE)
                if not chunk:
                    break
                out.write(chunk)
    except urllib.error.URLError as exc:
        if tmp_path.exists():
            tmp_path.unlink()
        raise SystemExit(f"Failed to download {url}: {exc}") from exc
    tmp_path.replace(destination)


def ensure_file(name: str, force: bool = False) -> Path:
    meta = FILES[name]
    destination = RAW_DIR / name
    expected = meta["sha256"]

    if destination.exists() and not force:
        actual = sha256_file(destination)
        if actual == expected:
            print(f"OK  {name} already present (sha256 matches)")
            return destination
        print(f"Hash mismatch for existing {name}; re-downloading")

    print(f"GET {meta['url']}")
    download_file(meta["url"], destination)
    actual = sha256_file(destination)
    if actual != expected:
        destination.unlink(missing_ok=True)
        raise SystemExit(
            f"SHA-256 mismatch for {name}: expected {expected}, got {actual}"
        )
    print(f"OK  {name} ({destination.stat().st_size:,} bytes)")
    return destination


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--force",
        action="store_true",
        help="Re-download files even if a matching local copy exists.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    print(f"OWID snapshot commit: {OWID_COMMIT}")
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        ensure_file(name, force=args.force)
    print(f"Files written to {RAW_DIR}")


if __name__ == "__main__":
    main()
