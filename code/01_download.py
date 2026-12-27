#!/usr/bin/env python3
"""Step 1. Download the SEC Financial Statement Data Sets and log provenance.

Every quarterly ZIP linked from the official SEC landing page is fetched
unchanged into data/raw/. For each file the provenance log records source, URL,
access date, server Last-Modified date (used as the file version), bytes,
SHA-256, row count of each member table, and license.

SEC asks automated users to identify themselves. Set SEC_USER_AGENT to
"Your Name your@email" before running.

Usage: SEC_USER_AGENT="Name email" python scripts/01_download.py
"""
import csv
import datetime as dt
import email.utils
import hashlib
import os
import re
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "sec_quarterly_zips"
LOG = ROOT / "data" / "raw" / "PROVENANCE.csv"
LANDING = "https://www.sec.gov/dera/data/financial-statement-data-sets"
BASE = "https://www.sec.gov"
EXTRA = [("financial-statement-data-sets.pdf", BASE + "/files/financial-statement-data-sets.pdf",
          "SEC Financial Statement Data Sets: field guide (readme)")]
LICENSE = "U.S. Government work; public domain (17 U.S.C. 105); SEC.gov content is free to reuse with attribution"
FIELDS = ["file", "source", "url", "access_date_utc", "file_version_last_modified", "bytes", "sha256",
          "rows_sub", "rows_num", "rows_tag", "rows_pre", "license"]
UA = os.environ.get("SEC_USER_AGENT")


def get(url, dest, tries=4):
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=180) as r, open(str(dest) + ".part", "wb") as f:
                lm = r.headers.get("Last-Modified", "")
                want = r.headers.get("Content-Length")
                while chunk := r.read(1 << 20):
                    f.write(chunk)
            got = os.path.getsize(str(dest) + ".part")
            if want and int(want) != got:
                raise IOError(f"short read {got} of {want}")
            os.replace(str(dest) + ".part", dest)
            return lm
        except Exception as e:  # network errors only; re-raised after the last try
            if k == tries - 1:
                raise
            print("retry", url, e, flush=True)
            time.sleep(5 * (k + 1))


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while b := f.read(1 << 20):
            h.update(b)
    return h.hexdigest()


def rows(p):
    """Data rows per member (newlines minus header)."""
    out = {}
    with zipfile.ZipFile(p) as z:
        for m in ("sub", "num", "tag", "pre"):
            n = 0
            with z.open(f"{m}.txt") as f:
                while b := f.read(1 << 22):
                    n += b.count(b"\n")
            out[f"rows_{m}"] = n - 1
    return out


def main():
    if not UA:
        sys.exit("Set SEC_USER_AGENT='Your Name your@email' first (SEC fair-access policy).")
    RAW.mkdir(parents=True, exist_ok=True)
    html = urllib.request.urlopen(urllib.request.Request(LANDING, headers={"User-Agent": UA}), timeout=60).read().decode()
    links = sorted(set(re.findall(r'href="(/files/[^"]*?/(\d{4}q[1-4])\.zip)"', html)))
    print(len(links), "quarterly files listed by SEC", flush=True)
    done = {}
    if LOG.exists():
        done = {r["file"]: r for r in csv.DictReader(open(LOG))}
    jobs = [(q + ".zip", BASE + u, f"SEC Financial Statement Data Sets, {q[:4]} Q{q[-1]}") for u, q in links] + EXTRA
    for name, url, src in jobs:
        dest = RAW / name
        if dest.exists() and name in done and sha(dest) == done[name]["sha256"]:
            continue
        lm = get(url, dest)
        ver = email.utils.parsedate_to_datetime(lm).date().isoformat() if lm else ""
        rec = dict(file=name, source=src, url=url,
                   access_date_utc=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                   file_version_last_modified=ver, bytes=dest.stat().st_size, sha256=sha(dest), license=LICENSE)
        if name.endswith(".zip"):
            rec.update(rows(dest))
        done[name] = rec
        with open(LOG, "w", newline="") as f:
            w = csv.DictWriter(f, FIELDS)
            w.writeheader()
            w.writerows(done[k] for k in sorted(done))
        print(name, rec["bytes"], rec.get("rows_num", ""), flush=True)
        time.sleep(0.3)


if __name__ == "__main__":
    main()
