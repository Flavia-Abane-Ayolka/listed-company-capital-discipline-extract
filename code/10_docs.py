#!/usr/bin/env python3
"""Step 10. Write the documents that quote numbers, taking every number from the results files."""
import json
import re
from pathlib import Path
import pandas as pd
from common import CFG, COI, OUT, ROOT, TAB, company_year

S = json.loads((ROOT / "paper/stats.json").read_text())
W = S["window"]
O = S["overall"]
c, r, p = (O[f"{W}|{k}"] for k in ("capex_intensity", "roic", "roic_pretax"))
V = pd.read_csv(TAB / "validation_against_filings.csv")
att = pd.read_csv(TAB / "attrition.csv")
prov = pd.read_csv(ROOT / "data/raw/PROVENANCE.csv")
rs = pd.read_csv(TAB / "restatement_check.csv")
rev = pd.read_csv(TAB / "exclusion_review_list.csv")
X = company_year()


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
A = pd.read_csv(TAB / "association.csv")
Q = pd.read_csv(TAB / "roic_by_capex_quintile.csv").set_index("quintile")
B_ = pd.read_csv(OUT / "industry_benchmarks.csv")
ROB = pd.read_csv(TAB / "robustness.csv")
AI = pd.read_csv(TAB / "association_by_industry.csv")
AD = S["ad_pool"]
REPO, DOI = "https://github.com/Flavia-Abane-Ayolka/listed-company-capital-discipline-extract", "https://doi.org/10.5281/zenodo.25680074"
# DOIs that always open the latest version of the Zenodo record
NOTE_DOI, BENCH_DOI = "https://doi.org/10.5281/zenodo.25680317", "https://doi.org/10.5281/zenodo.25681507"
SITE = "https://flavia-abane-ayolka.github.io/listed-company-capital-discipline-extract/"
ORC = "https://orcid.org/0009-0002-0001-7550"
TITLE = "Listed-Company Capital Discipline Extract: Archive and Benchmark"
ARCH = "Listed-Company Capital Discipline Archive: SEC annual-report data, snapshot of 27 December 2026"
n = lambda v: f"{int(v):,}"
rho = lambda i: f"{A.spearman_rho[i]:.2f} (95% range {A.ci_low[i]:.2f} to {A.ci_high[i]:.2f})"
rob = ROB[ROB.measure == "roic"].set_index("variant")["median"]
cx = ROB[ROB.measure == "capex_intensity"]["median"]
g = B_[(B_.level == "major_group_sic2") & (B_.window == W) & (B_.metric == "capex_intensity") & ~B_.suppressed].sort_values("p50")
lo, hi = g.iloc[0], g.iloc[-1]
FIND = [
    ("The typical company and the typical dollar earned very different returns.",
     f"Across {n(r['companies'])} companies in {W}, the median return on invested capital was {pc(r['p50'])} after tax. Total profit over total capital was {pc(r['aggregate_ratio'])}, because large companies dominate totals. A quarter of companies had a return below {pc(r['p25'])}. A benchmark must say which of these it describes."),
    ("Capital intensity is an industry trait. Return on capital mostly is not.",
     f"The median company spent {pc(c['p50'])} of revenue on capital investment, from {pc(lo.p50)} in {lo.title.lower()} to {pc(hi.p50)} in {hi.title.lower()}. Industry explains about {S['between_share']['capex_intensity']*100:.0f}% of the variation in companies' capital intensity ranks, but only about {S['between_share']['roic']*100:.0f}% for return on capital."),
    ("Spending more on capital did not go with higher or lower returns overall.",
     f"On a scale where 0 means no link and 1 or -1 a perfect one, the within-industry correlation is {rho(1)}. The sign changes with the measure and the industry. This is a description, not evidence of cause."),
    ("The definition moves the answer.",
     f"The median return runs from {pc(rob.min())} when cash is left in invested capital to {pc(rob.max())} when goodwill and intangibles are taken out. The capital intensity median stays between {pc(cx.min())} and {pc(cx.max())} under every variant tested."),
    ("The groups closest to defense are thin.",
     f"Ordnance, ship and boat building, guided missiles and space vehicles, and search and navigation equipment each have fewer than {CFG['min_cell_companies']} listed companies with a usable return, so they are not reported alone. Pooled with aircraft and parts they give {n(AD['roic_pretax']['companies'])} companies and a median pretax return of {pc(AD['roic_pretax']['p50'])} (95% range {pc(AD['roic_pretax']['median_ci_low'])} to {pc(AD['roic_pretax']['median_ci_high'])})."),
]
FIGS = [
    ("fig1_by_year", "Distributions by year", f"Annual distributions for all in-scope industries, fiscal years {CFG['study_years'][0]} to {CFG['study_years'][1]}. Lines are medians and bands run from the 25th to the 75th percentile across companies."),
    ("fig2_industry_benchmarks", "Industry benchmarks", f"Benchmarks by SIC major group, {W}, in SIC order. Dots are median companies, pale bars the 25th to 75th percentile, thin lines the 95% range of the median. Numbers in parentheses are companies with a return on invested capital."),
    ("fig3_intensity_and_roic", "Capital intensity and return", f"(a) Return on invested capital by fifths of companies ranked by capital intensity inside their industry, {W}. (b) Rank correlations with 95% ranges."),
]
STEPS = [
    "Open `data/processed/industry_benchmarks.csv`. Keep `window` " + W + " and `level` major_group_sic2 or industry_group_sic3, and find the row for the company's SIC group and the measure you want.",
    "Read `p25`, `p50` and `p75`. Half of the companies in the group fall between the first and the last. `companies` is how many the row rests on, and `median_ci_low` and `median_ci_high` show how firm the median is.",
    "Use these as descriptions of the past, with their spread. They are not targets or limits. Compare returns only when cash, goodwill, leases and tax are treated the same way.",
]
FILES = [
    ("company_year_*.csv.gz", f"{n(S['n_company_years'])} company-years for {n(S['n_companies'])} companies, in three parts by year, each row linked to its 10-K. The Archive has them as one CSV"),
    ("industry_benchmarks.csv", "Percentiles by industry, two windows, with sample sizes and 95% ranges"),
    ("industry_year_percentiles.csv", "Percentiles by industry and year"),
    ("association*.csv", "Tests of the link between capital intensity and return"),
    ("robustness.csv", "The same benchmarks under other definitions and samples"),
    ("validation_against_filings.csv", f"{n(len(V))} extracted values checked against {V.adsh.nunique()} original 10-K documents"),
    ("exclusion_*.csv", "What the exclusion rules removed, and borderline companies kept"),
    ("qa_report.txt", "Counts and checks at every stage"),
]
EARLY = [
    ("DoD Contract Finance Study (2023)", "https://www.acq.osd.mil/asda/dpc/pcf/finance-study.html", "compared 124 public companies using commercial data and reported capital expenditure of 2.6% of sales for the top ten aerospace and defense companies and 3.7% for the rest in its latest decade. "
     f"The pooled group here, from a different source and period, gives {pc(AD['capex_intensity']['aggregate_ratio'])}."),
    ("Damodaran (2008)", "https://doi.org/10.2139/ssrn.1105499", "sets out how return on invested capital is measured and why cash is removed. This project follows that and reports the alternatives."),
    ("Nissim and Penman (1999)", "https://doi.org/10.2139/ssrn.161222", "reported a median return on net operating assets of 10.3% for companies on the New York and American exchanges in 1963-1996. Their measure, period and exchanges differ, so the levels are not comparable."),
]
ADDS = "This benchmark adds an open, rebuildable source for every number, sample sizes and ranges beside every median, sensitivity to definitions, and a check against original filings."
CITE = f"Ayolka, F. A. (2026). *{ARCH}* (Version 2026-12-27) [Dataset]. Zenodo. {DOI}"
README = f"""# {TITLE}

Maintainer: Flavia Abane Ayolka, Independent Researcher, Westbrook, Maine, {ORC}. Code: MIT. Compiled data and documents: CC BY 4.0.

**In plain terms.** This project preserves the annual-report data behind {n(S['n_company_years'])} company-years of U.S. listed companies. It then turns them into industry benchmarks: how much companies spend on capital investment, and what they earn on the capital invested in them.

New here? Start with [docs/START_HERE.md](docs/START_HERE.md). Before quoting a number, read [docs/LIMITATIONS.md](docs/LIMITATIONS.md). The full write-up is the [technical note](paper/P1_Capital_Investment_and_ROIC.pdf).

## What it shows

""" + "\n".join(f"{i}. **{a}** {b}" for i, (a, b) in enumerate(FIND, 1)) + "\n\n" + "\n\n".join(f"![{t}](paper/figures/{f}.png)\n\n*Figure {i}. {x}*" for i, (f, t, x) in enumerate(FIGS, 1)) + f"""

## Use a benchmark in three steps

""" + "\n".join(f"{i}. {x}" for i, x in enumerate(STEPS, 1)) + """

## What is here

| Path | Contents |
|---|---|
""" + "\n".join(f"| `data/processed/{a}` | {b} |" for a, b in FILES) + f"""
| `data/raw/` | Provenance logs, the Archive check and the reference files |
| `docs/` | Start here, limitations, codebook, methodology, verification record, glossary |
| `paper/` | Technical note (PDF, LaTeX source and Word copy), figures and `stats.json` |
| `code/` | Numbered scripts in run order, and every threshold and tag list in `code/config/` |

The annual-report rows taken from the SEC files are in the separate Archive deposit on Zenodo, because they are too large for GitHub: **{ARCH}**, {DOI}

## Run it

```
pip install -r requirements.txt
# download the Archive from {DOI}, unzip it, and copy its contents into data/raw/
python code/04_build.py
python code/05_analyze.py
python code/06_exclusion_mapping_audit.py
python code/08_figures.py
python code/09_manuscript.py
python code/10_docs.py
python -m pytest -q code/test_dataset.py
```

Built on Python 3.13; needs about 10 GB of memory. The random seed is fixed, so the numbers repeat. Step 07 downloads the sampled 10-K documents and needs `SEC_USER_AGENT` set to your name and email. Step 09 makes the PDF only where LaTeX with REVTeX 4.2 is installed. To start from the SEC's own files instead ({prov.bytes.sum()/1e9:.1f} GB), run `code/run_all.sh`.

## Checks done

- {n(auto.sum())} of {n(len(V))} values from {V.adsh.nunique()} company-years were found automatically in the original 10-K documents, in a row with a fitting label. The other {int((~auto).sum())} were read by hand and {'all matched' if (V.ruling == 'match').all() else 'ruled on one by one'}. This checks extraction, not the company's own classification.
- The data and results were rebuilt from the Archive alone and matched the published files byte for byte.
- SHA-256 checks covered all {len(prov) - 1} SEC quarterly files.
- 13 automatic tests recompute every ratio, confirm the exclusions and check that small groups are hidden.

## Exclusions

Retail (SIC 5200-5999, which includes food service), grocery wholesale (5140-5149) and food manufacturing (2000-2099) are excluded under a conflict-of-interest rule, along with {len(COI['excluded_companies'])} companies by name. Financial companies (6000-6999) are excluded because debt is an operating input for them. See `code/config/coi_exclusions.yml` and `docs/METHODOLOGY.md`.

## Earlier work

""" + "\n".join(f"- **{a}** ({u}) {t}" for a, u, t in EARLY) + f"""

{ADDS}

## AI use disclosure

Anthropic's Claude was used to assist with developing and debugging the data-processing and statistical-analysis code, running the analysis, checking extracted values against filings, and drafting and editing the documentation and technical note. All analyses reported here are executed through the reproducible pipeline in `code/`. The author set the research requirements and exclusion rules, reviewed the code and outputs, verified the reported results against the underlying sources, edited the documentation, and takes full responsibility for the research, analysis, and content.

## On Zenodo

- **Archive** (source data): {DOI}
- **Benchmark** (this repository, latest version): {BENCH_DOI}
- **Technical note** (latest version): {NOTE_DOI}

## Citation

See `CITATION.cff`.
"""
(ROOT / "README.md").write_text(README)

html = lambda t: re.sub(r"`([^`]+)`", r"<code>\1</code>", t.replace("&", "&amp;").replace("<", "&lt;"))
T_ = (Path(__file__).with_name("website_template.html")).read_text()
rows = [f'<tr><td><a href="{DOI}">Archive (Zenodo)</a></td><td>Annual-report rows from all {len(prov) - 1} SEC quarterly files available on 27 December 2026, the reference files, the company-year dataset and the provenance logs, each file with a SHA-256 fingerprint</td></tr>',
        f'<tr><td><a href="{BENCH_DOI}">Benchmark (Zenodo)</a></td><td>This repository, archived with a DOI, latest version</td></tr>',
        f'<tr><td><a href="{NOTE_DOI}">Technical note (Zenodo)</a></td><td>Capital Investment and Return on Invested Capital in Listed Companies. Also as a <a href="{REPO}/blob/main/paper/P1_Capital_Investment_and_ROIC.pdf">PDF on GitHub</a></td></tr>']
rows += [f'<tr><td><a href="{REPO}/' + (f'blob/main/data/processed/{a}' if "*" not in a else "tree/main/data/processed") + f'">{a}</a></td><td>{html(b)}</td></tr>' for a, b in FILES[:6]]
rows += [f'<tr><td><a href="{REPO}/tree/main/code">code/</a></td><td>Numbered scripts that rebuild every number from the Archive</td></tr>']
for k, v in dict(TITLE=TITLE, REPO=REPO, DOI=DOI, CY=n(S["n_company_years"]), CO=n(S["n_companies"]),
                 FINDINGS="\n".join(f"    <li><strong>{html(a)}</strong>{html(b)}</li>" for a, b in FIND),
                 FIGURES="\n".join(f'  <figure>\n    <img src="paper/figures/{f}.png" alt="{t}">\n    <figcaption>Figure {i}. {html(x)}</figcaption>\n  </figure>' for i, (f, t, x) in enumerate(FIGS, 1)),
                 STEPS="\n".join(f"    <li>{html(x)}</li>" for x in STEPS), ROWS="\n".join("    " + x for x in rows),
                 EARLY=" ".join(f'<a href="{u}">{a}</a> {html(t)}' for a, u, t in EARLY) + " " + ADDS,
                 CITE=re.sub(r"\*(.+?)\*", r"<em>\1</em>", CITE).replace(DOI, f'<a href="{DOI}">{DOI}</a>')).items():
    T_ = T_.replace("{{" + k + "}}", v)
assert "{{" not in T_
(ROOT / "index.html").write_text(T_)

(ROOT / "docs/START_HERE.md").write_text(f"""# Reading the benchmark

Start with the [results](../README.md) and [limitations](LIMITATIONS.md). Each row of the company file is one company in one fiscal year. Each benchmark row is one industry, and each company counts once in it, at its median over the window. Counts vary because some company-years lack a usable measure.

| Population | Company-years | Companies |
|---|---:|---:|
| All in the dataset, fiscal {CFG['study_years'][0]}-{CFG['study_years'][1]} | {n(S['n_company_years'])} | {n(S['n_companies'])} |
| Both measures available | {n(S['n_core_company_years'])} | {n(S['n_core_companies'])} |
| Capital intensity benchmark, {W} | {n(c['company_years'])} | {n(c['companies'])} |
| Return on invested capital benchmark, {W} | {n(r['company_years'])} | {n(r['companies'])} |

| Measure, company medians, {W} | 25th percentile | Median | 75th percentile |
|---|---:|---:|---:|
| Capital expenditure / revenue | {pc(c['p25'])} | {pc(c['p50'])} | {pc(c['p75'])} |
| Return on invested capital, after tax | {pc(r['p25'])} | {pc(r['p50'])} | {pc(r['p75'])} |
| Return on invested capital, before tax | {pc(p['p25'])} | {pc(p['p50'])} | {pc(p['p75'])} |

For comparisons, select a SIC group in the [benchmark table](../data/processed/industry_benchmarks.csv). Check the number of companies and the range of the median, and look at [other definitions](../data/processed/robustness.csv). Words you may not know are in the [glossary](GLOSSARY.md). The benchmarks describe companies as they reported. They cannot say what a company should earn or spend.
""")

(ROOT / "docs/LIMITATIONS.md").write_text(f"""# Limitations

*Plain-language header: an honest list of what this project cannot tell you. Read it before quoting any number. You should be able to explain each point.*

1. **Only listed companies.** Companies must file a 10-K and report a public float. Private companies, most small suppliers and foreign filers on Forms 20-F or 40-F are absent.
2. **One industry code per company.** The SEC gives each company a single SIC code. Codes can be out of date, and a diversified company sits in one group.
3. **SIC groups are not defense contractors.** The aerospace and defense-related groups describe products, not customers. Four of the five are too small to report alone.
4. **Results depend on tags chosen by companies.** Some values are missing and some unusual lines can be misread. At least one large utility (NextEra Energy) reports major projects under its own labels, which understates its total.
5. **Return on invested capital is missing for some companies, and not at random.** Average invested capital is under $10 million in {pc(S['low_ic_share'])} of company-years, most often in companies rich in cash. The measure is left blank there.
6. **Book values are not economic values.** They ignore inflation, asset age and most intangibles a company builds itself. Research spending is an expense, which matters for drugs and software.
7. **Operating leases are left out of invested capital.** Companies that lease look less capital intensive than companies that own.
8. **Tax is simplified.** The after-tax measure uses the federal statutory rate and ignores state, foreign and deferred tax. The 2018 rate cut lifts after-tax returns from that year.
9. **First-reported values are used.** Later restatements changed revenue by more than 0.5% in {pc(rs.changed_over_0_5pct[0])} of pairs. Using restated values barely moves the median.
10. **Industries were left out on purpose.** Retail, food service, grocery wholesale, food manufacturing and financial companies are not covered.
11. **Trends mix two things.** Yearly medians change when companies change and when the list of companies changes.
12. **This is not a causal study.** Nothing here shows that investing more raises or lowers returns.
13. **These are not targets.** The project does not estimate the cost of capital, does not measure profit on defense contracts, and should not be used as a cap.
""")

(ROOT / "docs/BUILD_SPEC.md").write_text(f"""# Build spec

*Plain-language header: the one-page plan the code follows. You do not need to open it unless you want the technical detail.*

- **Archetypes:** open dataset (Archive) plus benchmark (industry tables).
- **Question:** How much do U.S. listed companies spend on capital investment and earn on invested capital, by industry, and do the two move together?
- **Unit:** company and fiscal year (dataset); company median over the window (benchmark).
- **Population:** 10-K filers with a public float above zero, fiscal {CFG['study_years'][0]} to {CFG['study_years'][1]}, revenue of at least $10 million, outside the excluded industries.
- **Capital intensity:** capital expenditure / revenue.
- **Return on invested capital:** operating income after tax / average (debt + equity + redeemable interests - cash - short-term investments). Left blank under $10 million of capital.
- **Tax:** federal statutory rate; the pretax measure is reported beside it.
- **Benchmarks:** 10th to 90th percentiles by SIC division, two-digit and three-digit group. Hidden when fewer than {CFG['min_cell_companies']} companies.
- **Main test:** Spearman rank correlation inside SIC major groups.
- **Uncertainty:** {n(CFG['bootstrap_reps'])} resamples of whole companies.
- **Conflict-of-interest rule:** a company that ever filed under an excluded SIC code is removed from every year.
- **Changed after seeing output:** see the last section of [METHODOLOGY.md](METHODOLOGY.md).
- **Licenses:** code MIT; compiled data and documents CC BY 4.0; the underlying federal records are US government works.
""")

(ROOT / "docs/ARCHIVE_README.md").write_text(f"""# {ARCH.replace(': SEC', ' (SEC').replace(', snapshot', ', snapshot')})

Compiled by Flavia Abane Ayolka, Independent Researcher, {ORC}.

**In plain terms.** This is the public SEC data behind the Listed-Company Capital Discipline Benchmark, captured on 27 December 2026.

| Folder or file | Contents |
|---|---|
| `sec_extract/sub_all.parquet` | Index of every annual-report filing (10-K, 10-K/A, 10-KT, 10-KT/A) in the SEC Financial Statement Data Sets, 2009 Q1 to 2026 Q3 |
| `sec_extract/num_all.parquet` | Consolidated U.S. dollar balances and full-year amounts from those filings, as reported |
| `sec_extract/pre_all.parquet` | Balance sheet, income statement and cash flow lines with the labels each company printed |
| `reference/` | Public float, SEC SIC code list, exchange listings and the Census SIC to NAICS table, as taken from each source on that date |
| `company_year.csv` | The finished dataset: {n(S['n_company_years'])} company-years, {n(S['n_companies'])} companies, {S['columns']} columns |
| `CODEBOOK.md` | What every column of `company_year.csv` means |
| `PROVENANCE*.csv` | Source, time, size, SHA-256 fingerprint and license of every file downloaded |
| `ARCHIVE_CHECK.txt` | Fingerprint checks and row counts |
| `SHA256SUMS.txt` | A checksum for every file in this archive |

**How to use it.** Unzip it and copy the contents into `data/raw/` of {REPO}. The scripts from step 4 onward then rebuild every result.

**What is not here.** The {len(prov) - 1} SEC quarterly ZIP files themselves ({prov.bytes[prov.file.str.endswith('.zip')].sum()/1e9:.1f} GB) stay at sec.gov; `PROVENANCE.csv` has each address and fingerprint. Segment-level and quarterly amounts were not kept. Statement rows of companies removed under the conflict-of-interest rule are left out; only their entries in the filing index remain.

**Rights.** These are works of the US government, in the values reported by companies. The compilation, logs and code are by the author. This is not an official government product.
""")

q = ["QA REPORT", "=" * 60, "", "Rows left after each step", "-" * 60]
q += [f"{a.step:<78}{n(a.filings_or_company_years):>9}{n(a.companies):>8}" for a in att.itertuples()]
q += ["", "Company-years by measure", "-" * 60, f"{'Both measures available':<78}{n(S['n_core_company_years']):>9}{n(S['n_core_companies']):>8}"]
q += [f"{a:<78}{n(b):>9}" for a, b in (("No capital expenditure line found (left blank)", S["capex_absent"]), ("Capital expenditure with a negative sign (left blank)", S["capex_sign_problem"]),
      ("Interest but no debt line found (return left blank)", S["debt_undetected"]), ("Average invested capital under $10 million (return left blank)", round(S["low_ic_share"] * S["n_company_years"])))]
q += ["", "Checks against original 10-K documents", "-" * 60, f"company-years {V.adsh.nunique()}, values {n(len(V))}, matched automatically {n(auto.sum())}, read by hand {int((~auto).sum())}, confirmed {n((V.ruling == 'match').sum())}"]
q += ["", "Exclusion rules", "-" * 60, pd.read_csv(TAB / "exclusion_audit.csv").to_string(index=False)]
(OUT / "qa_report.txt").write_text("\n".join(q) + "\n")

vt = V.groupby(["item", "result"]).size().unstack(fill_value=0).reset_index()
hand = V[~auto][["name", "fiscal_year", "item", "extracted", "result", "ruling", "note", "filing"]]
(ROOT / "docs/VERIFICATION.md").write_text(f"""# Verification record • 27 December 2026

*Plain-language header: how the numbers were checked, and what the checks do not cover.*

Using only the files in the Archive, steps 04 to 07 were rerun in a clean directory. The processed files and `stats.json` matched the published versions byte for byte.

That rebuild exposed one error, now corrected: the yearly coverage counts dropped excluded industries by filing instead of by company. The benchmarks were not affected.

The row-level file is `data/processed/validation_against_filings.csv`.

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

`python -m pytest -q code/test_dataset.py` recomputes every ratio from the published components, confirms the exclusions and screens, checks that small cells are suppressed, and confirms that benchmark medians reproduce from the company file.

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
(ROOT / "docs/CODEBOOK.md").write_text(f"""# Codebook

*Plain-language header: what every column means. Keep it open while you check the data.*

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
