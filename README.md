# Listed-Company Capital Discipline Extract: Archive and Benchmark

Maintainer: Flavia Abane Ayolka, Independent Researcher, Westbrook, Maine, https://orcid.org/0009-0002-0001-7550. Code: MIT. Compiled data and documents: CC BY 4.0.

**In plain terms.** This project preserves the annual-report data behind 36,806 company-years of U.S. listed companies. It then turns them into industry benchmarks: how much companies spend on capital investment, and what they earn on the capital invested in them.

New here? Start with [docs/START_HERE.md](docs/START_HERE.md). Before quoting a number, read [docs/LIMITATIONS.md](docs/LIMITATIONS.md). The full write-up is the [technical note](paper/P1_Capital_Investment_and_ROIC.pdf).

## What it shows

1. **The typical company and the typical dollar earned very different returns.** Across 2,712 companies in 2021-2025, the median return on invested capital was 4.7% after tax. Total profit over total capital was 11.6%, because large companies dominate totals. A quarter of companies had a return below -17.7%. A benchmark must say which of these it describes.
2. **Capital intensity is an industry trait. Return on capital mostly is not.** The median company spent 2.6% of revenue on capital investment, from 0.6% in building construction to 28.0% in electric, gas, sanitary services. Industry explains about 22% of the variation in companies' capital intensity ranks, but only about 10% for return on capital.
3. **Spending more on capital did not go with higher or lower returns overall.** On a scale where 0 means no link and 1 or -1 a perfect one, the within-industry correlation is -0.02 (95% range -0.06 to 0.02). The sign changes with the measure and the industry. This is a description, not evidence of cause.
4. **The definition moves the answer.** The median return runs from 2.9% when cash is left in invested capital to 8.9% when goodwill and intangibles are taken out. The capital intensity median stays between 2.5% and 3.0% under every variant tested.
5. **The groups closest to defense are thin.** Ordnance, ship and boat building, guided missiles and space vehicles, and search and navigation equipment each have fewer than 10 listed companies with a usable return, so they are not reported alone. Pooled with aircraft and parts they give 49 companies and a median pretax return of 9.4% (95% range 5.4% to 13.9%).

![Distributions by year](paper/figures/fig1_by_year.png)

*Figure 1. Annual distributions for all in-scope industries, fiscal years 2011 to 2025. Lines are medians and bands run from the 25th to the 75th percentile across companies.*

![Industry benchmarks](paper/figures/fig2_industry_benchmarks.png)

*Figure 2. Benchmarks by SIC major group, 2021-2025, in SIC order. Dots are median companies, pale bars the 25th to 75th percentile, thin lines the 95% range of the median. Numbers in parentheses are companies with a return on invested capital.*

![Capital intensity and return](paper/figures/fig3_intensity_and_roic.png)

*Figure 3. (a) Return on invested capital by fifths of companies ranked by capital intensity inside their industry, 2021-2025. (b) Rank correlations with 95% ranges.*

## Use a benchmark in three steps

1. Open `data/processed/industry_benchmarks.csv`. Keep `window` 2021-2025 and `level` major_group_sic2 or industry_group_sic3, and find the row for the company's SIC group and the measure you want.
2. Read `p25`, `p50` and `p75`. Half of the companies in the group fall between the first and the last. `companies` is how many the row rests on, and `median_ci_low` and `median_ci_high` show how firm the median is.
3. Use these as descriptions of the past, with their spread. They are not targets or limits. Compare returns only when cash, goodwill, leases and tax are treated the same way.

## What is here

| Path | Contents |
|---|---|
| `data/processed/company_year_*.csv.gz` | 36,806 company-years for 5,123 companies, in three parts by year, each row linked to its 10-K. The Archive has them as one CSV |
| `data/processed/industry_benchmarks.csv` | Percentiles by industry, two windows, with sample sizes and 95% ranges |
| `data/processed/industry_year_percentiles.csv` | Percentiles by industry and year |
| `data/processed/association*.csv` | Tests of the link between capital intensity and return |
| `data/processed/robustness.csv` | The same benchmarks under other definitions and samples |
| `data/processed/validation_against_filings.csv` | 1,057 extracted values checked against 120 original 10-K documents |
| `data/processed/exclusion_*.csv` | What the exclusion rules removed, and borderline companies kept |
| `data/processed/qa_report.txt` | Counts and checks at every stage |
| `data/raw/` | Provenance logs, the Archive check and the reference files |
| `docs/` | Start here, limitations, codebook, methodology, verification record, glossary |
| `paper/` | Technical note (PDF, LaTeX source and Word copy), figures and `stats.json` |
| `code/` | Numbered scripts in run order, and every threshold and tag list in `code/config/` |

The annual-report rows taken from the SEC files are in the separate Archive deposit on Zenodo, because they are too large for GitHub: **Listed-Company Capital Discipline Archive: SEC annual-report data, snapshot of 27 December 2026**, https://doi.org/10.5281/zenodo.25680074

## Run it

```
pip install -r requirements.txt
# download the Archive from https://doi.org/10.5281/zenodo.25680074, unzip it, and copy its contents into data/raw/
python code/04_build.py
python code/05_analyze.py
python code/06_exclusion_mapping_audit.py
python code/08_figures.py
python code/09_manuscript.py
python code/10_docs.py
python -m pytest -q code/test_dataset.py
```

Built on Python 3.13; needs about 10 GB of memory. The random seed is fixed, so the numbers repeat. Step 07 downloads the sampled 10-K documents and needs `SEC_USER_AGENT` set to your name and email. Step 09 makes the PDF only where LaTeX with REVTeX 4.2 is installed. To start from the SEC's own files instead (5.7 GB), run `code/run_all.sh`.

## Checks done

- 1,053 of 1,057 values from 120 company-years were found automatically in the original 10-K documents, in a row with a fitting label. The other 4 were read by hand and all matched. This checks extraction, not the company's own classification.
- The data and results were rebuilt from the Archive alone and matched the published files byte for byte.
- SHA-256 checks covered all 71 SEC quarterly files.
- 13 automatic tests recompute every ratio, confirm the exclusions and check that small groups are hidden.

## Exclusions

Retail (SIC 5200-5999, which includes food service), grocery wholesale (5140-5149) and food manufacturing (2000-2099) are excluded under a conflict-of-interest rule, along with 2 companies by name. Financial companies (6000-6999) are excluded because debt is an operating input for them. See `code/config/coi_exclusions.yml` and `docs/METHODOLOGY.md`.

## Earlier work

- **DoD Contract Finance Study (2023)** (https://www.acq.osd.mil/asda/dpc/pcf/finance-study.html) compared 124 public companies using commercial data and reported capital expenditure of 2.6% of sales for the top ten aerospace and defense companies and 3.7% for the rest in its latest decade. The pooled group here, from a different source and period, gives 2.8%.
- **Damodaran (2008)** (https://doi.org/10.2139/ssrn.1105499) sets out how return on invested capital is measured and why cash is removed. This project follows that and reports the alternatives.
- **Nissim and Penman (1999)** (https://doi.org/10.2139/ssrn.161222) reported a median return on net operating assets of 10.3% for companies on the New York and American exchanges in 1963-1996. Their measure, period and exchanges differ, so the levels are not comparable.

This benchmark adds an open, rebuildable source for every number, sample sizes and ranges beside every median, sensitivity to definitions, and a check against original filings.

## AI use disclosure

Anthropic's Claude was used to assist with developing and debugging the data-processing and statistical-analysis code, running the analysis, checking extracted values against filings, and drafting and editing the documentation and technical note. All analyses reported here are executed through the reproducible pipeline in `code/`. The author set the research requirements and exclusion rules, reviewed the code and outputs, verified the reported results against the underlying sources, edited the documentation, and takes full responsibility for the research, analysis, and content.

## On Zenodo

- **Archive** (source data): https://doi.org/10.5281/zenodo.25680074
- **Benchmark** (this repository, latest version): https://doi.org/10.5281/zenodo.25681507
- **Technical note** (latest version): https://doi.org/10.5281/zenodo.25680317

## Citation

See `CITATION.cff`.
