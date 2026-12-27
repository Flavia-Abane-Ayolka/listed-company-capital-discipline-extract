#!/usr/bin/env python3
"""Step 8. Figures, drawn only from the published tables."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import FixedLocator, FuncFormatter, PercentFormatter
from common import CFG, FIG, OUT, TAB

BLUE, RUST, GREY = "#1F5A8A", "#B4532A", "#6B6B6B"
plt.rcParams.update({"font.size": 8, "axes.titlesize": 9, "axes.labelsize": 9, "xtick.labelsize": 7.5, "ytick.labelsize": 7.5, "legend.fontsize": 8, "axes.spines.top": False,
                     "axes.spines.right": False, "legend.frameon": False, "axes.titlelocation": "left", "savefig.dpi": 300, "savefig.bbox": "tight", "font.family": "DejaVu Sans"})
WIN = f"{CFG['benchmark_window'][0]}-{CFG['benchmark_window'][1]}"
bm = pd.read_csv(OUT / "industry_benchmarks.csv")
yr = pd.read_csv(OUT / "industry_year_percentiles.csv")


def fig2_industry_benchmarks():
    """Benchmarks by SIC major group, in SIC order."""
    g = bm[(bm.level == "major_group_sic2") & (bm.window == WIN) & (bm.suppressed == False)].copy()
    g["sic2"] = g.group.astype(int)
    c = g[g.metric == "capex_intensity"].set_index("sic2")
    r = g[g.metric == "roic"].set_index("sic2")
    k = sorted(set(c.index) & set(r.index))
    fig, ax = plt.subplots(1, 2, figsize=(7.0, 8.6), sharey=True, gridspec_kw=dict(wspace=0.05))
    y = range(len(k))
    for a, d, col in ((ax[0], c, BLUE), (ax[1], r, RUST)):
        d = d.loc[k]
        a.hlines(y, d.p25, d.p75, color=col, alpha=.35, lw=4, label="Middle half of companies")
        a.hlines(y, d.median_ci_low, d.median_ci_high, color=col, lw=1.4, label="95% interval of the median")
        a.plot(d.p50, y, "o", ms=4, color=col, label="Median company")
        a.set_ylim(len(k) - .3, -.7)
        a.grid(axis="y", color="#EEEEEE", lw=.6)
        a.set_axisbelow(True)
        a.tick_params(axis="y", length=0)
    ax[0].set_xscale("log")
    ax[0].xaxis.set_major_locator(FixedLocator([.005, .01, .02, .05, .1, .2, .5]))
    ax[0].xaxis.set_minor_locator(FixedLocator([]))
    ax[0].xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v*100:g}%"))
    ax[0].set_yticks(list(y), [f"{i:02d}  {c.loc[i, 'title']}  ({int(r.loc[i, 'companies'])})" for i in k])
    ax[0].set_xlabel("Capital expenditure / revenue (log scale)")
    ax[1].set_xlim(-.6, .45)
    ax[1].axvline(0, color=GREY, lw=.8)
    ax[1].xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    ax[1].set_xlabel("Return on invested capital, after tax")
    for j, i in enumerate(k):
        if r.loc[i, "p25"] < -.6:
            ax[1].annotate("", (-.6, j), (-.57, j), arrowprops=dict(arrowstyle="->", color=RUST, lw=1))
    h, l = ax[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncols=3, bbox_to_anchor=(.45, 0))
    fig.subplots_adjust(bottom=.085, top=.98)
    return fig


def fig1_by_year():
    """All industries in scope, by fiscal year."""
    fig, ax = plt.subplots(1, 2, figsize=(7.0, 2.8), gridspec_kw=dict(wspace=.52))
    for a, m, col, t in ((ax[0], "capex_intensity", BLUE, "Capital expenditure / revenue"), (ax[1], "roic", RUST, "Return on invested capital, after tax")):
        d = yr[(yr.level == "all") & (yr.metric == m)].sort_values("fiscal_year")
        a.fill_between(d.fiscal_year, d.p25, d.p75, color=col, alpha=.2, lw=0)
        a.plot(d.fiscal_year, d.p50, "-o", ms=3, color=col)
        x = d.fiscal_year.iloc[-1] + .5
        for p, s in (("p75", "75th pct."), ("p50", "Median"), ("p25", "25th pct.")):
            a.text(x, d[p].iloc[-1], s, va="center", fontsize=7.5)
        a.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
        a.set_ylabel(t)
        a.set_xlabel("Fiscal year")
        a.set_xticks(range(2011, 2026, 4))
        a.set_xlim(2010.6, 2025.4)
    ax[0].set_ylim(0, None)
    ax[1].axhline(0, color=GREY, lw=.8, zorder=0)
    return fig


def fig3_intensity_and_roic():
    """How the two measures line up."""
    q = pd.read_csv(TAB / "roic_by_capex_quintile.csv")
    s = pd.read_csv(TAB / "association.csv")
    fig, ax = plt.subplots(1, 2, figsize=(7.0, 3.3), gridspec_kw=dict(wspace=1.25, width_ratios=[1, .95]))
    a = ax[0]
    a.vlines(q.quintile, q.roic_p25, q.roic_p75, color=RUST, alpha=.35, lw=9)
    a.vlines(q.quintile, q.median_ci_low, q.median_ci_high, color=RUST, lw=1.6)
    a.plot(q.quintile, q.roic_median, "o", color=RUST, ms=5)
    a.axhline(0, color=GREY, lw=.8, zorder=0)
    a.set_xticks(q.quintile, [f"{i}\n{v*100:.1f}%" for i, v in zip(q.quintile, q.median_capex_intensity)])
    a.set_xlim(.5, 5.5)
    a.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    a.set_ylabel("Return on invested capital, after tax")
    a.set_xlabel("Fifths of companies by capital intensity in\ntheir industry (median intensity below)")
    b = ax[1]
    names = ["All industries pooled", "Ranked in own industry", "  Profitable only", "  Revenue $1 billion or more", "  2011-2025", "  Opening capital", "  Capex / depreciation", "  Capital without goodwill",
             "Between industry medians", "In company, same year", "In company, next year"]
    y = range(len(s))
    b.hlines(y, s.ci_low, s.ci_high, color=BLUE, lw=1.4)
    b.plot(s.spearman_rho, y, "o", color=BLUE, ms=4)
    b.axvline(0, color=GREY, lw=.8, zorder=0)
    b.set_yticks(list(y), names)
    b.set_ylim(len(s) - .4, -.6)
    b.tick_params(axis="y", length=0)
    b.set_xlabel("Rank correlation (95% interval)")
    for x, l in zip(ax, "ab"):
        x.text(-.02, 1.04, l, transform=x.transAxes, fontweight="bold", fontsize=11, ha="right")
    return fig


if __name__ == "__main__":
    for f in (fig1_by_year, fig2_industry_benchmarks, fig3_intensity_and_roic):
        fg = f()
        fg.savefig(FIG / f"{f.__name__}.png")
        plt.close(fg)
