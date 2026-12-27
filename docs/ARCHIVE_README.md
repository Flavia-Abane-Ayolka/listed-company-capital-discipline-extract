# Listed-Company Capital Discipline Archive (SEC annual-report data, snapshot of 27 December 2026)

Compiled by Flavia Abane Ayolka, Independent Researcher, https://orcid.org/0009-0002-0001-7550.

**In plain terms.** This is the public SEC data behind the Listed-Company Capital Discipline Benchmark, captured on 27 December 2026.

| Folder or file | Contents |
|---|---|
| `sec_extract/sub_all.parquet` | Index of every annual-report filing (10-K, 10-K/A, 10-KT, 10-KT/A) in the SEC Financial Statement Data Sets, 2009 Q1 to 2026 Q3 |
| `sec_extract/num_all.parquet` | Consolidated U.S. dollar balances and full-year amounts from those filings, as reported |
| `sec_extract/pre_all.parquet` | Balance sheet, income statement and cash flow lines with the labels each company printed |
| `reference/` | Public float, SEC SIC code list, exchange listings and the Census SIC to NAICS table, as taken from each source on that date |
| `company_year.csv` | The finished dataset: 36,806 company-years, 5,123 companies, 70 columns |
| `CODEBOOK.md` | What every column of `company_year.csv` means |
| `PROVENANCE*.csv` | Source, time, size, SHA-256 fingerprint and license of every file downloaded |
| `ARCHIVE_CHECK.txt` | Fingerprint checks and row counts |
| `SHA256SUMS.txt` | A checksum for every file in this archive |

**How to use it.** Unzip it and copy the contents into `data/raw/` of https://github.com/Flavia-Abane-Ayolka/listed-company-capital-discipline-extract. The scripts from step 4 onward then rebuild every result.

**What is not here.** The 71 SEC quarterly ZIP files themselves (5.7 GB) stay at sec.gov; `PROVENANCE.csv` has each address and fingerprint. Segment-level and quarterly amounts were not kept. Statement rows of companies removed under the conflict-of-interest rule are left out; only their entries in the filing index remain.

**Rights.** These are works of the US government, in the values reported by companies. The compilation, logs and code are by the author. This is not an official government product.
