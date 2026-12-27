"""Shared paths and helpers."""
import json
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
REF = ROOT / "data" / "reference"
INT = ROOT / "data" / "interim"
OUT = ROOT / "data" / "processed"
TAB = ROOT / "outputs" / "tables"
FIG = ROOT / "outputs" / "figures"
for p in (RAW, REF, INT, OUT, TAB, FIG):
    p.mkdir(parents=True, exist_ok=True)
CFG = yaml.safe_load((ROOT / "config" / "config.yml").read_text())
COI = yaml.safe_load((ROOT / "config" / "coi_exclusions.yml").read_text())


def in_ranges(sic, ranges):
    return any(a <= sic <= b for a, b in ranges)


def dump_json(obj, path):
    Path(path).write_text(json.dumps(obj, indent=1, default=float))
