# Build spec

*Plain-language header: the one-page plan the code follows. You do not need to open it unless you want the technical detail.*

- **Archetypes:** open dataset (Archive) plus benchmark (industry tables).
- **Question:** How much do U.S. listed companies spend on capital investment and earn on invested capital, by industry, and do the two move together?
- **Unit:** company and fiscal year (dataset); company median over the window (benchmark).
- **Population:** 10-K filers with a public float above zero, fiscal 2011 to 2025, revenue of at least $10 million, outside the excluded industries.
- **Capital intensity:** capital expenditure / revenue.
- **Return on invested capital:** operating income after tax / average (debt + equity + redeemable interests - cash - short-term investments). Left blank under $10 million of capital.
- **Tax:** federal statutory rate; the pretax measure is reported beside it.
- **Benchmarks:** 10th to 90th percentiles by SIC division, two-digit and three-digit group. Hidden when fewer than 10 companies.
- **Main test:** Spearman rank correlation inside SIC major groups.
- **Uncertainty:** 1,000 resamples of whole companies.
- **Conflict-of-interest rule:** a company that ever filed under an excluded SIC code is removed from every year.
- **Changed after seeing output:** see the last section of [METHODOLOGY.md](METHODOLOGY.md).
- **Licenses:** code MIT; compiled data and documents CC BY 4.0; the underlying federal records are US government works.
