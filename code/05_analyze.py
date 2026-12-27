#!/usr/bin/env python3
"""Step 5. Industry distributions, benchmarks, association checks and robustness.

Writes data/processed/*.csv and paper/stats.json. Every number quoted in
the technical note is read from these files. Cells with fewer than min_cell_companies are suppressed.
"""
import json
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from common import CFG, COI, INT, OUT, REF, ROOT, TAB, dump_json, WORK

rng = np.random.default_rng(CFG["seed"])
MINN, B = CFG["min_cell_companies"], CFG["bootstrap_reps"]
X = pd.read_parquet(WORK / "company_year_full.parquet")
D = pd.read_parquet(WORK / "filing_level.parquet")
w0, w1 = CFG["benchmark_window"]
Q = [.10, .25, .50, .75, .90]
S = {}

DIV = [(1, 9, "A Agriculture, forestry, fishing"), (10, 14, "B Mining"), (15, 17, "C Construction"), (20, 39, "D Manufacturing"),
       (40, 49, "E Transportation, communications, utilities"), (50, 51, "F Wholesale trade"), (70, 89, "I Services")]
X["division"] = X.sic2.map(lambda s: next((n for a, b, n in DIV if a <= s <= b), None))
SIC2 = {1: "Agricultural production, crops", 2: "Agricultural production, livestock", 7: "Agricultural services", 8: "Forestry", 9: "Fishing, hunting, trapping",
        10: "Metal mining", 12: "Coal mining", 13: "Oil and gas extraction", 14: "Nonmetallic minerals mining", 15: "Building construction", 16: "Heavy construction",
        17: "Special trade contractors", 21: "Tobacco products", 22: "Textile mill products", 23: "Apparel", 24: "Lumber and wood products", 25: "Furniture and fixtures",
        26: "Paper and allied products", 27: "Printing and publishing", 28: "Chemicals and pharmaceuticals", 29: "Petroleum refining", 30: "Rubber and plastics", 31: "Leather products",
        32: "Stone, clay, glass, concrete", 33: "Primary metals", 34: "Fabricated metal products", 35: "Industrial machinery and computers", 36: "Electronic and electrical equipment",
        37: "Transportation equipment", 38: "Instruments and related products", 39: "Miscellaneous manufacturing", 40: "Railroad transportation", 41: "Local passenger transit",
        42: "Trucking and warehousing", 44: "Water transportation", 45: "Air transportation", 46: "Pipelines, except natural gas", 47: "Transportation services", 48: "Communications",
        49: "Electric, gas, sanitary services", 50: "Wholesale, durable goods", 51: "Wholesale, nondurable goods", 70: "Hotels and lodging", 72: "Personal services", 73: "Business services and software",
        75: "Auto repair, services, parking", 76: "Miscellaneous repair", 78: "Motion pictures", 79: "Amusement and recreation", 80: "Health services", 81: "Legal services", 82: "Educational services",
        83: "Social services", 84: "Museums, gardens", 86: "Membership organizations", 87: "Engineering, research, management services", 89: "Miscellaneous services"}
SIC3 = {131: "Crude petroleum and natural gas", 138: "Oil and gas field services", 283: "Drugs", 284: "Soap, cleaners, toilet goods", 348: "Ordnance and accessories", 353: "Construction and related machinery",
        357: "Computer and office equipment", 366: "Communications equipment", 367: "Electronic components and semiconductors", 371: "Motor vehicles and equipment", 372: "Aircraft and parts",
        373: "Ship and boat building", 376: "Guided missiles and space vehicles", 381: "Search and navigation equipment", 382: "Measuring and controlling devices", 384: "Medical instruments and supplies",
        481: "Telephone communications", 491: "Electric services", 493: "Combination utility services", 737: "Computer programming and data processing", 871: "Engineering and architectural services", 873: "Research and testing services"}
DEF3 = [348, 366, 367, 372, 373, 376, 381, 737, 871, 873]
X["major_group"] = X.sic2.map(SIC2)
AD3 = [348, 372, 373, 376, 381]
METR = ["capex_intensity", "roic", "roic_pretax", "nopat_margin", "capital_turnover", "capex_to_dep"]


def boot_med(v):
    if len(v) < MINN:
        return np.nan, np.nan
    m = np.median(v[rng.integers(0, len(v), (B, len(v)))], axis=1)
    return np.quantile(m, .025), np.quantile(m, .975)


def bench(df, by, metrics=METR, ci=True):
    """Company is the unit: each company contributes its median over the window."""
    rows = []
    for g, d in df.groupby(by):
        for m in metrics:
            v = d.dropna(subset=[m]).groupby("cik")[m].median()
            r = dict(group=g, metric=m, companies=len(v), company_years=int(d[m].notna().sum()))
            if len(v) >= MINN:
                r.update({f"p{int(q*100)}": v.quantile(q) for q in Q})
                r["mean_winsorized"] = v.clip(*v.quantile(CFG["winsor"])).mean()
                if ci:
                    r["median_ci_low"], r["median_ci_high"] = boot_med(v.to_numpy())
                e = d.dropna(subset=[m])
                if m == "capex_intensity":
                    r["aggregate_ratio"] = e.capex.sum() / e.revenue.sum()
                if m == "roic":
                    r["aggregate_ratio"] = e.nopat.sum() / e.avg_ic_net.sum()
                if m == "roic_pretax":
                    r["aggregate_ratio"] = e.ebit.sum() / e.avg_ic_net.sum()
                r["suppressed"] = False
            else:
                r["suppressed"] = True
            rows.append(r)
    return pd.DataFrame(rows)


# ---- coverage by year: evidence for the study period ------------------------------------------------
c = D[D.form.isin(CFG["forms_primary"]) & ~D.sic.between(6000, 6999) & D.sic.notna()]
R = [v["sic"] for v in COI["sic_ranges"].values()]
gone = set(D[np.logical_or.reduce([D.sic.between(a, b).fillna(False).astype(bool) for a, b in R])].cik) | {int(k["cik"]) for k in COI["excluded_companies"]}
c = c[~c.cik.isin(gone)]     # the same company-level rule as step 4
c = c[(c.revenue >= CFG["min_revenue_usd"]) & (c.public_float > 0)].drop_duplicates(["cik", "fiscal_year"])
cov = c.groupby("fiscal_year").agg(companies=("cik", "nunique"), with_capex=("capex", "count"), with_prior_balance_sheet=("pri", "count"),
                                   median_assets_musd=("assets_close", lambda v: v.median() / 1e6), aggregate_revenue_busd=("revenue", lambda v: v.sum() / 1e9)).reset_index()
cov["in_study_period"] = cov.fiscal_year.between(*CFG["study_years"])
cov.to_csv(TAB / "coverage_by_year.csv", index=False)

# ---- benchmarks -------------------------------------------------------------------------------------------
W = X[X.fiscal_year.between(w0, w1)]
titles = pd.read_csv(REF / "sec_sic_codes.csv")
out = []
for lab, df in ((f"{w0}-{w1}", W), (f"{CFG['study_years'][0]}-{CFG['study_years'][1]}", X)):
    for lev, col in (("all", None), ("division", "division"), ("major_group_sic2", "sic2"), ("industry_group_sic3", "sic3")):
        t = bench(df.assign(_a="All industries in scope"), "_a") if col is None else bench(df, col)
        t.insert(0, "level", lev)
        t.insert(0, "window", lab)
        out.append(t)
    # Aerospace and defense-related SIC groups pooled, because most are too small to report alone.
    # These codes describe products, not customers: they are not a list of defense contractors.
    t = bench(df[df.sic3.isin(AD3)].assign(_a="SIC 348, 372, 373, 376, 381 pooled"), "_a")
    t.insert(0, "level", "aerospace_defense_related_pool")
    t.insert(0, "window", lab)
    out.append(t)
bm = pd.concat(out)
nm = {**{("major_group_sic2", k): v for k, v in SIC2.items()}, **{("industry_group_sic3", k): v for k, v in SIC3.items()}}


def title(l, g):
    if l == "industry_group_sic3" and (l, g) not in nm:
        t = titles[titles.sic // 10 == g]
        return t.sort_values("sic").title.iloc[0].title() + (" (and related)" if len(t) > 1 else "") if len(t) else ""
    return nm.get((l, g), str(g))


bm.insert(3, "title", [title(l, g) for l, g in zip(bm.level, bm.group)])
bm.to_csv(OUT / "industry_benchmarks.csv", index=False)

yr = []
for lev, col in (("all", None), ("division", "division"), ("major_group_sic2", "sic2")):
    for (g, y), d in X.assign(_a="All industries in scope").groupby([col or "_a", "fiscal_year"]):
        for m in METR:
            v = d[m].dropna()
            r = dict(level=lev, group=g, title=title(lev, g), fiscal_year=y, metric=m, companies=len(v), suppressed=len(v) < MINN)
            if len(v) >= MINN:
                r.update({f"p{int(q*100)}": v.quantile(q) for q in Q})
            yr.append(r)
yr = pd.DataFrame(yr)
yr.to_csv(OUT / "industry_year_percentiles.csv", index=False)

# ---- association, described and not assumed ------------------------------------------------------------------
C = X[X.in_core_sample].copy()
cw = C[C.fiscal_year.between(w0, w1)]


def comp(df, a="capex_intensity", b="roic"):
    return df.groupby("cik").agg(a=(a, "median"), b=(b, "median"), sic2=("sic2", "last"))


def within(z, col="sic2", minimum=MINN):
    z = z[z.groupby(col).a.transform("size") >= minimum].copy()
    for k in "ab":
        z[k + "r"] = z.groupby(col)[k].rank(pct=True)
    return z


def rho_ci(z, a, b):
    r = spearmanr(z[a], z[b]).statistic
    A, Bv = z[a].to_numpy(), z[b].to_numpy()
    bs = [spearmanr(A[i], Bv[i]).statistic for i in rng.integers(0, len(z), (B, len(z)))]
    return r, *np.quantile(bs, [.025, .975])


ass = []


def add(name, z, a="a", b="b", unit="companies"):
    r, l, h = rho_ci(z, a, b)
    ass.append(dict(test=name, spearman_rho=r, ci_low=l, ci_high=h, n=len(z), unit=unit))


z = comp(cw)
add(f"Across companies, all industries pooled, {w0}-{w1}", z)
zi = within(z)
add(f"Across companies, ranked inside SIC major group, {w0}-{w1}", zi, "ar", "br")
add(f"Same, profitable companies only (median ROIC above 0)", within(z[z.b > 0]), "ar", "br")
add("Same, revenue of at least $1 billion", within(comp(cw[cw.revenue >= 1e9])), "ar", "br")
add("Same, full study period", within(comp(C)), "ar", "br")
add("Same, ROIC on opening capital", within(comp(cw.dropna(subset=["roic_opening_capital"]), b="roic_opening_capital")), "ar", "br")
add("Same, capital expenditure over depreciation instead of revenue", within(comp(cw.dropna(subset=["capex_to_dep"]), a="capex_to_dep")), "ar", "br")
add("Same, ROIC excluding goodwill and intangibles", within(comp(cw.dropna(subset=["roic_ex_goodwill"]), b="roic_ex_goodwill")), "ar", "br")
ind = cw.groupby(["sic2", "cik"])[["capex_intensity", "roic"]].median().groupby("sic2").agg(a=("capex_intensity", "median"), b=("roic", "median"), n=("roic", "size"))
add("Across industry medians (SIC major groups with 10 or more companies)", ind[ind.n >= MINN], unit="industries")
# within company over time: company-demeaned, industry-year-demeaned winsorized values; interval from resampling companies
P = C[C.groupby("cik").fiscal_year.transform("size") >= 5].copy()
for k in ("capex_intensity", "roic"):
    v = P[k].clip(*P[k].quantile([.01, .99]))
    v = v - v.groupby([P.sic2, P.fiscal_year]).transform("mean")
    P[k + "_d"] = v - v.groupby(P.cik).transform("mean")
P = P.sort_values(["cik", "fiscal_year"])
nx = P[["cik", "fiscal_year", "roic_d"]].assign(fiscal_year=lambda x: x.fiscal_year - 1).rename(columns={"roic_d": "next"})
P = P.merge(nx, on=["cik", "fiscal_year"], how="left")


def cluster(z, a, b, name, reps=300):
    z = z.dropna(subset=[a, b])
    idx = {k: v for k, v in enumerate(z.groupby("cik").indices.values())}
    A, Bv = z[a].to_numpy(), z[b].to_numpy()
    bs = []
    for _ in range(reps):
        i = np.concatenate([idx[k] for k in rng.integers(0, len(idx), len(idx))])
        bs.append(spearmanr(A[i], Bv[i]).statistic)
    ass.append(dict(test=name, spearman_rho=spearmanr(A, Bv).statistic, ci_low=np.quantile(bs, .025), ci_high=np.quantile(bs, .975), n=len(z), unit="company-years"))


cluster(P, "capex_intensity_d", "roic_d", "Inside companies over time, same year")
cluster(P, "capex_intensity_d", "next", "Inside companies over time, ROIC one year later")
ass = pd.DataFrame(ass)
ass.to_csv(TAB / "association.csv", index=False)

perind = []
for g, d in z.groupby("sic2"):
    if len(d) >= 30:
        r, l, h = rho_ci(d, "a", "b")
        perind.append(dict(sic2=g, title=SIC2[g], companies=len(d), spearman_rho=r, ci_low=l, ci_high=h))
pd.DataFrame(perind).to_csv(TAB / "association_by_industry.csv", index=False)

zi["quintile"] = np.ceil(zi.ar * 5).clip(1, 5).astype(int)
qt = zi.groupby("quintile").agg(companies=("b", "size"), median_capex_intensity=("a", "median"), roic_p25=("b", lambda v: v.quantile(.25)), roic_median=("b", "median"),
                                roic_p75=("b", lambda v: v.quantile(.75)), share_negative_roic=("b", lambda v: (v < 0).mean())).reset_index()
qci = [boot_med(zi[zi.quintile == k].b.to_numpy()) for k in qt.quintile]
qt["median_ci_low"], qt["median_ci_high"] = [c[0] for c in qci], [c[1] for c in qci]
qt.to_csv(TAB / "roic_by_capex_quintile.csv", index=False)

# ---- robustness ----------------------------------------------------------------------------------------------------
base = W.groupby(["sic2", "cik"])[["capex_intensity", "roic"]].median()
bi = base.groupby("sic2").agg(["median", "count"])
rob = []


def vary(name, df, m, ref):
    v = df.dropna(subset=[m]).groupby("cik")[m].median()
    g = df.dropna(subset=[m]).groupby(["sic2", "cik"])[m].median().groupby("sic2").agg(["median", "count"])
    j = g[g["count"] >= MINN].join(bi[ref][bi[ref]["count"] >= MINN], rsuffix="_ref", how="inner")
    rob.append(dict(measure=ref, variant=name, companies=len(v), p25=v.quantile(.25), median=v.median(), p75=v.quantile(.75), industries=len(j),
                    industry_rank_correlation=spearmanr(j["median"], j["median_ref"]).statistic, largest_industry_median_change=(j["median"] - j["median_ref"]).abs().max()))


vary("Baseline", W, "capex_intensity", "capex_intensity")
vary("No capital expenditure line treated as zero", W, "capex_intensity_zero_filled", "capex_intensity")
vary("Capitalized software added", W, "capex_intensity_with_software", "capex_intensity")
vary("Standard tags only (no label matching)", W[W.capex_source == "standard"], "capex_intensity", "capex_intensity")
vary("Public float of at least $75 million", W[W.public_float >= 75e6], "capex_intensity", "capex_intensity")
vary("On NYSE, Nasdaq or Cboe today", W[W.exchange_listed_now], "capex_intensity", "capex_intensity")
vary("Excluding fiscal year 2021", W[W.fiscal_year != 2021], "capex_intensity", "capex_intensity")
vary("Baseline", W, "roic", "roic")
vary("Pretax", W, "roic_pretax", "roic")
vary("Cash left in invested capital", W, "roic_gross_cash", "roic")
vary("Operating approach (assets less cash less operating current liabilities)", W, "roic_operating_approach", "roic")
vary("Goodwill and intangibles removed", W, "roic_ex_goodwill", "roic")
vary("Effective tax rate, limited to 0-50%", W, "roic_effective_tax", "roic")
vary("Opening instead of average capital", W, "roic_opening_capital", "roic")
vary("Reported operating income only", W[W.ebit_source == "reported"], "roic", "roic")
vary("Public float of at least $75 million", W[W.public_float >= 75e6], "roic", "roic")
vary("On NYSE, Nasdaq or Cboe today", W[W.exchange_listed_now], "roic", "roic")
vary("Excluding fiscal year 2021", W[W.fiscal_year != 2021], "roic", "roic")

# restatement check: first-reported value against the comparative printed one year later
N = D[D.form.isin(CFG["forms_primary"])].sort_values("filed").drop_duplicates(["cik", "cur"])[["cik", "pri", "prior_revenue", "prior_ebit", "prior_capex", "assets_open", "ic_net_open"]]
N = N.rename(columns={"pri": "cur", "assets_open": "later_assets", "ic_net_open": "later_ic"})
Y = X[X.ebit_source != "derived"].drop(columns=["prior_revenue", "prior_ebit", "prior_capex"]).merge(N, on=["cik", "cur"], how="inner")
rs = []
for a, b, n in (("revenue", "prior_revenue", "Revenue"), ("ebit", "prior_ebit", "Operating income"), ("capex", "prior_capex", "Capital expenditure"), ("assets_close", "later_assets", "Total assets")):
    k = (Y[Y.capex_source == "standard"] if a == "capex" else Y).dropna(subset=[a, b])
    d = (k[b] - k[a]).abs() / k[a].abs().replace(0, np.nan)
    rs.append(dict(item=n, pairs=len(k), changed_over_0_5pct=(d > .005).mean(), changed_over_5pct=(d > .05).mean(), changed_over_25pct=(d > .25).mean()))
pd.DataFrame(rs).to_csv(TAB / "restatement_check.csv", index=False)
Y["roic_later"] = np.where((Y.later_ic + Y.ic_net_open) / 2 >= CFG["min_avg_invested_capital_usd"],
                           (Y.prior_ebit - Y.statutory_rate * Y.prior_ebit.clip(lower=0)) / ((Y.later_ic + Y.ic_net_open) / 2), np.nan)
Y.loc[Y.debt_undetected, "roic_later"] = np.nan
Y["ci_later"] = Y.prior_capex / Y.prior_revenue
YW = Y[Y.fiscal_year.between(w0, w1)]
vary("Values as restated in the next annual report", YW, "ci_later", "capex_intensity")
vary("Same companies and years, first-reported values", YW[YW.ci_later.notna()], "capex_intensity", "capex_intensity")
vary("Values as restated in the next annual report", YW, "roic_later", "roic")
vary("Same companies and years, first-reported values", YW[YW.roic_later.notna()], "roic", "roic")
rob = pd.DataFrame(rob).sort_values("measure", kind="stable")
rob.to_csv(TAB / "robustness.csv", index=False)

# who drops out of ROIC
W2 = W.assign(no_roic=W.roic.isna(), low_ic=W.avg_ic_net < CFG["min_avg_invested_capital_usd"])
dr = W2.groupby("sic2").agg(company_years=("cik", "size"), share_without_roic=("no_roic", "mean"), share_low_capital=("low_ic", "mean")).reset_index()
dr["title"] = dr.sic2.map(SIC2)
dr[dr.company_years >= 50].sort_values("share_without_roic", ascending=False).to_csv(TAB / "roic_missing_by_industry.csv", index=False)

# ---- public dataset -----------------------------------------------------------------------------------------------------
X["filing_url"] = "https://www.sec.gov/Archives/edgar/data/" + X.cik.astype(str) + "/" + X.adsh.str.replace("-", "") + "/" + X.adsh + "-index.htm"
X["period_end"] = X.period.dt.strftime("%Y-%m-%d")
X["filed_date"] = X.filed.dt.strftime("%Y-%m-%d")
cols = ["cik", "name", "fiscal_year", "period_end", "filed_date", "adsh", "form", "filing_url", "src", "sic", "sic2", "major_group", "sic3", "division", "public_float", "exchange_listed_now",
        "revenue", "revenue_tag", "ebit", "ebit_source", "statutory_rate", "nopat", "capex", "capex_source", "capex_n_lines", "capex_line_absent", "software_capex", "dep_amort", "interest_expense",
        "pretax_income", "income_tax", "net_income", "cfo", "rd_expense", "assets_close", "assets_open", "cash_close", "cash_open", "sti_close", "sti_open", "debt_close", "debt_open", "debt_found_close",
        "equity_close", "equity_open", "mezz_close", "mezz_open", "ppe_net_close", "ppe_net_open", "goodwill_intang_close", "goodwill_intang_open", "avg_ic_net", "avg_ic_gross", "avg_ic_oper",
        "capex_intensity", "capex_intensity_zero_filled", "capex_intensity_with_software", "capex_to_dep", "capex_to_avg_ppe", "roic", "roic_pretax", "roic_gross_cash", "roic_operating_approach",
        "roic_ex_goodwill", "roic_effective_tax", "roic_opening_capital", "nopat_margin", "capital_turnover", "debt_undetected", "in_core_sample"]
P2 = X[cols].rename(columns={"src": "source_quarter"}).sort_values(["cik", "fiscal_year"])
fcol = [k for k in P2 if P2[k].dtype == float and (k.startswith(("capex_int", "capex_to", "roic", "nopat_m", "capital_t", "statutory")))]
P2[fcol] = P2[fcol].round(6)
P2.to_csv(OUT / "company_year.csv", index=False)
for a, b in ((2011, 2015), (2016, 2020), (2021, 2025)):     # the same rows in three parts, small enough for GitHub
    P2[P2.fiscal_year.between(a, b)].to_csv(OUT / f"company_year_{a}_{b}.csv.gz", index=False, compression={"method": "gzip", "mtime": 0})

# ---- headline statistics --------------------------------------------------------------------------------------------------
a = bm[(bm.level == "all")]
att = pd.read_csv(TAB / "attrition.csv")
S["window"] = f"{w0}-{w1}"
S["n_company_years"], S["n_companies"] = int(len(X)), int(X.cik.nunique())
S["n_core_company_years"], S["n_core_companies"] = int(len(C)), int(C.cik.nunique())
S["columns"] = len(P2.columns)
S["ad_pool"] = {r.metric: {k: r[k] for k in ("companies", "p25", "p50", "p75", "median_ci_low", "median_ci_high", "aggregate_ratio")} for _, r in bm[(bm.level == "aerospace_defense_related_pool") & (bm.window == f"{w0}-{w1}")].iterrows()}
S["overall"] = {f"{r.window}|{r.metric}": {k: r[k] for k in ("companies", "company_years", "p10", "p25", "p50", "p75", "p90", "median_ci_low", "median_ci_high", "aggregate_ratio")} for _, r in a.iterrows()}
g = bm[(bm.level == "major_group_sic2") & (bm.window == S["window"]) & ~bm.suppressed.astype(bool)]
S["n_industries_reported"] = int(g[g.metric == "roic"].shape[0])
S["n_sic3_reported"] = int(bm[(bm.level == "industry_group_sic3") & (bm.window == S["window"]) & (bm.metric == "roic") & ~bm.suppressed.astype(bool)].shape[0])
S["between_share"] = {}
for m in ("capex_intensity", "roic"):
    v = cw.groupby(["sic2", "cik"])[m].median().reset_index()
    v["r"] = v[m].rank(pct=True)
    v = v[v.groupby("sic2").r.transform("size") >= MINN]
    S["between_share"][m] = float(((v.groupby("sic2").r.transform("mean") - v.r.mean()) ** 2).sum() / ((v.r - v.r.mean()) ** 2).sum())
gr = g[g.metric == "roic"]
S["industry_median_roic_iqr"] = float(gr.p50.quantile(.75) - gr.p50.quantile(.25))
S["industries_with_wider_spread_inside"] = int(((gr.p75 - gr.p25) > S["industry_median_roic_iqr"]).sum())
cz = cw.groupby("cik").agg(roic=("roic", "median"), rev=("revenue", "median"))
S["negative_roic_share_small"] = float((cz[cz.rev < 1e8].roic < 0).mean())
S["negative_roic_share_large"] = float((cz[cz.rev >= 1e9].roic < 0).mean())
S["prior_year_share_label_match"] = float((X.capex_source == "label_match").mean())
S["ebit_derived_share"] = float((X.ebit_source == "derived").mean())
S["revenue_conflict_share"] = float((X.revenue_max_alt / X.revenue > 1.01).mean())
S["low_ic_share"] = float((X.avg_ic_net < CFG["min_avg_invested_capital_usd"]).mean())
S["capex_absent"] = int(X.capex_line_absent.sum())
S["capex_sign_problem"] = int(X.capex_sign_problem.sum())
S["debt_undetected"] = int(X.debt_undetected.sum())
S["float_matched_exact"] = float(X.adsh.isin(pd.read_csv(REF / "public_float.csv.gz").adsh).mean())
S["exchange_now_share"] = float(X[X.fiscal_year == 2025].exchange_listed_now.mean())
dump_json(S, ROOT / "paper" / "stats.json")
pd.set_option("display.width", 220)
if __name__ == "__main__":
    print(cov.round(2).to_string()); print(ass.round(3).to_string()); print(qt.round(3).to_string()); print(rob.round(4).to_string()); print(pd.DataFrame(rs).round(4).to_string())
    t = g.pivot(index=["group", "title"], columns="metric", values=["companies", "p50"])[[("companies", "roic"), ("p50", "capex_intensity"), ("p50", "roic"), ("p50", "roic_pretax")]]
    print(t.round(3).to_string())
    d3 = bm[(bm.level == "industry_group_sic3") & (bm.window == S["window"]) & bm.group.isin(DEF3) & bm.metric.isin(["capex_intensity", "roic_pretax", "roic"])]
    print(d3[["group", "title", "metric", "companies", "p25", "p50", "p75", "median_ci_low", "median_ci_high"]].round(3).to_string())
    print(json.dumps({k: v for k, v in S.items() if k != "overall"}, default=float)); print(json.dumps(S["overall"], default=float)[:2500])
