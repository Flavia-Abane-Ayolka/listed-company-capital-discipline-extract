#!/usr/bin/env python3
"""Step 7. Check extracted values against the original 10-K documents on EDGAR.

Draws a random sample of core company-years, stratified by period and company size, downloads each filing's
main 10-K document (the HTML a reader sees, not the XBRL data), and looks for the extracted number, at the
filing's own scale, in a table row whose label fits the item. Before inline XBRL (phased in 2019-2021) the
HTML and the XBRL were separate files, so this is a check across two documents. Result codes:
  match          number found in a row with a fitting label
  components_match  the item is a sum or a derived figure, every part was found in a fitting row, and the parts add up
  number_only    number found in a table, label did not fit the pattern (for manual reading)
  not_found      number not found in any table row (for manual reading)
"""
import hashlib, os, re, sys, time, json, urllib.request
import duckdb
import pandas as pd
import yaml
from lxml import html
from common import CFG, INT, ROOT, TAB, REF, WORK

UA = os.environ.get("SEC_USER_AGENT") or sys.exit("Set SEC_USER_AGENT first.")
CACHE = WORK / "validation_docs"
CACHE.mkdir(exist_ok=True)
N = 120
ITEMS = {"revenue": r"revenue|sales", "ebit": r"operating|operations|before interest|ebit", "capex": r"capital|propert|equipment|plant|vessel|construction|software|fixed assets|drill|oil|expenditure|additions|purchase",
         "assets_close": r"total assets|total\b|liabilities and", "cash_close": r"cash", "equity_close": r"equity|deficit|capital|total|investment", "debt_close": r"debt|notes?|borrow|loan|lease|credit|matur|payable|obligation|debenture|bonds?|financ|commercial paper|mortgage", "income_tax": r"tax", "pretax_income": r"before|income|loss|earnings"}


def get(u):
    for k in range(4):
        try:
            time.sleep(0.15)
            return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=90).read()
        except Exception:
            time.sleep(3 * (k + 1))
    return None


def main_doc(r):
    f = CACHE / f"{r.adsh}.htm"
    if f.exists():
        return f.read_bytes()
    base = f"https://www.sec.gov/Archives/edgar/data/{r.cik}/{r.adsh.replace('-', '')}/"
    ix = get(base + f"{r.adsh}-index.htm")
    if not ix:
        return None
    t = html.fromstring(ix)
    docs = []
    for tr in t.xpath("//table[contains(@class,'tableFile')]//tr[td]"):
        td = [x.text_content().strip() for x in tr.xpath("td")]
        a = tr.xpath("td//a/@href")
        if a:
            docs.append((td[3], a[0].replace("/ix?doc=", "")))
    # the main document, plus exhibit 13 where the financial statements are incorporated by reference
    want = [h for ty, h in docs if ty.upper().startswith(("10-K", "EX-13")) and h.lower().endswith((".htm", ".html", ".txt"))]
    b = b"\n".join(filter(None, (get("https://www.sec.gov" + h) for h in want)))
    f.write_bytes(b)
    return b


def rows(b):
    out = []
    try:
        t = html.fromstring(b)
    except Exception:
        return out
    for tr in t.iter("tr"):
        tx = re.sub(r"\s+", " ", " ".join(tr.itertext()))
        if re.search(r"\d", tx):
            nums = set(re.findall(r"\d[\d,]*(?:\.\d+)?", tx))
            out.append((tx[:160].lower(), nums))
    return out


def forms(v):
    s = set()
    for scale in (1, 1e3, 1e6):
        for d in (0, 1, 2, 3):
            x = abs(v) / scale
            if abs(round(x, d) - x) < 1e-6 * max(1, x) and x >= 0.05:
                s.add(f"{x:,.{d}f}"); s.add(f"{x:.{d}f}")
    return s


X = pd.read_parquet(WORK / "company_year_full.parquet")
C = X[X.in_core_sample].copy()
C["era"] = pd.cut(C.fiscal_year, [2010, 2015, 2020, 2025], labels=["2011-2015", "2016-2020", "2021-2025"])
C["size"] = pd.qcut(C.groupby("fiscal_year").revenue.rank(pct=True), 4, labels=["Q1 smallest", "Q2", "Q3", "Q4 largest"])
T = yaml.safe_load((ROOT / "code" / "config" / "tags.yml").read_text())
DEBT = T["debt_current_sum"] + T["debt_noncurrent_sum"] + T["debt_unclassified_sum"] + T["debt_total"] + [T["debt_current_total"]]
CAPX = T["capex_sum"] + [T["capex_oilgas_fallback"]]


def parts(r, tags, stmt, qtrs):
    """Component lines behind a summed item, from the filer's face statement."""
    q = f"""select distinct n.tag, n.val from '{INT}/pre_*.parquet' p join '{INT}/num_*.parquet' n using (adsh, tag, version)
        where p.adsh='{r.adsh}' and n.adsh='{r.adsh}' and stmt='{stmt}' and n.ddate='{r.cur:%Y%m%d}' and n.qtrs={qtrs} and n.val<>0 and tag in ({", ".join(repr(t) for t in tags)}) order by n.val, n.tag"""
    return [v for _, v in duckdb.sql(q).fetchall()]


# selection by hash, so the sample stays put when other company-years enter or leave the core
C["pick"] = [hashlib.sha256(f"{CFG['seed']}|{a}|{b}".encode()).hexdigest() for a, b in zip(C.cik, C.fiscal_year)]
S = C.sort_values("pick").groupby(["era", "size"], observed=True).head(N // 12)
LL = pd.read_parquet(WORK / "label_lines.parquet")
LL = LL[(LL.stmt == "BS") & (LL.qtrs == 0) & (LL.ddate == LL.cur) & (LL.val > 0)]
res = []
for _, r in S.iterrows():
    R = rows(main_doc(r) or b"")
    for it, lab in ITEMS.items():
        v = r[it]
        if pd.isna(v) or v == 0:
            continue
        if it == "cash_close" and r.cash_close == 0:
            continue
        if (it == "ebit" and r.ebit_source == "derived") or (it == "capex" and r.capex_n_lines > 1) or it == "debt_close":
            c = [r.pretax_income, r.interest_expense] if it == "ebit" else parts(r, CAPX, "CF", 4) if it == "capex" else parts(r, DEBT, "BS", 0) + LL[LL.adsh == r.adsh].val.tolist()
            lab2 = r"interest|before|income|earnings|loss" if it == "ebit" else lab
            hits = [[t for t, n in R if n & forms(x) and re.search(lab2, t)] for x in c]
            adds = abs(sum(c) - v) <= 0.005 * abs(v)
            res.append(dict(cik=r.cik, name=r["name"], fiscal_year=r.fiscal_year, era=r.era, size=r["size"], adsh=r.adsh, item=it, extracted=v,
                            result="components_match" if c and all(hits) and adds else "components_unsettled",
                            matched_row=" + ".join(f"{x:,.0f}" for x in c) + ("" if adds else " (does not add to extracted value)"),
                            filing=f"https://www.sec.gov/Archives/edgar/data/{r.cik}/{r.adsh.replace('-', '')}/{r.adsh}-index.htm"))
            continue
        w = forms(v)
        hit = [t for t, n in R if n & w]
        good = [t for t in hit if re.search(lab, t)]
        res.append(dict(cik=r.cik, name=r["name"], fiscal_year=r.fiscal_year, era=r.era, size=r["size"], adsh=r.adsh, item=it, extracted=v,
                        result="no_document" if not R else "match" if good else "number_only" if hit else "not_found", matched_row=(good or hit or [""])[0][:140],
                        filing=f"https://www.sec.gov/Archives/edgar/data/{r.cik}/{r.adsh.replace('-', '')}/{r.adsh}-index.htm"))
V = pd.DataFrame(res)
f = ROOT / "code" / "config" / "validation_manual_rulings.csv"     # manual reading of every value the search did not settle
V["ruling"], V["note"] = V.result.where(~V.result.isin(["match", "components_match"]), "match").where(V.result.isin(["match", "components_match"]), "unresolved"), ""
if f.exists():
    m = pd.read_csv(f).set_index(["adsh", "item"])
    for i, r in V.iterrows():
        if (r.adsh, r["item"]) in m.index:
            V.loc[i, ["ruling", "note"]] = m.loc[(r.adsh, r["item"]), ["ruling", "note"]].values
V.to_csv(TAB / "validation_against_filings.csv", index=False)
print(V.groupby("item").result.value_counts().unstack(fill_value=0).to_string())
print(V.groupby("era", observed=True).result.value_counts().unstack(fill_value=0).to_string())
print(V[V.ruling != "match"][["name", "fiscal_year", "item", "extracted", "result", "ruling", "matched_row"]].to_string())
