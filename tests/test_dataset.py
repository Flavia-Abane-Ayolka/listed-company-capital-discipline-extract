"""Checks on the published files. Run: python -m pytest -q tests"""
import json
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from common import CFG, COI  # noqa: E402

X = pd.read_csv(ROOT / "data/processed/company_year.csv", low_memory=False)
BM = pd.read_csv(ROOT / "data/processed/industry_benchmarks.csv")
S = json.loads((ROOT / "outputs/stats.json").read_text())


def close(a, b, tol=2e-6):
    m = a.notna() & b.notna()
    assert m.any()
    assert (np.abs(a[m] - b[m]) <= tol * np.maximum(1, np.abs(b[m]))).all()


def test_one_row_per_company_year():
    assert not X.duplicated(["cik", "fiscal_year"]).any()
    assert X.adsh.is_unique


def test_conflict_of_interest_industries_absent():
    for r in COI["sic_ranges"].values():
        assert not X.sic.between(*r["sic"]).any()
    assert not X.cik.isin([c["cik"] for c in COI["excluded_companies"]]).any()


def test_finance_absent_and_years_in_range():
    assert not X.sic.between(*CFG["finance_sic"]).any()
    assert X.fiscal_year.between(*CFG["study_years"]).all()


def test_screens_hold():
    assert (X.revenue >= CFG["min_revenue_usd"]).all()
    assert (X.public_float > 0).all()


def test_capex_intensity_recomputes():
    close(X.capex_intensity, X.capex / X.revenue)


def test_roic_recomputes_from_published_components():
    ic = sum(X[k + "_close"] + X[k + "_open"] for k in ("debt", "equity", "mezz")) - sum(X[k + "_close"] + X[k + "_open"] for k in ("cash", "sti"))
    ic = ic / 2
    close(X.avg_ic_net, ic)
    nopat = X.ebit - X.statutory_rate * X.ebit.clip(lower=0)
    close(X.roic, (nopat / ic).where(X.roic.notna()))
    assert (X.loc[X.roic.notna(), "avg_ic_net"] >= CFG["min_avg_invested_capital_usd"]).all()


def test_dupont_identity():
    close(X.roic, X.nopat_margin * X.capital_turnover, 2e-5 * 50)


def test_tax_rate_bounds():
    assert X.statutory_rate.between(0.21, 0.35).all()
    assert (X.loc[X.fiscal_year >= 2019, "statutory_rate"].round(4) == 0.21).all()


def test_small_cells_suppressed():
    small = BM[BM.companies < CFG["min_cell_companies"]]
    assert small.suppressed.all() and small[["p10", "p25", "p50", "p75", "p90"]].isna().all().all()


def test_percentiles_ordered():
    b = BM[~BM.suppressed]
    q = b[["p10", "p25", "p50", "p75", "p90"]].to_numpy()
    assert (np.diff(q, axis=1) >= -1e-12).all()


@pytest.mark.parametrize("m", ["capex_intensity", "roic"])
def test_benchmarks_match_dataset(m):
    a, b = CFG["benchmark_window"]
    d = X[X.fiscal_year.between(a, b)].dropna(subset=[m])
    med = d.groupby("cik")[m].median()
    s = S["overall"][f"{a}-{b}|{m}"]
    assert s["companies"] == len(med)
    assert abs(s["p50"] - med.median()) < 1e-5


def test_validation_has_no_open_items():
    v = pd.read_csv(ROOT / "outputs/tables/validation_against_filings.csv")
    assert not (v.ruling == "unresolved").any()
