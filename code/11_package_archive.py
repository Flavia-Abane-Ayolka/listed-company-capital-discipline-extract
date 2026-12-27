#!/usr/bin/env python3
"""Step 11. Build the Archive deposit for Zenodo, checking every logged fingerprint first.

The Archive holds the annual-report rows taken from the SEC quarterly files, the reference files as downloaded, the
company-year file and the provenance logs. Unzipped into data/raw/, it lets steps 4 onward run without any SEC download.
Financial statement rows of companies removed under the conflict-of-interest rule are left out; their filing index rows
stay so the exclusion counts can be reproduced.
"""
import hashlib
import shutil
import zipfile
import duckdb
import pandas as pd
from common import COI, DATA, INT, OUT, RAW, REF, ROOT

NAME = "listed-company-capital-discipline-archive-2026-12-27"
REL = ROOT / "release" / NAME


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


(REL / "sec_extract").mkdir(parents=True, exist_ok=True)
(REL / "reference").mkdir(exist_ok=True)
L = ["Archive check, " + pd.Timestamp.now(tz="UTC").strftime("%Y-%m-%d %H:%M UTC"), ""]
P = pd.read_csv(DATA / "PROVENANCE.csv")
ok = sum((RAW / r.file).exists() and sha(RAW / r.file) == r.sha256 for r in P.itertuples())
L.append(f"SEC files whose SHA-256 matches the provenance log (71 quarterly files and the field guide): {ok} of {len(P)}")
assert ok == len(P), "a quarterly file is missing or differs from the log"

con = duckdb.connect()
con.execute("set memory_limit='9GB'; set threads=2")
rng = " or ".join(f"sic between {a} and {b}" for a, b in (v["sic"] for v in COI["sic_ranges"].values()))
named = ", ".join(str(c["cik"]) for c in COI["excluded_companies"]) or "-1"
con.execute(f"create table sub as select * from '{INT}/sub_*.parquet'")
con.execute(f"create table gone as select adsh from sub where cik in (select cik from sub where {rng}) or cik in ({named})")
opt = "(format parquet, compression zstd, compression_level 19, row_group_size 500000)"
con.execute(f"copy (select * from sub order by src, adsh) to '{REL}/sec_extract/sub_all.parquet' {opt}")
for k in ("num", "pre"):
    con.execute(f"copy (select * from '{INT}/{k}_*.parquet' anti join gone using (adsh) order by adsh, tag) to '{REL}/sec_extract/{k}_all.parquet' {opt}")
    a, b = (con.execute(f"select count(*) from '{x}'").fetchone()[0] for x in (f"{INT}/{k}_*.parquet", f"{REL}/sec_extract/{k}_all.parquet"))
    c = con.execute(f"select count(*) from '{INT}/{k}_*.parquet' semi join gone using (adsh)").fetchone()[0]
    assert a == b + c
    L.append(f"{k} rows: {a:,} extracted = {b:,} in this archive + {c:,} left out under the conflict-of-interest rule")
n, m = con.execute("select count(*) from sub").fetchone()[0], con.execute("select count(*) from gone").fetchone()[0]
L.append(f"sub rows (filing index, all kept): {n:,}; filings without statement rows here: {m:,}")
for f in sorted(REF.iterdir()):
    shutil.copy(f, REL / "reference")
for f in ("PROVENANCE.csv", "PROVENANCE_reference.csv"):
    shutil.copy(DATA / f, REL)
shutil.copy(OUT / "company_year.csv", REL)
L.append(f"company_year.csv rows: {sum(1 for _ in open(OUT / 'company_year.csv', encoding='utf-8')) - 1:,}")
(REL / "ARCHIVE_CHECK.txt").write_text("\n".join(L) + "\n")
shutil.copy(REL / "ARCHIVE_CHECK.txt", DATA)
shutil.copy(ROOT / "docs" / "ARCHIVE_README.md", REL / "README.md")
shutil.copy(ROOT / "docs" / "CODEBOOK.md", REL)
files = sorted(p for p in REL.rglob("*") if p.is_file() and p.name != "SHA256SUMS.txt")
(REL / "SHA256SUMS.txt").write_text("".join(f"{sha(p)}  {p.relative_to(REL)}\n" for p in files))
with zipfile.ZipFile(REL.with_suffix(".zip"), "w", zipfile.ZIP_DEFLATED) as z:
    for p in files + [REL / "SHA256SUMS.txt"]:
        z.write(p, p.relative_to(REL))
print("\n".join(L), f"\n{REL.name}.zip: {REL.with_suffix('.zip').stat().st_size/1e6:.1f} MB")
