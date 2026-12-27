# Reading the benchmark

Start with the [results](../README.md) and [limitations](LIMITATIONS.md). Each row of the company file is one company in one fiscal year. Each benchmark row is one industry, and each company counts once in it, at its median over the window. Counts vary because some company-years lack a usable measure.

| Population | Company-years | Companies |
|---|---:|---:|
| All in the dataset, fiscal 2011-2025 | 36,806 | 5,123 |
| Both measures available | 30,765 | 4,318 |
| Capital intensity benchmark, 2021-2025 | 11,943 | 3,122 |
| Return on invested capital benchmark, 2021-2025 | 10,402 | 2,712 |

| Measure, company medians, 2021-2025 | 25th percentile | Median | 75th percentile |
|---|---:|---:|---:|
| Capital expenditure / revenue | 1.0% | 2.6% | 6.4% |
| Return on invested capital, after tax | -17.7% | 4.7% | 12.5% |
| Return on invested capital, before tax | -17.5% | 6.0% | 15.9% |

For comparisons, select a SIC group in the [benchmark table](../data/processed/industry_benchmarks.csv). Check the number of companies and the range of the median, and look at [other definitions](../data/processed/robustness.csv). Words you may not know are in the [glossary](GLOSSARY.md). The benchmarks describe companies as they reported. They cannot say what a company should earn or spend.
