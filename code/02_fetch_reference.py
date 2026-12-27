#!/usr/bin/env python3
"""Step 2. Fetch the companion official sources and log provenance.

* Public float from each annual report's cover page (SEC XBRL frames API), used as
  point-in-time evidence that a registrant had publicly held common equity.
* SEC list of tickers and exchanges (current snapshot only), used for one robustness check.
* SEC list of SIC codes, for industry titles.
* Census Bureau concordance, 1987 SIC to 2002 NAICS, used to audit the exclusion mapping.
"""
import csv, datetime as dt, hashlib, json, os, sys, time, urllib.error, urllib.request
import pandas as pd
from common import REF, ROOT

UA = os.environ.get("SEC_USER_AGENT") or sys.exit("Set SEC_USER_AGENT first.")
LOG = ROOT / "data" / "raw" / "PROVENANCE_reference.csv"
PD = "U.S. Government work; public domain (17 U.S.C. 105)"
log = []


def fetch(url):
    for k in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=90) as r:
                return r.read(), r.headers.get("Last-Modified", "")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None, ""
            time.sleep(3 * (k + 1))
    raise IOError(url)


def record(file, source, url, blob, ver, rows):
    log.append(dict(file=file, source=source, url=url, access_date_utc=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                    file_version_last_modified=ver, bytes=len(blob), sha256=hashlib.sha256(blob).hexdigest(), rows=rows, license=PD))


fl = []
for y in range(2009, 2027):
    for q in range(1, 5):
        u = f"https://data.sec.gov/api/xbrl/frames/dei/EntityPublicFloat/USD/CY{y}Q{q}I.json"
        b, v = fetch(u)
        time.sleep(0.15)
        if b is None:
            continue
        d = json.loads(b)["data"]
        fl += [(x["accn"], x["cik"], x["end"], x["val"], f"CY{y}Q{q}I") for x in d]
        record(f"frames/EntityPublicFloat CY{y}Q{q}I", "SEC XBRL frames API, dei:EntityPublicFloat", u, b, v, len(d))
pd.DataFrame(fl, columns=["adsh", "cik", "float_date", "public_float", "frame"]).to_csv(REF / "public_float.csv.gz", index=False)

u = "https://www.sec.gov/files/company_tickers_exchange.json"
b, v = fetch(u)
j = json.loads(b)
t = pd.DataFrame(j["data"], columns=j["fields"])
t.to_csv(REF / "tickers_exchange.csv", index=False)
record("tickers_exchange.csv", "SEC company tickers and exchanges (current snapshot)", u, b, v, len(t))

u = "https://www.sec.gov/search-filings/standard-industrial-classification-sic-code-list"
b, v = fetch(u)
import io
s = max(pd.read_html(io.BytesIO(b)), key=len)
s.columns = ["sic", "office", "title"][: s.shape[1]]
s = s[pd.to_numeric(s.sic, errors="coerce").notna()].copy()
s["sic"] = s.sic.astype(int)
s.to_csv(REF / "sec_sic_codes.csv", index=False)
record("sec_sic_codes.csv", "SEC Standard Industrial Classification code list", u, b, v, len(s))

u = "https://www.census.gov/naics/concordances/1987_SIC_to_2002_NAICS.xls"
b, v = fetch(u)
(REF / "1987_SIC_to_2002_NAICS.xls").write_bytes(b)
c = pd.read_excel(io.BytesIO(b), dtype=str)
record("1987_SIC_to_2002_NAICS.xls", "U.S. Census Bureau concordance, 1987 SIC to 2002 NAICS", u, b, v, len(c))
print(c.head(4).to_string()); print(s.head(3)); print(len(fl), "float facts")
with open(LOG, "w", newline="") as f:
    w = csv.DictWriter(f, log[0].keys()); w.writeheader(); w.writerows(log)
