"""Shared paths and helpers."""
import json
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "raw"                 # what the Archive holds; see docs/ARCHIVE_README.md
RAW = DATA / "sec_quarterly_zips"            # SEC's own files, 5.7 GB; only needed for steps 1 and 3
INT = DATA / "sec_extract"                   # annual-report rows kept from them (in the Archive)
REF = DATA / "reference"
WORK = ROOT / "data" / "work"                # intermediate files, rebuilt by step 4
OUT = ROOT / "data" / "processed"
TAB = OUT
PAPER = ROOT / "paper"
FIG = PAPER / "figures"
for p in (RAW, REF, INT, WORK, OUT, FIG):
    p.mkdir(parents=True, exist_ok=True)
CFG = yaml.safe_load((ROOT / "code" / "config" / "config.yml").read_text())
COI = yaml.safe_load((ROOT / "code" / "config" / "coi_exclusions.yml").read_text())


def company_year():
    """The company-year file: whole if step 5 or the Archive supplied it, else joined from the parts kept on GitHub."""
    import pandas as pd
    f = OUT / "company_year.csv"
    parts = [f] if f.exists() else sorted(OUT.glob("company_year_*.csv.gz"))
    return pd.concat([pd.read_csv(p, low_memory=False) for p in parts], ignore_index=True)


def in_ranges(sic, ranges):
    return any(a <= sic <= b for a, b in ranges)


def dump_json(obj, path):
    Path(path).write_text(json.dumps(obj, indent=1, default=float))
