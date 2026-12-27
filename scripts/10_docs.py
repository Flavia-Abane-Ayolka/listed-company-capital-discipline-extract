#!/usr/bin/env python3
"""Step 10. Write the documents that carry numbers: README, validation report, data dictionary."""
import json
import pandas as pd
from common import CFG, COI, OUT, ROOT, TAB, FIG

S = json.loads((ROOT / "outputs/stats.json").read_text())
W = S["window"]
O = S["overall"]
c, r, p = (O[f"{W}|{k}"] for k in ("capex_intensity", "roic", "roic_pretax"))
V = pd.read_csv(TAB / "validation_against_filings.csv")
att = pd.read_csv(TAB / "attrition.csv")
prov = pd.read_csv(ROOT / "data/PROVENANCE.csv")
rs = pd.read_csv(TAB / "restatement_check.csv")
rev = pd.read_csv(TAB / "exclusion_review_list.csv")
X = pd.read_csv(OUT / "company_year.csv", low_memory=False)
pend = COI["company_list_status"] != "COMPLETE"


def pc(v, d=1):
    return f"{v*100:.{d}f}%"


def md(df):
    df = df.copy()
    for k in df:
        if df[k].dtype == float:
            df[k] = df[k].map(lambda v: "" if pd.isna(v) else f"{v:,.4g}")
    e = lambda v: str(v).replace("|", "\\|")
    return "\n".join(["| " + " | ".join(map(e, df.columns)) + " |", "|" + "---|" * df.shape[1]] + ["| " + " | ".join(map(e, x)) + " |" for x in df.astype(str).values])


auto = V.result.isin(["match", "components_match"])
(ROOT / "README.md").write_text(f"""# Listed-Company Capital Discipline Extract

Version 1.0.0.{' No individually named companies are excluded in this version; exclusions are by industry.' if pend else ''}

This project measures two things for U.S. listed companies, using only public SEC filings: how much of their revenue they spend on capital investment, and what they earn on the capital invested in them. It reports the full spread by industry, with sample sizes, so a reader can see how firm each benchmark is.

Author: Flavia Abane Ayolka, MBA, CA, Independent Researcher, Westbrook, Maine. ORCID [0009-0002-0001-7550](https://orcid.org/0009-0002-0001-7550).

Dataset: https://doi.org/10.5281/zenodo.25680074. Code: https://github.com/Flavia-Abane-Ayolka/listed-company-capital-discipline-extract.

## Main numbers

| Measure, company medians, fiscal {W} | Companies | 25th percentile | Median | 75th percentile |
|---|---|---|---|---|
| Capital expenditure / revenue | {c['companies']:,} | {pc(c['p25'])} | {pc(c['p50'])} | {pc(c['p75'])} |
| Return on invested capital, after tax | {r['companies']:,} | {pc(r['p25'])} | {pc(r['p50'])} | {pc(r['p75'])} |
| Return on invested capital, pretax | {p['companies']:,} | {pc(p['p25'])} | {pc(p['p50'])} | {pc(p['p75'])} |

The dataset has {S['n_company_years']:,} company-years for {S['n_companies']:,} companies, fiscal {CFG['study_years'][0]} to {CFG['study_years'][1]}. The benchmarks describe distributions. They are not rankings, targets or evidence of cause.

## What is here

| Path | Contents |
|---|---|
| `data/processed/company_year.csv` | One row per company and fiscal year, with a link to each filing. Too large for GitHub: it is in the dataset package at https://doi.org/10.5281/zenodo.25680074, and step 5 recreates it |
| `data/processed/industry_benchmarks.csv` | Percentiles by industry, two windows, four levels |
| `data/processed/industry_year_percentiles.csv` | Percentiles by industry and year |
| `data/PROVENANCE.csv`, `data/PROVENANCE_reference.csv` | Source, URL, access time, version, size, SHA-256, row counts and license for every input |
| `outputs/tables/`, `outputs/figures/`, `outputs/stats.json` | Every table, figure and headline number |
| `manuscript/` | Technical note P1: journal-layout PDF, its LaTeX source in `latex/`, and a Word copy of the same text |
| `docs/METHODOLOGY.md` | Definitions, alternatives considered and reasons |
| `docs/DATA_DICTIONARY.md` | Every column |
| `docs/VALIDATION_REPORT.md` | Checks against original filings |
| `config/` | Every threshold, tag list and exclusion |
| `scripts/`, `tests/`, `run_all.sh` | The pipeline |

## Rebuild it

Needs Python 3.11 or later (built on 3.13), about 10 GB of disk and 10 GB of memory. The download is about {prov.bytes.sum()/1e9:.1f} GB.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export SEC_USER_AGENT="Your Name your@email"   # the SEC asks automated users to identify themselves
./run_all.sh
```

On Windows, run it in Git Bash or WSL. SEC may revise a quarterly file; compare the SHA-256 in `data/PROVENANCE.csv` if your numbers differ. The SEC frames and ticker files change daily, so the copies used here are kept in `data/reference/`. The tests need `company_year.csv`. Rebuilding the PDF also needs LaTeX with REVTeX 4.2 (`texlive-publishers`); without it, the LaTeX source and the Word copy are still written. To rebuild from those copies, skip step 2.

## Exclusions

Retail (SIC 5200-5999, which includes food service), grocery wholesale (5140-5149), food manufacturing (2000-2099) and financial companies (6000-6999) are excluded. {len(COI['excluded_companies'])} companies are also excluded by name. See `config/coi_exclusions.yml` and `docs/METHODOLOGY.md`.

## License and citation

Code: MIT (`LICENSE`). Data, tables, figures and documents: CC BY 4.0 (`LICENSE-DATA`). SEC and Census source data are U.S. government works. Cite using `CITATION.cff`.
""")

vt = V.groupby(["item", "result"]).size().unstack(fill_value=0).reset_index()
hand = V[~auto][["name", "fiscal_year", "item", "extracted", "result", "ruling", "note", "filing"]]
(ROOT / "docs/VALIDATION_REPORT.md").write_text(f"""# Data validation report

This file shows how the extracted numbers were checked. The row-level file is `outputs/tables/validation_against_filings.csv`.

## 1. Against original 10-K documents

{V.adsh.nunique()} company-years were selected by hash within three periods and four size groups. The main 10-K document (and Exhibit 13 where used) was downloaded from EDGAR and searched for each value at the filing's own scale. This tests the pipeline against the page a reader sees, not against the XBRL it was built from. Before inline XBRL those were separate files.

**{int(auto.sum()):,} of {len(V):,} values ({pc(auto.mean())}) were found automatically in a row with a fitting label.** `components_match` means the item is a sum or a derived figure, every part was found, and the parts add up. The remaining {int((~auto).sum())} were read by hand.

{md(vt)}

### Values read by hand

{md(hand) if len(hand) else 'None.'}

### Problems found and corrected in earlier rounds

Validation was run three times on different samples. The first two rounds exposed these rule errors. Each was fixed in the code, and the table above is from the last sample, drawn after the fixes.

1. Biogen 2018: contingent acquisition payments were tagged as capital expenditure by the filer and added to the total. Lines whose printed label names contingent consideration or a business acquisition are now dropped (72 lines in all filings).
2. Debt reported under standard tags missing from the map (for example medium-term notes, other bank borrowings) was not counted. Unmapped balance sheet lines are now matched on their printed label.
3. Ebix 2020: a long-term debt line was rejected because its label mentioned deferred financing costs. The label test now ignores "net of" wording.

What this does not test: whether the filer chose the right classification, and whether a line that appears nowhere in the map or label rules was missed. In {V.adsh.nunique() - V[V['item'] == 'debt_close'].adsh.nunique()} sampled company-years no debt was extracted; that absence was not checked by hand.

## 2. Internal checks

`python -m pytest -q tests` recomputes every ratio from the published components, confirms the exclusions and screens, checks that small cells are suppressed, and confirms that benchmark medians reproduce from the company file.

Balance sheets must balance within 1%. {int(att.iloc[8].filings_or_company_years - att.iloc[9].filings_or_company_years):,} company-years failed that test or lacked a prior-year balance sheet and were dropped.

## 3. Restatements

First-reported values against the comparative figure in the next annual report:

{md(rs)}

## 4. Known gaps in the data

| Issue | Company-years |
|---|---|
| No capital expenditure line found (left missing) | {S['capex_absent']:,} |
| Capital expenditure with a negative sign (left missing) | {S['capex_sign_problem']:,} |
| Interest expense over 1% of assets but no debt line found (ROIC left missing) | {S['debt_undetected']:,} |
| Average invested capital under $10 million (ROIC left missing) | {S['low_ic_share']*S['n_company_years']:,.0f} |
| Operating income derived from pretax income and interest | {S['ebit_derived_share']*S['n_company_years']:,.0f} |
| Capital expenditure found by label, not tag | {S['prior_year_share_label_match']*S['n_company_years']:,.0f} |
""")

DD = {
"cik": "SEC Central Index Key, the company identifier", "name": "Registrant name at filing date", "fiscal_year": "Fiscal year; year-ends in January to May belong to the prior year", "period_end": "Balance sheet date, rounded by SEC to month-end",
"filed_date": "Date filed", "adsh": "EDGAR accession number", "form": "Form type", "filing_url": "Link to the filing index on EDGAR", "source_quarter": "SEC quarterly file the row came from", "sic": "SIC code EDGAR held at the filing date",
"sic2": "SIC major group (first two digits)", "major_group": "Major group title", "sic3": "SIC industry group (first three digits)", "division": "SIC division", "public_float": "Market value held by non-affiliates, from the cover page, USD",
"exchange_listed_now": "On NYSE, Nasdaq or Cboe in the SEC ticker file on the access date", "revenue": "Total revenue, USD", "revenue_tag": "XBRL tag used for revenue", "ebit": "Operating income; if not reported, pretax income plus interest expense, USD",
"ebit_source": "reported or derived", "statutory_rate": "Federal statutory rate, blended by days for years straddling 2018-01-01", "nopat": "ebit less statutory_rate times positive ebit, USD", "capex": "Capital expenditure from the cash flow statement, USD",
"capex_source": "standard (mapped tag) or label_match (printed label)", "capex_n_lines": "Number of mapped cash flow lines added", "capex_line_absent": "True if a cash flow statement exists but no capital expenditure line was found", "software_capex": "Payments to buy or develop software, USD; not in capex",
"dep_amort": "Depreciation and amortization, USD", "interest_expense": "Interest expense, USD", "pretax_income": "Income before income tax, USD", "income_tax": "Income tax expense, USD", "net_income": "Net income, USD", "cfo": "Operating cash flow, USD", "rd_expense": "Research and development expense on the income statement, USD",
"debt_found_close": "True if a debt line was found on the closing balance sheet", "avg_ic_net": "Average invested capital: debt + equity + redeemable interests - cash - short-term investments, USD", "avg_ic_gross": "Same without removing cash and investments, USD", "avg_ic_oper": "Assets - cash - short-term investments - non-debt current liabilities, average, USD",
"capex_intensity": "capex / revenue", "capex_intensity_zero_filled": "capex / revenue, absent lines set to zero", "capex_intensity_with_software": "(capex + software_capex) / revenue", "capex_to_dep": "capex / dep_amort", "capex_to_avg_ppe": "capex / average net property",
"roic": "nopat / avg_ic_net; blank if avg_ic_net is under $10 million or debt is undetected", "roic_pretax": "ebit / avg_ic_net", "roic_gross_cash": "nopat / avg_ic_gross", "roic_operating_approach": "nopat / avg_ic_oper", "roic_ex_goodwill": "nopat / (avg_ic_net - average goodwill and intangibles)",
"roic_effective_tax": "As roic, using the company's effective rate limited to 0-50%", "roic_opening_capital": "nopat / opening invested capital", "nopat_margin": "nopat / revenue", "capital_turnover": "revenue / avg_ic_net", "debt_undetected": "Interest expense over 1% of assets but no debt line found", "in_core_sample": "Both capex_intensity and roic available"}
B = {"assets": "Total assets", "cash": "Cash and cash equivalents (0 if no line)", "sti": "Short-term investments (0 if no line)", "debt": "Interest-bearing debt and finance leases (0 if no line)", "equity": "Total equity including noncontrolling interests", "mezz": "Redeemable equity and noncontrolling interests (0 if no line)", "ppe_net": "Net property, plant and equipment", "goodwill_intang": "Goodwill and intangible assets (0 if no line)"}
for k, v in B.items():
    DD[k + "_close"], DD[k + "_open"] = v + ", year-end, USD", v + ", prior year-end from the same filing, USD"
miss = [k for k in X if k not in DD]
assert not miss, miss
t = pd.DataFrame([dict(column=k, type={"int64": "integer", "float64": "number", "bool": "true/false"}.get(str(X[k].dtype), "text"), definition=DD[k], filled=pc(X[k].notna().mean(), 1)) for k in X])
(ROOT / "docs/DATA_DICTIONARY.md").write_text(f"""# Data dictionary

## company_year.csv

{len(X):,} rows, {len(X.columns)} columns. Key: `cik` + `fiscal_year`. Ratios are decimals (0.05 is 5%).

{md(t)}

## industry_benchmarks.csv

| column | definition |
|---|---|
| window | {W} (headline) or the full period |
| level | all, division, major_group_sic2, industry_group_sic3, or aerospace_defense_related_pool |
| group, title | SIC code and title |
| metric | capex_intensity, roic, roic_pretax, nopat_margin, capital_turnover, capex_to_dep |
| companies, company_years | Sample size |
| p10 to p90 | Percentiles across companies; each company counts once, at its median over the window |
| mean_winsorized | Mean after limiting values to the 1st and 99th percentiles |
| median_ci_low, median_ci_high | 95% bootstrap interval of the median |
| aggregate_ratio | Sum of numerators over sum of denominators |
| suppressed | True when fewer than {CFG['min_cell_companies']} companies; statistics left blank |

## industry_year_percentiles.csv

Same measures by fiscal year. Here each company-year counts once.
""")

print("documents written")
