# Verification record • 27 December 2026

*Plain-language header: how the numbers were checked, and what the checks do not cover.*

Using only the files in the Archive, steps 04 to 07 were rerun in a clean directory. The processed files and `stats.json` matched the published versions byte for byte.

That rebuild exposed one error, now corrected: the yearly coverage counts dropped excluded industries by filing instead of by company. The benchmarks were not affected.

The row-level file is `data/processed/validation_against_filings.csv`.

## 1. Against original 10-K documents

120 company-years were selected by hash within three periods and four size groups. The main 10-K document (and Exhibit 13 where used) was downloaded from EDGAR and searched for each value at the filing's own scale. This tests the pipeline against the page a reader sees, not against the XBRL it was built from. Before inline XBRL those were separate files.

**1,053 of 1,057 values (99.6%) were found automatically in a row with a fitting label.** `components_match` means the item is a sum or a derived figure, every part was found, and the parts add up. The remaining 4 were read by hand.

| item | components_match | components_unsettled | match | not_found | number_only |
|---|---|---|---|---|---|
| assets_close | 0 | 0 | 119 | 0 | 1 |
| capex | 1 | 0 | 117 | 1 | 1 |
| cash_close | 0 | 0 | 119 | 0 | 0 |
| debt_close | 102 | 1 | 0 | 0 | 0 |
| ebit | 10 | 0 | 110 | 0 | 0 |
| equity_close | 0 | 0 | 120 | 0 | 0 |
| income_tax | 0 | 0 | 117 | 0 | 0 |
| pretax_income | 0 | 0 | 118 | 0 | 0 |
| revenue | 0 | 0 | 120 | 0 | 0 |

### Values read by hand

| name | fiscal_year | item | extracted | result | ruling | note | filing |
|---|---|---|---|---|---|---|---|
| FRANKLIN COVEY CO | 2021 | assets_close | 2.497e+08 | number_only | match | Total assets row prints $249,654 thousand without a label. | https://www.sec.gov/Archives/edgar/data/886206/000088620621000040/0000886206-21-000040-index.htm |
| INTEST CORP | 2015 | capex | 5.99e+05 | number_only | match | $599 thousand is the unlabeled total row under 'Capital expenditures:' in the segment note. | https://www.sec.gov/Archives/edgar/data/1036262/000103626216000039/0001036262-16-000039-index.htm |
| SOUTHERN CO | 2022 | debt_close | 5.755e+10 | components_unsettled | match | Three lines add to $57,550 million: long-term debt 50,656, securities due within one year 4,285, notes payable 2,609. | https://www.sec.gov/Archives/edgar/data/92122/000009212223000012/0000092122-23-000012-index.htm |
| DTE ENERGY CO | 2019 | capex | 2.997e+09 | not_found | match | Cash flow lines add to $2,997 million: utility 2,724 and non-utility 273. | https://www.sec.gov/Archives/edgar/data/936340/000093634020000127/0000936340-20-000127-index.htm |

### Problems found and corrected in earlier rounds

Validation was run three times on different samples. The first two rounds exposed these rule errors. Each was fixed in the code, and the table above is from the last sample, drawn after the fixes.

1. Biogen 2018: contingent acquisition payments were tagged as capital expenditure by the filer and added to the total. Lines whose printed label names contingent consideration or a business acquisition are now dropped (72 lines in all filings).
2. Debt reported under standard tags missing from the map (for example medium-term notes, other bank borrowings) was not counted. Unmapped balance sheet lines are now matched on their printed label.
3. Ebix 2020: a long-term debt line was rejected because its label mentioned deferred financing costs. The label test now ignores "net of" wording.

What this does not test: whether the filer chose the right classification, and whether a line that appears nowhere in the map or label rules was missed. In 17 sampled company-years no debt was extracted; that absence was not checked by hand.

## 2. Internal checks

`python -m pytest -q code/test_dataset.py` recomputes every ratio from the published components, confirms the exclusions and screens, checks that small cells are suppressed, and confirms that benchmark medians reproduce from the company file.

Balance sheets must balance within 1%. 734 company-years failed that test or lacked a prior-year balance sheet and were dropped.

## 3. Restatements

First-reported values against the comparative figure in the next annual report:

| item | pairs | changed_over_0_5pct | changed_over_5pct | changed_over_25pct |
|---|---|---|---|---|
| Revenue | 29989 | 0.06669 | 0.04632 | 0.01874 |
| Operating income | 29410 | 0.09854 | 0.06352 | 0.03332 |
| Capital expenditure | 28697 | 0.04858 | 0.03443 | 0.01812 |
| Total assets | 30101 | 0.05289 | 0.008372 | 0.002525 |

## 4. Known gaps in the data

| Issue | Company-years |
|---|---|
| No capital expenditure line found (left missing) | 673 |
| Capital expenditure with a negative sign (left missing) | 97 |
| Interest expense over 1% of assets but no debt line found (ROIC left missing) | 205 |
| Average invested capital under $10 million (ROIC left missing) | 4,821 |
| Operating income derived from pretax income and interest | 2,120 |
| Capital expenditure found by label, not tag | 751 |
