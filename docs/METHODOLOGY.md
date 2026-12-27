# Methodology

*Plain-language header: the technical detail behind each measure. You do not need it to read the results.*

This file explains how each number is made and why. The technical note gives the short version. All thresholds are in `code/config/config.yml` and all tag lists in `code/config/tags.yml`.

## Pipeline

| Step | Script | Does |
|---|---|---|
| 1 | `01_download.py` | Downloads every SEC quarterly file; logs URL, version, SHA-256, row counts |
| 2 | `02_fetch_reference.py` | Public float, tickers, SIC titles, Census concordance |
| 3 | `03_extract.py` | Keeps annual-report rows: consolidated U.S. dollar balances and annual flows |
| 4 | `04_build.py` | Harmonizes tags, applies exclusions and screens, computes measures |
| 5 | `05_analyze.py` | Benchmarks, association tests, robustness, headline numbers |
| 6 | `06_exclusion_mapping_audit.py` | Tests the SIC ranges against the NAICS rule |
| 7 | `07_validate_filings.py` | Checks a sample against the 10-K documents |
| 8-10 | `08_figures.py`, `09_manuscript.py`, `10_docs.py` | Figures, technical note, documents and website page |
| 11 | `11_package_archive.py` | Checks fingerprints and builds the Zenodo Archive |

## Unit, period and dates

One row is one company (CIK) in one fiscal year. Year-ends from January to May belong to the prior year, the convention used by major commercial databases. The closing balance sheet is the date nearest the reported period (within 31 days). The opening balance sheet is the comparative in the same filing, 320 to 410 days earlier. Annual flows are facts that cover four quarters and end on the closing date.

## Duplicates, amendments and restatements

- The first original 10-K for a year-end is kept. 10-K/A filings are set aside. Transition reports (10-KT) are excluded because they do not cover twelve months.
- The same statements filed under two company numbers are kept once, under the number with the larger public float.
- If a filing gives two different values for the same tag and date, the value is treated as missing.
- First-reported values are the main series because they are what was known at the time. The comparative in the next 10-K gives the restated value, used as a robustness check.

## Items

**Revenue.** First tag present in a fixed order that puts totals ahead of components (`Revenues`, `SalesRevenueNet`, utility totals, then contract revenue).

**Capital expenditure.** Distinct mapped lines on the face of the cash flow statement are added, since lines on a statement are additive unless one is a subtotal. Oil and gas development is included. Reserve purchases count only when no development line exists. Lines labeled as contingent consideration or business acquisitions are dropped. If no mapped line exists, a line whose printed label describes capital expenditure is used. Negative values are left missing.

**Operating income.** `OperatingIncomeLoss`; if absent, pretax income plus interest expense. The fallback includes nonoperating items such as interest income.

**Debt.** Current, noncurrent and unclassified debt and finance lease lines on the balance sheet are added. A total such as `LongTermDebt` counts only when no noncurrent component is present. Unmapped lines are added when their printed label names debt. Operating leases are excluded. If no debt line is found but interest expense exceeds 1% of assets, ROIC is left missing.

**Invested capital.** Debt + total equity + redeemable interests - cash - short-term investments, averaged over opening and closing balances.

## Choices and alternatives

| Choice | Alternatives | Reason |
|---|---|---|
| Capital expenditure / revenue | / depreciation, / net property, / assets | Matches contract pricing, which is a flow; others are in the dataset |
| Financing approach | Operating approach | Operating approach brings operating lease and pension liabilities into capital and creates a break in 2019; reported as a check |
| Remove cash | Keep cash | Its income is not in operating income |
| Average capital | Opening capital | Reduces distortion from acquisitions during the year; opening reported as a check |
| Statutory tax | Effective, cash | Avoids one-time tax items; pretax is reported because the 2018 rate change shifts after-tax figures |
| No tax benefit on losses | Symmetric tax | A loss company may not realize the benefit |
| Company medians, then percentiles | Pool all company-years | Each company counts once |
| Percentiles | Means | Ratios are heavily skewed |
| Exclude financials | Include | Debt is an operating input there |
| Suppress under 10 companies | 5, 20 | A median and quartiles from fewer than 10 are not stable |

## Conflict-of-interest exclusions

| Rule | SIC range used | Notes |
|---|---|---|
| Retail, NAICS 44-45 | 5200-5999 | |
| Food service, NAICS 722 | 5810-5813, inside 5200-5999 | |
| Grocery wholesale, NAICS 4244 | 5140-5149 | |
| Food manufacturing, NAICS 311 | 2000-2099 | Also removes beverages, which NAICS puts in 312 |
| Individually named companies | by company number | Listed in `code/config/coi_exclusions.yml`; removed from every year |

A company is removed from all years if it ever filed an annual report under an excluded code. SEC data carry SIC only, so NAICS exclusions cannot be applied directly. The Census concordance works at establishment level, while EDGAR gives one code per company. The audit files are `data/processed/sic_naics_over_exclusion.csv`, `sic_naics_possible_leaks.csv` and `exclusion_review_list.csv`. No statistic was computed for excluded industries.

## Changes made after seeing output

Tag and label rules were corrected three times after validation (see `VERIFICATION.md`). The effective tax variant was changed to keep loss years. The pooled aerospace group and the interval on the fifths were added. No threshold in `config.yml` was changed.
