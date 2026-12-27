# Listed-Company Capital Discipline Extract

Version 1.0.0.

This project measures two things for U.S. listed companies, using only public SEC filings: how much of their revenue they spend on capital investment, and what they earn on the capital invested in them. It reports the full spread by industry, with sample sizes, so a reader can see how firm each benchmark is.

Author: Flavia Abane Ayolka, MBA, CA, Independent Researcher, Westbrook, Maine. ORCID [0009-0002-0001-7550](https://orcid.org/0009-0002-0001-7550).

Dataset: https://doi.org/10.5281/zenodo.25680074. Code: https://github.com/Flavia-Abane-Ayolka/listed-company-capital-discipline-extract.

## Main numbers

| Measure, company medians, fiscal 2021-2025 | Companies | 25th percentile | Median | 75th percentile |
|---|---|---|---|---|
| Capital expenditure / revenue | 3,122 | 1.0% | 2.6% | 6.4% |
| Return on invested capital, after tax | 2,712 | -17.7% | 4.7% | 12.5% |
| Return on invested capital, pretax | 2,712 | -17.5% | 6.0% | 15.9% |

The dataset has 36,806 company-years for 5,123 companies, fiscal 2011 to 2025. The benchmarks describe distributions. They are not rankings, targets or evidence of cause.

## What is here

| Path | Contents |
|---|---|
| `data/processed/company_year.csv` | One row per company and fiscal year, with a link to each filing. Too large for GitHub: it is in the dataset package at https://doi.org/10.5281/zenodo.25680074, and step 5 recreates it |
| `data/processed/industry_benchmarks.csv` | Percentiles by industry, two windows, four levels |
| `data/processed/industry_year_percentiles.csv` | Percentiles by industry and year |
| `data/PROVENANCE.csv`, `data/PROVENANCE_reference.csv` | Source, URL, access time, version, size, SHA-256, row counts and license for every input |
| `outputs/tables/`, `outputs/figures/`, `outputs/stats.json` | Every table, figure and headline number |
| `manuscript/` | Technical note P1 |
| `docs/METHODOLOGY.md` | Definitions, alternatives considered and reasons |
| `docs/DATA_DICTIONARY.md` | Every column |
| `docs/VALIDATION_REPORT.md` | Checks against original filings |
| `config/` | Every threshold, tag list and exclusion |
| `scripts/`, `tests/`, `run_all.sh` | The pipeline |

## Rebuild it

Needs Python 3.11 or later (built on 3.13), about 10 GB of disk and 10 GB of memory. The download is about 5.7 GB.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export SEC_USER_AGENT="Your Name your@email"   # the SEC asks automated users to identify themselves
./run_all.sh
```

On Windows, run it in Git Bash or WSL. SEC may revise a quarterly file; compare the SHA-256 in `data/PROVENANCE.csv` if your numbers differ. The SEC frames and ticker files change daily, so the copies used here are kept in `data/reference/`. The tests need `company_year.csv`. To rebuild from those copies, skip step 2.

## Exclusions

Retail (SIC 5200-5999, which includes food service), grocery wholesale (5140-5149), food manufacturing (2000-2099) and financial companies (6000-6999) are excluded. 2 companies are also excluded by name. See `config/coi_exclusions.yml` and `docs/METHODOLOGY.md`.

## License and citation

Code: MIT (`LICENSE`). Data, tables, figures and documents: CC BY 4.0 (`LICENSE-DATA`). SEC and Census source data are U.S. government works. Cite using `CITATION.cff`.
