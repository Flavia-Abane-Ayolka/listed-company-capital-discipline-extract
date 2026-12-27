#!/usr/bin/env python3
"""Step 4. Harmonize annual filings into one company-year file.

Reads data/raw/sec_extract, applies code/config/tags.yml, exclusions and screens, and writes:
  data/raw/sec_extract/filing_level.parquet      every annual filing with harmonized items (all forms, before screens)
  data/processed/company_year.csv        analysis dataset, one row per company and fiscal year
  data/processed/attrition.csv           rows left after each screen
  data/processed/exclusion_audit.csv     what the conflict-of-interest rule removed
"""
import re
import duckdb
import numpy as np
import pandas as pd
import yaml
from common import CFG, COI, INT, OUT, REF, ROOT, TAB, WORK

T = yaml.safe_load((ROOT / "code" / "config" / "tags.yml").read_text())
alltags = set()
for v in T.values():
    alltags |= set(v if isinstance(v, list) else [v])

con = duckdb.connect()
con.execute("set memory_limit='10GB'")
sub = con.execute(f"select * from '{INT}/sub_*.parquet'").df()
# The same accession should appear once; keep the earliest source quarter if SEC repeats one.
n_dup = int(sub.adsh.duplicated().sum())
sub = sub.sort_values("src").drop_duplicates("adsh")
for k in ("period", "filed"):
    sub[k] = pd.to_datetime(sub[k], format="%Y%m%d", errors="coerce")
con.register("tagl", pd.DataFrame({"tag": sorted(alltags)}))

# ---- facts on standard tags ------------------------------------------------------------
num = con.execute(f"""select adsh, tag, ddate, qtrs, any_value(val) val, count(distinct val) nv
    from '{INT}/num_*.parquet' semi join tagl using (tag) where version not like '0%' group by all""").df()
num["ddate"] = pd.to_datetime(num.ddate, format="%Y%m%d", errors="coerce")
num = num[(num.nv == 1) & num.ddate.notna()]
num = num.merge(sub[["adsh", "period"]], on="adsh")

# ---- balance sheet dates: current = nearest to period; prior = nearest to one year before -----
bs = num[(num.qtrs == 0) & num.tag.isin(["Assets", "LiabilitiesAndStockholdersEquity"])][["adsh", "period", "ddate"]].drop_duplicates()
bs["d0"] = (bs.ddate - bs.period).dt.days.abs()
cur = bs[bs.d0 <= 31].sort_values("d0").drop_duplicates("adsh")[["adsh", "ddate"]].rename(columns={"ddate": "cur"})
bs = bs.merge(cur, on="adsh")
bs["d1"] = ((bs.cur - bs.ddate).dt.days - 365).abs()
pri = bs[bs.d1 <= 45].sort_values("d1").drop_duplicates("adsh")[["adsh", "ddate"]].rename(columns={"ddate": "pri"})
sub = sub.merge(cur, on="adsh", how="left").merge(pri, on="adsh", how="left")
num = num.drop(columns="period").merge(sub[["adsh", "cur", "pri"]], on="adsh")


def wide(mask):
    x = num[mask].drop_duplicates(["adsh", "tag"]).pivot(index="adsh", columns="tag", values="val")
    return x.reindex(columns=sorted(alltags))


F = wide((num.qtrs == 4) & (num.ddate == num.cur))       # annual flows
B0 = wide((num.qtrs == 0) & (num.ddate == num.cur))      # closing balances
B1 = wide((num.qtrs == 0) & (num.ddate == num.pri))      # opening balances

# Tags that appear as non-parenthetical lines on each statement
pre = con.execute(f"select distinct adsh, stmt, tag from '{INT}/pre_*.parquet' semi join tagl using (tag) where version not like '0%'").df()


def on_face(W, stmts):
    p = pre[pre.stmt.isin(stmts)].drop_duplicates(["adsh", "tag"]).assign(x=True).pivot(index="adsh", columns="tag", values="x")
    p = p.reindex(index=W.index, columns=W.columns)
    return W.where(p.notna())


# A few filers put acquisition payments under a capital expenditure tag; the printed label gives them away.
VETO = r"contingent|business combination|net of cash acquired|acquisitions? of business|purchases? of business"
bad = con.execute(f"select distinct adsh, tag from '{INT}/pre_*.parquet' where stmt='CF' and tag in ({', '.join(repr(t) for t in T['capex_sum'])}) and regexp_matches(lower(plabel), '{VETO}')").df()
n_veto = len(bad)
kill = set(zip(bad.adsh, bad.tag))
num = num[~pd.MultiIndex.from_frame(num[["adsh", "tag"]]).isin(kill)] if kill else num
F = wide((num.qtrs == 4) & (num.ddate == num.cur))
BF0, BF1, CF = on_face(B0, ["BS"]), on_face(B1, ["BS"]), on_face(F, ["CF"])


def first(W, tags):
    return W[tags].bfill(axis=1).iloc[:, 0]


def which(W, tags):
    m = W[tags].notna()
    return m.idxmax(axis=1).where(m.any(axis=1))


# ---- lines matched on the label the filer printed: capital expenditure under an unmapped tag, debt under an unmapped tag ----
CAPEX_RE = (r"^\s*(capital (expenditures?|spending|additions|investments?|improvements)"
            r"|(cash paid for |cash used for |payments? (for|to) (the )?)?(purchases?|purchase|acquisitions?|additions?|expenditures?|investments?|acquire|payments?|construction)"
            r"( of| to| for| in)?( the)?( \w+,?){0,4} ?(property|plant|equipment|fixed assets|vessels?|rigs|oil and (natural )?gas properties)"
            r"|(property|plant|equipment|fixed assets?|utility plant|construction)[\w ,&-]{0,40} (additions|expenditures?|acquisitions?|purchases?|purchased|spending))")
CAPEX_NOT = r"sale|proceeds|business|non-?cash|accru|payable|unpaid|deposit|insurance|net of cash acquired|financed|lease obligation|depreciation|change in|disposal|grant|reimburse|exchange|acquired (under|through)|intellectual|intangible|refund|advance|transfer|retire|removal|contribution|allowance|held for"
DEBT_RE = r"short-?term debt|notes? payable|borrowings?|term loans?|long-?term debt|credit (facility|agreement|line)|revolv|senior (secured )?notes|convertible (senior )?notes|debentures|finance leases?|capital leases?|current (portion|maturities) of (long-?term )?debt|bank (loan|debt)|commercial paper"
DEBT_NOT = r"receivable|issuance costs?|financing costs?|accrued|interest payable|restricted|warrant|derivative|embedded|investment|deferred|held for sale|operating lease|discount|tax|trade|total liabilities|asset|deposit|proceeds|equity|stock"
MAPPED = ", ".join(f"'{t}'" for t in T["capex_sum"] + T["software_sum"] + [T["capex_oilgas_fallback"]])
MAPPED_DEBT = ", ".join(f"'{t}'" for t in T["debt_current_sum"] + T["debt_noncurrent_sum"] + T["debt_unclassified_sum"] + T["debt_total"] + [T["debt_current_total"]])
cust = con.execute(f"""select p.adsh, p.stmt, p.tag, any_value(lower(p.plabel)) plabel from '{INT}/pre_*.parquet' p
    where ((stmt='CF' and tag not in ({MAPPED}) and not regexp_matches(tag, 'NotYetPaid|Non[Cc]ash|Incurred|Liabilit|^Proceeds|^IncreaseDecrease|Depreciation|GainLoss|LeaseObligations?$|RepaymentsOf|AllowanceFor') and regexp_matches(lower(plabel), '{CAPEX_RE.replace("'", "''")}') and not regexp_matches(lower(plabel), '{CAPEX_NOT}'))
      or (stmt='BS' and tag not in ({MAPPED_DEBT}) and not regexp_matches(tag, 'Asset|Property|^Liabilities|AccountsPayable|Accrued|Deferred|Warrant|Derivative|Equity|Stock|Receivable|FeesAndCost|IssuanceCost|Discount') and regexp_matches(lower(plabel), '{DEBT_RE}') and not regexp_matches(regexp_replace(lower(plabel), '[, (]*(net of|less (unamortized|debt|deferred|discount)).*$', ''), '{DEBT_NOT}'))) group by all""").df()
con.register("cust", cust)
cn = con.execute(f"select n.adsh, n.tag, n.ddate, n.qtrs, any_value(n.val) val, c.stmt from '{INT}/num_*.parquet' n join cust c using (adsh, tag) group by all").df()
cn["ddate"] = pd.to_datetime(cn.ddate, format="%Y%m%d", errors="coerce")
cn = cn.merge(sub[["adsh", "cur", "pri"]], on="adsh")
cn.to_parquet(WORK / "label_lines.parquet")
cap_c = cn[(cn.stmt == "CF") & (cn.qtrs == 4) & (cn.ddate == cn.cur)].assign(val=lambda x: x.val.abs()).groupby("adsh").val.sum()
debt_c0 = cn[(cn.stmt == "BS") & (cn.qtrs == 0) & (cn.ddate == cn.cur) & (cn.val > 0)].groupby("adsh").val.sum()
debt_c1 = cn[(cn.stmt == "BS") & (cn.qtrs == 0) & (cn.ddate == cn.pri) & (cn.val > 0)].groupby("adsh").val.sum()

# ---- flows -------------------------------------------------------------------------------------
D = sub.set_index("adsh").copy()
D["revenue"], D["revenue_tag"] = first(F, T["revenue_first"]), which(F, T["revenue_first"])
D["revenue_max_alt"] = F[T["revenue_first"]].max(axis=1)
D["operating_income"] = first(F, T["operating_income_first"])
D["pretax_income"] = first(F, T["pretax_first"])
D["income_tax"] = first(F, T["tax_first"])
D["net_income"] = F["NetIncomeLoss"].fillna(F["ProfitLoss"])
D["interest_expense"] = first(F, T["interest_first"]).fillna(-first(F, T["interest_net_first"]))
D["dep_amort"] = first(F, T["dep_first"])
D["rd_expense"] = F["ResearchAndDevelopmentExpense"]
D["cfo"] = F["NetCashProvidedByUsedInOperatingActivities"]
D["cfi"] = F["NetCashProvidedByUsedInInvestingActivities"].fillna(F["NetCashProvidedByUsedInInvestingActivitiesContinuingOperations"])

cs = CF[T["capex_sum"]].copy()
og = ["PaymentsToExploreAndDevelopOilAndGasProperties", "PaymentsToAcquireOilAndGasPropertyAndEquipment", "PaymentsToAcquireOilAndGasEquipment"]
cs["og_fb"] = CF[T["capex_oilgas_fallback"]].where(cs[og].isna().all(axis=1))
D["capex_sign_problem"] = (cs < 0).any(axis=1).reindex(D.index).fillna(False)
D["capex_n_lines"] = cs.notna().sum(axis=1)
D["capex"] = cs.sum(axis=1, min_count=1)
D["capex_source"] = np.where(D.capex.notna(), "standard", None)
use = D.capex.isna() & D.index.isin(cap_c.index)
D.loc[use, "capex"] = cap_c.reindex(D.index)[use]
D.loc[use, "capex_source"] = "label_match"
D.loc[D.capex_sign_problem, "capex"] = np.nan
D["capex_line_absent"] = D.capex.isna() & ~D.capex_sign_problem & D.cfi.notna()
D["software_capex"] = CF[T["software_sum"]].sum(axis=1, min_count=1)

# EBIT: reported operating income, else pretax income plus interest expense
D["ebit"] = D.operating_income
D["ebit_source"] = np.where(D.ebit.notna(), "reported", None)
fb = D.ebit.isna() & D.pretax_income.notna() & D.interest_expense.notna()
D.loc[fb, "ebit"] = D.pretax_income + D.interest_expense
D.loc[fb, "ebit_source"] = "derived"


# Prior-year comparatives printed in the same filing, for the restatement check
F1 = wide((num.qtrs == 4) & (num.ddate == num.pri))
CF1 = on_face(F1, ["CF"])
D["prior_revenue"] = first(F1, T["revenue_first"])
D["prior_ebit"] = first(F1, T["operating_income_first"])
c1 = CF1[T["capex_sum"]].copy()
c1["og_fb"] = CF1[T["capex_oilgas_fallback"]].where(c1[og].isna().all(axis=1))
D["prior_capex"] = c1.sum(axis=1, min_count=1)


# ---- balances ----------------------------------------------------------------------------------
def balances(W, WF, custom, sfx):
    g = pd.DataFrame(index=W.index)
    g["assets"] = W["Assets"].fillna(W["LiabilitiesAndStockholdersEquity"])
    g["lse"] = W["LiabilitiesAndStockholdersEquity"]
    g["cash"] = first(W, T["cash_first"]).fillna(0)
    both = W["CashAndCashEquivalentsAtCarryingValue"].isna() & W["CashCashEquivalentsAndShortTermInvestments"].notna()
    g["sti"] = first(WF, T["sti_first"]).where(~both, 0).fillna(0)
    par = first(W, T["equity_parent_first"])
    tot = first(W, T["equity_total_first"])
    g["equity"] = tot.fillna(par + first(WF, T["nci_first"]).fillna(0))
    g["mezz"] = first(WF, T["mezz_first"]).fillna(0) + first(WF, T["mezz_nci_first"]).fillna(0)
    cu = WF[T["debt_current_sum"]].sum(axis=1, min_count=1)
    cu = pd.concat([cu, WF[T["debt_current_total"]]], axis=1).max(axis=1)
    nc = WF[T["debt_noncurrent_sum"]].sum(axis=1, min_count=1)
    un = WF[T["debt_unclassified_sum"]].sum(axis=1, min_count=1)
    # LongTermDebt and similar totals count only when no long-term component line is on the statement
    tt = WF[T["debt_total"]].max(axis=1)
    lt_cur = WF[["LongTermDebtCurrent", "LongTermDebtAndCapitalLeaseObligationsCurrent"]].notna().any(axis=1)
    has_nc = WF[["LongTermDebtNoncurrent", "LongTermDebtAndCapitalLeaseObligations"]].notna().any(axis=1)
    tt = tt.where(~has_nc)
    parts = pd.concat([cu, nc, un, tt, custom.reindex(W.index)], axis=1)
    g["debt"] = parts.sum(axis=1, min_count=1)
    g["debt_found"] = g.debt.notna()
    g["debt"] = g.debt.fillna(0)
    g["debt_current"] = cu.fillna(0)
    g["goodwill_intang"] = W[T["goodwill_and_intang"]].fillna(first(W, T["goodwill_first"]).fillna(0) + first(W, T["intang_first"]).fillna(0))
    g["ppe_net"] = W["PropertyPlantAndEquipmentNet"]
    g["liab_current"] = W["LiabilitiesCurrent"]
    g["ic_net"] = g.debt + g.equity + g.mezz - g.cash - g.sti
    g["ic_gross"] = g.debt + g.equity + g.mezz
    g["ic_oper"] = g.assets - g.cash - g.sti - (g.liab_current - g.debt_current)
    return g.add_suffix(sfx)


D = D.join(balances(B0, BF0, debt_c0, "_close")).join(balances(B1, BF1, debt_c1, "_open"))
for k in ("ic_net", "ic_gross", "ic_oper", "assets", "ppe_net", "goodwill_intang"):
    D["avg_" + k] = (D[k + "_close"] + D[k + "_open"]) / 2
D["balance_ok"] = ((D.assets_close - D.lse_close).abs() <= CFG["balance_tolerance"] * D.assets_close.abs()) | D.lse_close.isna()

# Statutory federal rate, blended by days for fiscal years that straddle 1 January 2018 (IRC section 15)
end = D.period
days18 = (end - pd.Timestamp("2017-12-31")).dt.days.clip(0, 365)
D["statutory_rate"] = CFG["statutory_rate_pre2018"] + (CFG["statutory_rate_post2017"] - CFG["statutory_rate_pre2018"]) * days18 / 365
D["fiscal_year"] = end.dt.year - (end.dt.month <= 5).astype(int)

# ---- public float: evidence of publicly held common equity ----------------------------------------
fl = pd.read_csv(REF / "public_float.csv.gz", parse_dates=["float_date"])
exact = fl.sort_values("public_float").drop_duplicates("adsh", keep="last").set_index("adsh").public_float
D["public_float"] = exact.reindex(D.index)
m = D[D.public_float.isna()][["cik", "period"]].reset_index().merge(fl[["cik", "float_date", "public_float"]], on="cik")
gap = (m.period - m.float_date).dt.days
m = m[gap.between(-120, 300)].assign(g=(gap - 183).abs()).sort_values("g").drop_duplicates("adsh").set_index("adsh").public_float
D["public_float"] = D.public_float.fillna(m)
tick = pd.read_csv(REF / "tickers_exchange.csv")
ex = tick[tick.exchange.isin(["NYSE", "Nasdaq", "CBOE"])].cik.unique()
D["exchange_listed_now"] = D.cik.isin(ex)

D = D.reset_index()
D.drop(columns=["accepted"]).to_parquet(WORK / "filing_level.parquet")

# ---- screens, in order, with counts ----------------------------------------------------------------
att = []


def step(label, X):
    att.append(dict(step=label, filings_or_company_years=len(X), companies=X.cik.nunique()))
    return X


X = step("All annual-report submissions (10-K, 10-KT and amendments)", D)
X = step("Original annual reports (10-K; amendments and transition reports set aside)", X[X.form.isin(CFG["forms_primary"])])
y0, y1 = CFG["study_years"]
X = step(f"Fiscal years {y0} to {y1}", X[X.fiscal_year.between(y0, y1)])
# one report per company and fiscal year: first filed for a given year-end, latest year-end within a fiscal year
X = X.sort_values(["cik", "fiscal_year", "period", "filed"]).drop_duplicates(["cik", "fiscal_year", "period"], keep="first")
X = step("One report per company and fiscal year", X.drop_duplicates(["cik", "fiscal_year"], keep="last"))

# Conflict-of-interest rule, applied to the company in every year
R = {k: v["sic"] for k, v in COI["sic_ranges"].items()}
s_all = D[["cik", "name", "sic", "fiscal_year"]].dropna(subset=["sic"])
hits = []
for k, (a, b) in R.items():
    h = s_all[s_all.sic.between(a, b)]
    hits.append(h.assign(rule=k))
hits = pd.concat(hits)
named = {int(c["cik"]) for c in COI["excluded_companies"]}
if COI["apply_ever_rule"]:
    bad = set(hits.cik)
    drop = X.cik.isin(bad)
else:
    drop = pd.Series(False, index=X.index)
    for a, b in R.values():
        drop |= X.sic.between(a, b)
inyear = pd.Series(False, index=X.index)
for a, b in R.values():
    inyear |= X.sic.between(a, b)
aud = [dict(rule=k, sic_low=a, sic_high=b, companies_ever_in_range=hits[hits.rule == k].cik.nunique(),
            company_years_in_range=int(X.sic.between(a, b).sum())) for k, (a, b) in R.items()]
aud.append(dict(rule="extra company-years removed only by the ever rule", companies_ever_in_range=X[drop & ~inyear].cik.nunique(), company_years_in_range=int((drop & ~inyear).sum())))
aud.append(dict(rule="individually named companies" + ("" if named else " (none listed in this version)"), companies_ever_in_range=len(named), company_years_in_range=int(X.cik.isin(named).sum())))
pd.DataFrame(aud).to_csv(TAB / "exclusion_audit.csv", index=False)
X = step("Conflict-of-interest industries removed (company-level rule)", X[~drop])
X = step("Individually named companies removed" + ("" if COI["company_list_status"] == "COMPLETE" else " (none listed in this version)"), X[~X.cik.isin(named)])
X = step("Financial companies removed (SIC 6000-6999)", X[~X.sic.between(*CFG["finance_sic"])])
X = step("Missing or nonoperating industry code removed (blank, 8880-9999)", X[X.sic.notna() & ~X.sic.between(*CFG["nonoperating_sic"])])
X = step("Public float above zero on the cover page", X[X.public_float > 0])
X = step("Current and prior balance sheet dates found; balance sheet balances within 1%", X[X.cur.notna() & X.pri.notna() & X.balance_ok])
X = step("Revenue of at least $10 million", X[X.revenue >= CFG["min_revenue_usd"]])
# the same statements filed under two company numbers: keep the one with the larger float
X = X.sort_values("public_float", ascending=False)
key = X[["period", "revenue", "assets_close", "net_income"]]
X = step("Duplicate statements under a second company number removed", X[~key.duplicated(keep="first")])
X = X.sort_values(["cik", "fiscal_year"])

# ---- metrics ------------------------------------------------------------------------------------------
X["capex_intensity"] = X.capex / X.revenue
X["capex_intensity_zero_filled"] = X.capex.where(~X.capex_line_absent, 0) / X.revenue
X["capex_intensity_with_software"] = (X.capex + X.software_capex.fillna(0)) / X.revenue
X["capex_to_dep"] = np.where(X.dep_amort > 0, X.capex / X.dep_amort, np.nan)
X["capex_to_avg_ppe"] = np.where(X.avg_ppe_net > 0, X.capex / X.avg_ppe_net, np.nan)
X["debt_undetected"] = ~(X.debt_found_close.astype(bool) | X.debt_found_open.astype(bool)) & (X.interest_expense > CFG["debt_undetected_interest_share"] * X.assets_close)
tax = X.statutory_rate * X.ebit.clip(lower=0)
X["nopat"] = X.ebit - tax
# effective rate limited to 0-50%; zero in years with a pretax loss
etr = (X.income_tax / X.pretax_income).clip(0, 0.5).where(X.pretax_income > 0, 0).where(X.pretax_income.notna() & X.income_tax.notna())
floor = CFG["min_avg_invested_capital_usd"]


def ratio(n, d, ok=True):
    return (n / d).where((d >= floor) & ok)


ok = ~X.debt_undetected
X["roic"] = ratio(X.nopat, X.avg_ic_net, ok)
X["roic_pretax"] = ratio(X.ebit, X.avg_ic_net, ok)
X["roic_gross_cash"] = ratio(X.nopat, X.avg_ic_gross, ok)
X["roic_operating_approach"] = ratio(X.nopat, X.avg_ic_oper)
X["roic_ex_goodwill"] = ratio(X.nopat, X.avg_ic_net - X.avg_goodwill_intang, ok)
X["roic_effective_tax"] = ratio(X.ebit - etr * X.ebit.clip(lower=0), X.avg_ic_net, ok)
X["roic_opening_capital"] = ratio(X.nopat, X.ic_net_open, ok)
X["nopat_margin"] = X.nopat / X.revenue
X["capital_turnover"] = ratio(X.revenue, X.avg_ic_net, ok)
X["in_core_sample"] = X.capex_intensity.notna() & X.roic.notna()
step("Company-years with capital expenditure intensity", X[X.capex_intensity.notna()])
step("Company-years with return on invested capital", X[X.roic.notna()])
step("Core sample: both measures available", X[X.in_core_sample])
X["sic2"] = (X.sic // 100).astype(int)
X["sic3"] = (X.sic // 10).astype(int)
pd.DataFrame(att).to_csv(TAB / "attrition.csv", index=False)
X.to_parquet(WORK / "company_year_full.parquet")
print(pd.DataFrame(att).to_string(), "\nrepeated accessions", n_dup, " capital expenditure lines vetoed by label", n_veto)
print(pd.read_csv(TAB / "exclusion_audit.csv").to_string())
print("revenue tag conflicts >1%:", ((X.revenue_max_alt / X.revenue) > 1.01).mean(), " capex sources", X.capex_source.value_counts(dropna=False).to_dict(),
      " sign problems", int(X.capex_sign_problem.sum()), " absent", int(X.capex_line_absent.sum()), " multi-line", (X.capex_n_lines > 1).mean())
print("ebit", X.ebit_source.value_counts(dropna=False).to_dict(), " debt undetected", int(X.debt_undetected.sum()), "IC below floor", int((X.avg_ic_net < floor).sum()))
print(X.groupby("fiscal_year")[["capex_intensity", "roic", "roic_operating_approach", "roic_gross_cash"]].agg(["count", "median"]).round(3).to_string())
