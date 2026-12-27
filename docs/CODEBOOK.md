# Codebook

*Plain-language header: what every column means. Keep it open while you check the data.*

## company_year.csv

36,806 rows, 70 columns. Key: `cik` + `fiscal_year`. Ratios are decimals (0.05 is 5%).

| column | type | definition | filled |
|---|---|---|---|
| cik | integer | SEC Central Index Key, the company identifier | 100.0% |
| name | text | Registrant name at filing date | 100.0% |
| fiscal_year | integer | Fiscal year; year-ends in January to May belong to the prior year | 100.0% |
| period_end | text | Balance sheet date, rounded by SEC to month-end | 100.0% |
| filed_date | text | Date filed | 100.0% |
| adsh | text | EDGAR accession number | 100.0% |
| form | text | Form type | 100.0% |
| filing_url | text | Link to the filing index on EDGAR | 100.0% |
| source_quarter | text | SEC quarterly file the row came from | 100.0% |
| sic | integer | SIC code EDGAR held at the filing date | 100.0% |
| sic2 | integer | SIC major group (first two digits) | 100.0% |
| major_group | text | Major group title | 100.0% |
| sic3 | integer | SIC industry group (first three digits) | 100.0% |
| division | text | SIC division | 100.0% |
| public_float | number | Market value held by non-affiliates, from the cover page, USD | 100.0% |
| exchange_listed_now | true/false | On NYSE, Nasdaq or Cboe in the SEC ticker file on the access date | 100.0% |
| revenue | number | Total revenue, USD | 100.0% |
| revenue_tag | text | XBRL tag used for revenue | 100.0% |
| ebit | number | Operating income; if not reported, pretax income plus interest expense, USD | 98.2% |
| ebit_source | text | reported or derived | 98.2% |
| statutory_rate | number | Federal statutory rate, blended by days for years straddling 2018-01-01 | 100.0% |
| nopat | number | ebit less statutory_rate times positive ebit, USD | 98.2% |
| capex | number | Capital expenditure from the cash flow statement, USD | 97.9% |
| capex_source | text | standard (mapped tag) or label_match (printed label) | 98.1% |
| capex_n_lines | number | Number of mapped cash flow lines added | 100.0% |
| capex_line_absent | true/false | True if a cash flow statement exists but no capital expenditure line was found | 100.0% |
| software_capex | number | Payments to buy or develop software, USD; not in capex | 7.0% |
| dep_amort | number | Depreciation and amortization, USD | 95.1% |
| interest_expense | number | Interest expense, USD | 81.9% |
| pretax_income | number | Income before income tax, USD | 91.9% |
| income_tax | number | Income tax expense, USD | 93.0% |
| net_income | number | Net income, USD | 97.5% |
| cfo | number | Operating cash flow, USD | 84.8% |
| rd_expense | number | Research and development expense on the income statement, USD | 40.3% |
| assets_close | number | Total assets, year-end, USD | 100.0% |
| assets_open | number | Total assets, prior year-end from the same filing, USD | 100.0% |
| cash_close | number | Cash and cash equivalents (0 if no line), year-end, USD | 100.0% |
| cash_open | number | Cash and cash equivalents (0 if no line), prior year-end from the same filing, USD | 100.0% |
| sti_close | number | Short-term investments (0 if no line), year-end, USD | 100.0% |
| sti_open | number | Short-term investments (0 if no line), prior year-end from the same filing, USD | 100.0% |
| debt_close | number | Interest-bearing debt and finance leases (0 if no line), year-end, USD | 100.0% |
| debt_open | number | Interest-bearing debt and finance leases (0 if no line), prior year-end from the same filing, USD | 100.0% |
| debt_found_close | true/false | True if a debt line was found on the closing balance sheet | 100.0% |
| equity_close | number | Total equity including noncontrolling interests, year-end, USD | 99.9% |
| equity_open | number | Total equity including noncontrolling interests, prior year-end from the same filing, USD | 99.9% |
| mezz_close | number | Redeemable equity and noncontrolling interests (0 if no line), year-end, USD | 100.0% |
| mezz_open | number | Redeemable equity and noncontrolling interests (0 if no line), prior year-end from the same filing, USD | 100.0% |
| ppe_net_close | number | Net property, plant and equipment, year-end, USD | 90.9% |
| ppe_net_open | number | Net property, plant and equipment, prior year-end from the same filing, USD | 91.1% |
| goodwill_intang_close | number | Goodwill and intangible assets (0 if no line), year-end, USD | 100.0% |
| goodwill_intang_open | number | Goodwill and intangible assets (0 if no line), prior year-end from the same filing, USD | 100.0% |
| avg_ic_net | number | Average invested capital: debt + equity + redeemable interests - cash - short-term investments, USD | 99.9% |
| avg_ic_gross | number | Same without removing cash and investments, USD | 99.9% |
| avg_ic_oper | number | Assets - cash - short-term investments - non-debt current liabilities, average, USD | 97.9% |
| capex_intensity | number | capex / revenue | 97.9% |
| capex_intensity_zero_filled | number | capex / revenue, absent lines set to zero | 99.7% |
| capex_intensity_with_software | number | (capex + software_capex) / revenue | 97.9% |
| capex_to_dep | number | capex / dep_amort | 93.1% |
| capex_to_avg_ppe | number | capex / average net property | 89.3% |
| roic | number | nopat / avg_ic_net; blank if avg_ic_net is under $10 million or debt is undetected | 84.9% |
| roic_pretax | number | ebit / avg_ic_net | 84.9% |
| roic_gross_cash | number | nopat / avg_ic_gross | 92.9% |
| roic_operating_approach | number | nopat / avg_ic_oper | 87.4% |
| roic_ex_goodwill | number | nopat / (avg_ic_net - average goodwill and intangibles) | 74.9% |
| roic_effective_tax | number | As roic, using the company's effective rate limited to 0-50% | 78.8% |
| roic_opening_capital | number | nopat / opening invested capital | 84.0% |
| nopat_margin | number | nopat / revenue | 98.2% |
| capital_turnover | number | revenue / avg_ic_net | 86.5% |
| debt_undetected | true/false | Interest expense over 1% of assets but no debt line found | 100.0% |
| in_core_sample | true/false | Both capex_intensity and roic available | 100.0% |

## industry_benchmarks.csv

| column | definition |
|---|---|
| window | 2021-2025 (headline) or the full period |
| level | all, division, major_group_sic2, industry_group_sic3, or aerospace_defense_related_pool |
| group, title | SIC code and title |
| metric | capex_intensity, roic, roic_pretax, nopat_margin, capital_turnover, capex_to_dep |
| companies, company_years | Sample size |
| p10 to p90 | Percentiles across companies; each company counts once, at its median over the window |
| mean_winsorized | Mean after limiting values to the 1st and 99th percentiles |
| median_ci_low, median_ci_high | 95% bootstrap interval of the median |
| aggregate_ratio | Sum of numerators over sum of denominators |
| suppressed | True when fewer than 10 companies; statistics left blank |

## industry_year_percentiles.csv

Same measures by fiscal year. Here each company-year counts once.
