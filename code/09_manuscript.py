#!/usr/bin/env python3
"""Step 9. Build the P1 technical note. Every result is read from the pipeline's output files."""
import json
import pandas as pd
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from common import CFG, FIG, OUT, ROOT, TAB

S = json.loads((ROOT / "paper/stats.json").read_text())
AU = json.loads((ROOT / "AUTHORS.json").read_text())["authors"][0]
bm = pd.read_csv(OUT / "industry_benchmarks.csv")
att = pd.read_csv(TAB / "attrition.csv").set_index("step")
cov = pd.read_csv(TAB / "coverage_by_year.csv").set_index("fiscal_year")
ass = pd.read_csv(TAB / "association.csv")
api = pd.read_csv(TAB / "association_by_industry.csv").set_index("sic2")
qt = pd.read_csv(TAB / "roic_by_capex_quintile.csv").set_index("quintile")
rob = pd.read_csv(TAB / "robustness.csv")
rs = pd.read_csv(TAB / "restatement_check.csv").set_index("item")
ex = pd.read_csv(TAB / "exclusion_audit.csv").set_index("rule")
V = pd.read_csv(TAB / "validation_against_filings.csv")
yr = pd.read_csv(OUT / "industry_year_percentiles.csv")
over, leak = pd.read_csv(TAB / "sic_naics_over_exclusion.csv"), pd.read_csv(TAB / "sic_naics_possible_leaks.csv")
review = pd.read_csv(TAB / "exclusion_review_list.csv")
W, FULL = S["window"], f"{CFG['study_years'][0]}-{CFG['study_years'][1]}"
O = S["overall"]
c5, r5, p5 = O[f"{W}|capex_intensity"], O[f"{W}|roic"], O[f"{W}|roic_pretax"]
AD = S["ad_pool"]


def pc(v, d=1):
    return f"{v*100:.{d}f}%".replace("-", "\u2212")


def n(v):
    return f"{int(v):,}"


def rho(v):
    return f"{v:.2f}".replace("-", "\u2212") if abs(v) >= .005 else "0.00"


def a_(i):
    r = ass.iloc[i]
    return f"{rho(r.spearman_rho)} (95% interval {rho(r.ci_low)} to {rho(r.ci_high)})"


from common import COI
_k = len(COI["excluded_companies"])
NAMED = ("The author's current and former employers were checked against the source files, and none appears as a filer. "
         f"{['No', 'One', 'Two', 'Three'][_k] if _k < 4 else _k} {'company' if _k == 1 else 'companies'} known to the author as {'a client' if _k == 1 else 'clients'} of a former employer {'was' if _k == 1 else 'were'} removed by name from every year.")


def rb(measure, variant):
    return rob[(rob.measure == measure) & (rob.variant == variant)].iloc[0]


def ind(sic, metric, col="p50", level="major_group_sic2"):
    t = bm[(bm.level == level) & (bm.window == W) & (bm.metric == metric) & (bm.group.astype(str) == str(sic))]
    return t.iloc[0][col]


def yv(m, y, p="p50"):
    return yr[(yr.level == "all") & (yr.metric == m) & (yr.fiscal_year == y)].iloc[0][p]


D = Document()
BLOCKS = []  # the same content, for the journal layout
sec = D.sections[0]
sec.page_width, sec.page_height = Inches(8.5), Inches(11)
for m in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
    setattr(sec, m, Inches(1))
st = D.styles
st["Normal"].font.name, st["Normal"].font.size = "Cambria", Pt(11)
st["Normal"].element.rPr.rFonts.set(qn("w:eastAsia"), "Cambria")
st["Normal"].paragraph_format.space_after, st["Normal"].paragraph_format.line_spacing = Pt(7), 1.12
for k, z in (("Title", 19), ("Heading 1", 14), ("Heading 2", 12)):
    s = st[k]
    s.font.name, s.font.size, s.font.bold, s.font.color.rgb = "Cambria", Pt(z), True, RGBColor(0x1F, 0x3A, 0x5A)
    for att_ in ("w:asciiTheme", "w:hAnsiTheme"):
        rf = s.element.rPr.rFonts
        if rf is not None and rf.get(qn(att_)) is not None:
            del rf.attrib[qn(att_)]
    s.paragraph_format.keep_with_next = True
    s.paragraph_format.space_before, s.paragraph_format.space_after = Pt(0 if k == "Title" else 14), Pt(6)


def P(t, style=None, italic=False, size=None, align=None, keep=False, log=True):
    if log:
        BLOCKS.append(("p", t, style))
    p = D.add_paragraph(style=style)
    for i, x in enumerate(t.split("**")):
        r = p.add_run(x)
        r.bold, r.italic = i % 2 == 1, italic
        if size:
            r.font.size = Pt(size)
    if align:
        p.alignment = align
    p.paragraph_format.keep_with_next = keep
    return p


def H(t, l=1):
    BLOCKS.append(("h", t, l))
    D.add_heading(t, l)


def shade(c, col):
    e = OxmlElement("w:shd")
    for a, b in (("val", "clear"), ("color", "auto"), ("fill", col)):
        e.set(qn("w:" + a), b)
    c._tc.get_or_add_tcPr().append(e)


def T(head, rows, widths, cap, size=8.5):
    BLOCKS.append(("t", head, rows, cap))
    P(cap, size=10, keep=True, log=False)
    t = D.add_table(rows=1, cols=len(head))
    t.style = "Table Grid"
    t.autofit = False
    for i, h in enumerate(head):
        t.rows[0].cells[i].text = h
        shade(t.rows[0].cells[i], "DCE6F0")
    e = OxmlElement("w:tblHeader")
    e.set(qn("w:val"), "true")
    t.rows[0]._tr.get_or_add_trPr().append(e)
    for i, w_ in enumerate(widths):
        t.columns[i].width = Inches(w_)
    for r in rows:
        c = t.add_row().cells
        for i, v in enumerate(r):
            c[i].text = str(v)
    for k, r in enumerate(t.rows):
        cs = OxmlElement("w:cantSplit")
        r._tr.get_or_add_trPr().append(cs)
        for i, c in enumerate(r.cells):
            c.width = Inches(widths[i])
            for p in c.paragraphs:
                p.paragraph_format.space_after, p.paragraph_format.line_spacing = Pt(1), 1
                p.paragraph_format.keep_with_next = k < len(t.rows) - 1
                if i:
                    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
                for q in p.runs:
                    q.font.size, q.bold = Pt(size), k == 0
    D.add_paragraph().paragraph_format.space_after = Pt(2)


def FIGURE(f, cap, w=6.4):
    BLOCKS.append(("f", f, cap))
    p = D.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(FIG / f"{f}.png"), width=Inches(w))
    P(cap, size=10, log=False)


# footer page number
fp = sec.footer.paragraphs[0]
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
for ty, tx in (("begin", None), (None, "PAGE"), ("end", None)):
    r = fp.add_run()
    if ty:
        e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), ty)
    else:
        e = OxmlElement("w:instrText"); e.text = tx
    r._r.append(e)

TITLE = "Capital Investment and Return on Invested Capital in Listed Companies: Industry Benchmarks from SEC Financial Statement Data"
BLOCKS.append(("title", TITLE))
D.add_paragraph(TITLE, style="Title")
P(f"{AU['name']}\n{AU['affiliation']}\n{AU['email']}  |  ORCID {AU['orcid']}")

H("Abstract")
P(f"The Department of Defense is asking how commercial benchmarks and return on invested capital (ROIC) might inform its profit policy. This note builds a reproducible, public benchmark of two measures for U.S. listed companies: capital expenditure divided by revenue, and ROIC. The source is the SEC Financial Statement Data Sets. After screening, the dataset holds {n(S['n_company_years'])} company-years for {n(S['n_companies'])} companies in fiscal years {FULL}; both measures are available for {n(S['n_core_company_years'])}. Retail, grocery wholesale, food manufacturing, food service and financial companies are excluded. "
  f"In {W} the median company spent {pc(c5['p50'])} of revenue on capital expenditure and earned {pc(r5['p50'])} on invested capital after tax ({pc(p5['p50'])} before tax). A quarter of companies had an ROIC below {pc(r5['p25'])}. Industry membership explains about {S['between_share']['capex_intensity']*100:.0f}% of the variation in companies' capital intensity ranks but only about {S['between_share']['roic']*100:.0f}% for ROIC. No general association between the two measures appears across companies: the rank correlation inside industries is {a_(1)}. The sign differs between industries and with the choice of measure. "
  f"The results support using industry distributions, with their spread and sample size, as reference points. They do not support a single industry return figure, and they do not show that capital spending raises or lowers returns.")
P("**Keywords:** capital expenditure; return on invested capital; industry benchmarks; XBRL; SEC Financial Statement Data Sets; defense profit policy; weighted guidelines")

H("1. Introduction")
P("On December 10, 2026 the Defense Acquisition Regulations System published a request for information on modernizing Department of Defense (DoD) profit policy [1]. It asks how contractors should document private investment that affects profit (question 1), what a structured approach anchored in commercial indicators such as ROIC should consider (question 4), which commercial indices, sector classifications or peer groups to use and how to adjust them (question 7), and what safeguards would keep benchmarks from becoming profit caps (question 13). Those questions assume that commercial benchmarks exist in usable form. Many are sold by data vendors, and their adjustments are hard for a contracting officer, a small supplier or a member of the public to inspect.")
P("This note supplies an open alternative and examines how far it can be trusted. It asks three questions:")
for t in ("What are the distributions of capital expenditure intensity and ROIC by industry among U.S. listed companies outside the excluded sectors?",
          "How much of the variation lies between industries, and how sensitive are the benchmarks to definitions that reasonable analysts would dispute?",
          "Is there a consistent association between capital intensity and ROIC? No answer was assumed. Definitions, screens and tests were fixed in a configuration file before results were examined, except for the rule corrections described in Section 4.6, an adjustment to one tax variant, and the pooled group in Section 5.3, which was added once four small groups proved unreportable."):
    P(t, "List Number")
P("The contribution is descriptive. It is a documented public dataset, benchmark tables that report spread and sample size next to every median, and an account of where the benchmarks fail.")

H("2. Related literature")
P("**Measuring returns.** Damodaran [2] defines ROIC as after-tax operating income over the book value of debt and equity less cash, and explains that cash is removed because its income is not in operating income. He prefers opening capital and notes that some analysts use the average. Nissim and Penman [3] separate operating from financing activities and split the return on net operating assets into margin and turnover. For companies on the New York and American exchanges in 1963-1996 they report a median return on net operating assets of 10.3% and a negative rank correlation between margin and turnover. Their measure, period and exchanges differ from those used here, so the levels are not directly comparable. Both sources motivate reporting several definitions rather than one.")
P("**Investment and performance.** Guti\u00e9rrez and Philippon [4] find that U.S. business investment since the early 2000s has been low relative to what market valuations would predict. They link the gap to intangibles, concentration and ownership, and describe the evidence as correlation. Their subject is the level of investment, not the return on it, so it does not predict the sign of the association measured here.")
P("**Industry classification.** Hoberg and Phillips [5] argue that fixed codes such as SIC and NAICS rarely move companies that change business and do not let industries themselves change. In their data, three-digit SIC groups explain 28% of the variation in operating margin, against about 43% for industries built from the text of 10-K filings. That limitation applies here, because SIC is the code the SEC publishes.")
P("**Defense contractor profitability.** Wang and San Miguel [6] matched 112 large listed defense contractors to companies in the same industry and year of similar size. Contractors earned about one percentage point more on assets, with less consistent evidence for operating margin. DoD's 2023 Contract Finance Study [7] compared 124 public companies using commercial data and reported that defense companies did better than commercial counterparts on eight of nine measures. It also cautioned that a contract profit rate is not an annualized return.")

H("3. Data")
P(f"**Primary source.** The SEC Financial Statement Data Sets [8] contain the numeric facts on the primary financial statements of XBRL filings, as filed. All {71} quarterly files available on December 27, 2026 (2009 Q1 to 2026 Q3) were downloaded from sec.gov. The provenance log records the URL, access time, file version, size, SHA-256 hash and row counts of each file.")
P("**Companion sources.** Public float came from the SEC's XBRL frames service, industry titles from the SEC's SIC code list, current exchange listings from the SEC ticker file, and the SIC to NAICS mapping from the Census Bureau concordance [9]. All are U.S. government works. No employer data, templates, forecasts or methods were used.")
P(f"**Study period.** XBRL reporting was phased in: companies with a float above $5 billion for periods ending on or after June 15, 2009, other large accelerated filers from June 15, 2010, and all others from June 15, 2011 [10]. Coverage follows that schedule. The number of in-scope companies rises from {n(cov.loc[2010,'companies'])} in fiscal 2010, when median assets were ${cov.loc[2010,'median_assets_musd']/1000:.1f} billion, to {n(cov.loc[2011,'companies'])} in fiscal 2011, when they were ${cov.loc[2011,'median_assets_musd']/1000:.2f} billion. Starting earlier would describe only very large companies. The period therefore runs from fiscal 2011 to 2025. Fiscal 2025 covers year-ends through May 2026 and is almost fully filed by September 30, 2026. Years ending January to May are assigned to the prior year. An alternative start in 2009 was rejected for selection, and a start in 2019, which would give one lease standard throughout, was rejected because it discards eight comparable years.")
P("**What \u201clisted\u201d means here.** The source files do not state whether a company is listed. A company-year counts as listed when it filed a 10-K and reported a public float above zero, which is contemporaneous evidence of publicly held common equity. This includes companies traded over the counter. Today's exchange list was not used as the screen because it would drop companies that have since failed or been acquired. It appears as a robustness check.")

H("3.1 Conflict-of-interest exclusions", 2)
P(f"The following were removed before any statistic was computed: retail trade and food service (SIC 5200-5999), grocery wholesale (SIC 5140-5149) and food manufacturing (SIC 2000-2099). The rule applies to the company, not the year: a company that carried an excluded code in any annual filing is removed from every year. This removed {n(att.iloc[3].companies - att.iloc[4].companies)} companies and {n(att.iloc[3].filings_or_company_years - att.iloc[4].filings_or_company_years)} company-years, of which {n(ex.iloc[3].company_years_in_range)} were caught only by the all-years rule. " + NAMED)
P(f"SIC and NAICS do not map one to one. In the Census concordance, {over.sic.nunique()} excluded SIC codes also lead to NAICS industries outside the rule (beverage manufacturing and wholesale trade agents among them), so the rule removes somewhat more than NAICS would. In the other direction, parts of {leak.sic.nunique()} SIC codes outside the ranges map to excluded NAICS industries, mostly wholesalers that sell by retail method. EDGAR assigns one code per company, so a diversified company may keep some excluded activity. The package lists {len(review)} remaining companies whose name or neighboring code suggests a closer look, several of them produce growers. They were kept because their SIC codes fall outside the rule.")

H("4. Methods")
H("4.1 Sample construction", 2)
rows = [(k, n(v.filings_or_company_years), n(v.companies)) for k, v in att.iterrows()]
T(["Step", "Filings or company-years", "Companies"], rows, [4.5, 1.1, .9], "**Table 1.** Sample construction")
P("One original 10-K is kept per company and fiscal year. Amendments are set aside from the main file, and transition reports are excluded because they do not cover twelve months. Financial companies (SIC 6000-6999) are excluded because debt is an operating input for them. Companies with revenue under $10 million are excluded because ratios to very small denominators are not informative. Consolidated facts are used; segment and co-registrant facts are not.")
H("4.2 Capital expenditure intensity", 2)
P(f"Capital expenditure intensity is capital expenditure divided by revenue. Revenue is the denominator because contract profit is negotiated on cost and price, which are flows of the same kind. Capital expenditure is the sum of the distinct lines for property, plant, equipment and comparable productive assets on the cash flow statement. Oil and gas development is included; reserve acquisitions count only when no development line is reported. Purchased and developed software is reported separately. Where no mapped tag was used, a line was accepted if its printed label described capital expenditure ({pc(S['prior_year_share_label_match'])} of company-years). A missing line is treated as missing, not zero, in the main results. Alternatives (depreciation, or net property, as the denominator) are in the dataset.")
H("4.3 Return on invested capital", 2)
P("ROIC is net operating profit after tax (NOPAT) divided by average invested capital:")
P("ROIC = [EBIT \u2212 t \u00d7 max(EBIT, 0)] / average(debt + equity + redeemable interests \u2212 cash \u2212 short-term investments)", italic=True, align=WD_ALIGN_PARAGRAPH.CENTER)
P(f"EBIT is reported operating income. Where it is not reported ({pc(S['ebit_derived_share'])} of company-years) it is pretax income plus interest expense. The tax rate t is the federal statutory rate, 35% before 2018 and 21% after, blended by days for fiscal years that straddle January 1, 2018. A statutory rate keeps one-time tax items out of the measure, at the cost of ignoring state and foreign taxes. Because the rate change alone raises after-tax returns, pretax ROIC is reported beside it. Pretax ROIC is also closer to contract profit, which is negotiated before income tax.")
P("Invested capital follows the financing approach and uses average balances from the same filing, so both balance sheets are on the same accounting basis. Three choices matter. First, cash is removed, following [2]; the alternative is reported. Second, operating lease liabilities are not counted as debt, because counting them would create a break when the new lease standard took effect around 2019. Third, ROIC is computed only when average invested capital is at least $10 million, since near-zero or negative capital makes the ratio meaningless. That third rule is not neutral, as Section 6 explains.")
H("4.4 Industry groups and benchmarks", 2)
P(f"Industries are SIC major groups (two digits) and industry groups (three digits), using the code EDGAR held at each filing date. The company is the unit of analysis: each company contributes its median over the {W} window, and percentiles are taken across companies. This prevents companies with more years from counting more. Cells with fewer than {CFG['min_cell_companies']} companies are suppressed. Intervals for medians come from {n(CFG['bootstrap_reps'])} bootstrap samples of companies. Industries appear in SIC order, not ranked.")
H("4.5 Association", 2)
P("Spearman rank correlation is used because both measures are heavily skewed. The main test ranks companies inside their major group. Variants change the sample, the timing and the measures. A within-company version removes industry-year averages and company averages and resamples whole companies. These tests describe co-movement. They have no design that would identify cause, and one link is mechanical: capital expenditure enters invested capital, the denominator of ROIC.")
H("4.6 Restatements, errors and validation", 2)
nm_ = V[V.result.isin(["match", "components_match"])]
man = V[(V.ruling == "match") & ~V.result.isin(["match", "components_match"])]
P(f"The main file uses first-reported values. The next year's 10-K also prints the prior year, so each value was compared with its later version. Revenue changed by more than 0.5% in {pc(rs.loc['Revenue','changed_over_0_5pct'])} of pairs, operating income in {pc(rs.loc['Operating income','changed_over_0_5pct'])}, and capital expenditure in {pc(rs.loc['Capital expenditure','changed_over_0_5pct'])}. These include reclassifications for discontinued operations as well as corrections.")
P(f"For validation, {V.adsh.nunique()} company-years were drawn within period and size strata. For each, the 10-K document that readers see was downloaded from EDGAR and searched for {V['item'].nunique()} extracted items. Of {n(len(V))} values, {n(len(nm_))} ({pc(len(nm_)/len(V))}) were found in a table row with a fitting label, directly or as components that add up to the extracted figure. The other {len(man)} were read by hand and {'all were' if (V.ruling == 'match').all() else str(int((man.ruling == 'match').sum())) + ' were'} confirmed. "
  "Two earlier validation rounds exposed rule errors: an acquisition payment filed under a capital expenditure tag, debt filed under tags missing from the map, and a debt line rejected because its label mentioned financing costs. The rules were corrected and the reported result is from a new sample drawn afterward. This check confirms extraction, not the filer's own classification.")

H("5. Results")
H("5.1 Overall distributions", 2)


def row(lbl, o, f=pc):
    return (lbl, n(o["companies"]), *[f(o[k]) for k in ("p10", "p25", "p50", "p75", "p90")])


T(["Measure", "Companies", "10th", "25th", "Median", "75th", "90th"],
  [row("Capital expenditure / revenue", c5), row("ROIC, after tax", r5), row("ROIC, pretax", p5), row("NOPAT margin", O[f"{W}|nopat_margin"]),
   row("Revenue / invested capital", O[f"{W}|capital_turnover"], lambda v: f"{v:.2f}"), row("Capital expenditure / depreciation", O[f"{W}|capex_to_dep"], lambda v: f"{v:.2f}")],
  [2.2, .8, .7, .7, .7, .7, .7], f"**Table 2.** Distributions across companies, {W} (company medians)")
P(f"The median company spent {pc(c5['p50'])} of revenue on capital expenditure (95% interval {pc(c5['median_ci_low'])} to {pc(c5['median_ci_high'])}). Total capital expenditure divided by total revenue was {pc(c5['aggregate_ratio'])}, because large capital-intensive companies dominate totals. Median after-tax ROIC was {pc(r5['p50'])} ({pc(r5['median_ci_low'])} to {pc(r5['median_ci_high'])}), while total NOPAT over total invested capital was {pc(r5['aggregate_ratio'])}. The typical company and the typical dollar earned very different returns. A benchmark must say which one it describes.")
P(f"The lower tail is long. The 25th percentile of ROIC was {pc(r5['p25'])}, reflecting loss-making small companies: {S['negative_roic_share_small']*100:.0f}% of companies with revenue under $100 million had a negative median ROIC, against {S['negative_roic_share_large']*100:.0f}% of those with $1 billion or more. A benchmark built only from profitable or surviving companies would look much higher.")
FIGURE("fig1_by_year", f"**Figure 1.** Annual distributions for all in-scope industries, fiscal years {FULL}. Lines are medians and bands run from the 25th to the 75th percentile across companies.")
P(f"Median capital intensity moved from {pc(yv('capex_intensity', 2011))} in fiscal 2011 to {pc(yv('capex_intensity', 2025))} in fiscal 2025, and median ROIC from {pc(yv('roic', 2011))} to {pc(yv('roic', 2025))} (Figure 1), with a low of {pc(yv('roic', 2020))} in 2020. These series mix changes inside companies with changes in which companies are listed, so they are not evidence of a common trend. The 2018 tax rate cut also lifts after-tax figures from that year.")
H("5.2 Industry benchmarks", 2)
FIGURE("fig2_industry_benchmarks", f"**Figure 2.** Benchmarks by SIC major group, {W}, in SIC order. Dots are median companies, pale bars the 25th to 75th percentile, thin lines the 95% bootstrap interval of the median. Numbers in parentheses are companies with ROIC. Arrows mark ranges that continue below \u221260%.", 6.1)
g = bm[(bm.level == "major_group_sic2") & (bm.window == W) & (bm.suppressed == False)]
hi, lo = g[g.metric == "capex_intensity"].sort_values("p50").iloc[-1], g[g.metric == "capex_intensity"].sort_values("p50").iloc[0]
P(f"Capital intensity separates industries clearly. Median values run from {pc(lo.p50)} in {lo.title.lower()} to {pc(hi.p50)} in {hi.title.lower()} (Figure 2). ROIC separates them much less. Industry membership accounts for {S['between_share']['capex_intensity']*100:.0f}% of the variance in companies' capital intensity ranks and {S['between_share']['roic']*100:.0f}% of the variance in their ROIC ranks. Half of the industry medians lie within {S['industry_median_roic_iqr']*100:.1f} percentage points of each other, and in {S['industries_with_wider_spread_inside']} of {S['n_industries_reported']} industries the middle half of companies spans more than that. Several medians have wide intervals because the industry has fewer than 25 companies. Full tables for {S['n_industries_reported']} major groups and {S['n_sic3_reported']} three-digit groups with ROIC are in the dataset.")
H("5.3 Aerospace and defense-related groups", 2)
rr = []
for g3, nm3 in ((366, "Communications equipment"), (367, "Electronic components"), (372, "Aircraft and parts"), (737, "Computer programming and data processing"), (873, "Research and testing services")):
    a, b = [bm[(bm.level == "industry_group_sic3") & (bm.window == W) & (bm.metric == m) & (bm.group.astype(str) == str(g3))].iloc[0] for m in ("capex_intensity", "roic_pretax")]
    rr.append((f"{g3} {nm3}", int(b.companies), f"{pc(a.p25)} / {pc(a.p50)} / {pc(a.p75)}", f"{pc(b.p25)} / {pc(b.p50)} / {pc(b.p75)}", f"{pc(b.median_ci_low)} to {pc(b.median_ci_high)}"))
rr.append(("348, 372, 373, 376, 381 pooled", int(AD["roic_pretax"]["companies"]), " / ".join(pc(AD["capex_intensity"][k]) for k in ("p25", "p50", "p75")), " / ".join(pc(AD["roic_pretax"][k]) for k in ("p25", "p50", "p75")),
           f"{pc(AD['roic_pretax']['median_ci_low'])} to {pc(AD['roic_pretax']['median_ci_high'])}"))
T(["SIC group", "Companies", "Capex / revenue 25th / median / 75th", "Pretax ROIC 25th / median / 75th", "95% interval, median pretax ROIC"], rr, [1.9, .75, 1.45, 1.55, 1.0], f"**Table 3.** Groups relevant to defense supply, {W}")
P("SIC codes describe products, not customers. These groups contain companies with little defense work, and omit defense work done by companies classified elsewhere, so Table 3 is not a profile of defense contractors.")
P(f"Sample size is the main finding here. Ordnance (348), ship and boat building (373), guided missiles and space vehicles (376), and search and navigation equipment (381) each have fewer than ten listed companies with a usable ROIC in {W} and are suppressed. Pooled with aircraft and parts (372), a step taken after seeing how small they were, they give {int(AD['roic_pretax']['companies'])} companies and a median pretax ROIC of {pc(AD['roic_pretax']['p50'])}, with a 95% interval of {pc(AD['roic_pretax']['median_ci_low'])} to {pc(AD['roic_pretax']['median_ci_high'])}. "
  f"As an outside check, total capital expenditure over total revenue for the pooled group was {pc(AD['capex_intensity']['aggregate_ratio'])}. DoD's 2023 study [7] reported 2.6% for the top ten aerospace and defense companies and 3.7% for the rest in its latest decade, from a different database and period.")
H("5.4 Capital intensity and ROIC", 2)
FIGURE("fig3_intensity_and_roic", f"**Figure 3.** (a) ROIC by fifths of companies ranked by capital intensity inside their major group, {W}: median, its 95% interval, and 25th to 75th percentile range. (b) Rank correlations with 95% intervals. The rows from \u201cProfitable only\u201d to \u201cCapital without goodwill\u201d vary the within-industry test.")
P(f"There is no general association across companies. The pooled rank correlation is {a_(0)}, and the within-industry correlation is {a_(1)}. A near-zero rank correlation can hide a curve, and there is a mild one: median ROIC is {pc(qt.loc[1,'roic_median'])} in the lowest fifth of capital intensity, {pc(qt.loc[3,'roic_median'])} in the middle fifth and {pc(qt.loc[5,'roic_median'])} in the highest. Both ends contain many loss-making companies: {qt.loc[1,'share_negative_roic']*100:.0f}% of the lowest fifth and {qt.loc[5,'share_negative_roic']*100:.0f}% of the highest had a negative median ROIC, against {qt.loc[3,'share_negative_roic']*100:.0f}% in the middle.")
P(f"The answer also changes with the measure. When investment is scaled by depreciation, which gauges expansion rather than capital intensity, the correlation is positive, {a_(6)}. When goodwill and intangibles are removed from capital, it is negative, {a_(7)}. Among profitable companies it is weakly negative, {a_(2)}. Inside companies over time, years of above-average capital intensity go with slightly lower ROIC in the same year, {a_(9)}, and in the next, {a_(10)}. New assets enter invested capital at once and may earn later, so a negative sign over such short horizons is partly arithmetic.")
s_neg, s_pos = api[api.ci_high < 0], api[api.ci_low > 0]
P(f"Industries differ. Of {len(api)} major groups with at least 30 companies, the within-group correlation is clearly negative in {len(s_neg)} (" + "; ".join(f"{r.title.lower()}, {rho(r.spearman_rho)}" for _, r in s_neg.iterrows()) + f"), clearly positive in {len(s_pos)} (" + "; ".join(f"{r.title.lower()}, {rho(r.spearman_rho)}" for _, r in s_pos.iterrows()) + f"), and indistinguishable from zero in {len(api)-len(s_neg)-len(s_pos)}. These intervals are not adjusted for testing {len(api)} groups, so single results should be read as leads, not findings.")

H("6. Robustness")
show = [("capex_intensity", v) for v in ("Baseline", "No capital expenditure line treated as zero", "Capitalized software added", "Public float of at least $75 million", "On NYSE, Nasdaq or Cboe today")] + \
       [("roic", v) for v in ("Baseline", "Pretax", "Cash left in invested capital", "Operating approach (assets less cash less operating current liabilities)", "Goodwill and intangibles removed", "Effective tax rate, limited to 0-50%", "Opening instead of average capital",
                              "Public float of at least $75 million", "On NYSE, Nasdaq or Cboe today", "Excluding fiscal year 2021", "Values as restated in the next annual report", "Same companies and years, first-reported values")]
rr = []
for m, v in show:
    r = rb(m, v)
    rr.append((("Capex / revenue: " if m == "capex_intensity" else "ROIC: ") + v[0].lower() + v[1:] if not v.startswith("On NYSE") else ("Capex / revenue: " if m == "capex_intensity" else "ROIC: ") + "on NYSE, Nasdaq or Cboe today", n(r.companies), pc(r.p25), pc(r["median"]), pc(r.p75), f"{r.industry_rank_correlation:.2f}"))
T(["Variant", "Companies", "25th", "Median", "75th", "Rank correlation of industry medians with baseline"], rr, [3.1, .75, .6, .65, .6, .9], f"**Table 4.** Sensitivity of benchmarks to definitions and samples, {W}")
gw, op, cash = rb("roic", "Goodwill and intangibles removed"), rb("roic", "Operating approach (assets less cash less operating current liabilities)"), rb("roic", "Cash left in invested capital")
P(f"Capital intensity is stable: the median stays between {pc(rob[rob.measure=='capex_intensity']['median'].min())} and {pc(rob[rob.measure=='capex_intensity']['median'].max())} and industry order barely changes. ROIC is not. The median is {pc(cash['median'])} when cash stays in capital, {pc(op['median'])} under the operating approach, and {pc(gw['median'])} when goodwill and intangibles are removed. The last change also reorders industries (rank correlation {gw.industry_rank_correlation:.2f}), which shows how unevenly goodwill is spread across industries. Any use of ROIC as a benchmark must fix the definition first.")
dr = pd.read_csv(TAB / "roic_missing_by_industry.csv").set_index("sic2")
P(f"Missing values are not random. Average invested capital is below $10 million in {pc(S['low_ic_share'])} of company-years, which leaves ROIC undefined, and this is most common where cash is close to or above debt plus equity, as in chemicals and pharmaceuticals ({pc(dr.loc[28,'share_low_capital'],0)} of company-years). In building construction, {pc(dr.loc[15,'share_without_roic'],0)} of company-years lack ROIC, mainly because homebuilders often report neither operating income nor interest expense on the income statement. Using later restated values changes the median little for the same companies ({pc(rb('roic','Values as restated in the next annual report')['median'])} against {pc(rb('roic','Same companies and years, first-reported values')['median'])}).")

H("7. Implications")
H("7.1 Capital allocation", 2)
P("For a company or an investor, the results argue against reading capital intensity as a sign of discipline or of waste. Companies with similar capital intensity in the same industry earn widely different returns. Industry distributions can show whether a plan is unusual. They cannot show whether it is right.")
H("7.2 Federal acquisition policy", 2)
P("DoD's weighted guidelines already reward facilities capital: the DFARS factor assigns equipment a normal value of 17.5% with a range of 10% to 25%, and land and buildings 0% [11]. The notice asks what commercial indicators could add. The evidence here bears on four of its questions.")
for t in (f"**Benchmarks and peer groups (question 7).** A public, inspectable benchmark is feasible, but SIC groups closest to defense are thin. Four of the five aerospace and defense-related groups cannot be reported alone. Peer groups would need pooling, stated minimum sizes, or a different classification.",
          f"**ROIC in a structured approach (question 4).** Reasonable definitions move the overall median between {pc(rob[(rob.measure=='roic')]['median'].min())} and {pc(rob[(rob.measure=='roic')]['median'].max())}, a range as large as many differences between industries. If ROIC is used, the treatment of cash, goodwill, leases and tax should be written into the policy. Pretax figures align better with contract profit. ROIC is an annual return on capital, and contract profit is a margin on cost, so one cannot be substituted for the other without an estimate of the capital a contract employs and for how long.",
          "**Documenting private investment (question 1).** Company-level capital expenditure can be verified from audited, public filings for listed companies. It does not show which contract, program or facility the investment served, and unlisted suppliers are not covered. Contract-level documentation would still be needed.",
          f"**Safeguards against caps (question 13).** The spread inside industries is wide and industry explains about {S['between_share']['roic']*100:.0f}% of ROIC rank variation. Publishing ranges, sample sizes and intervals, rather than a single median, would make misuse as a cap harder."):
    P(t, "List Bullet")
P("This note does not estimate the cost of capital, so it cannot say whether any industry earns more than its cost of capital. It also does not measure profit on defense contracts.")

H("8. Limitations")
for t in ("**Coverage.** Only companies filing 10-Ks with a public float are included. Private companies, most small suppliers and foreign filers on Forms 20-F or 40-F are absent.",
          "**Industry codes.** One SIC code describes a whole company. Codes can be out of date, and diversified companies are placed in one group.",
          "**Tagging.** Results depend on tags chosen by filers. Mapped tags and label matching leave some values missing, and unusual debt or capital expenditure lines can be misclassified. Some companies split capital expenditure across lines the map only partly captures; at least one large utility (NextEra Energy) reports major projects under its own labels, which understates its total.",
          "**Accounting measures.** Book values ignore inflation, asset age and most internally developed intangibles. Research spending is expensed, which matters for pharmaceuticals and software.",
          "**Leases.** Operating leases are outside invested capital, so companies that lease look less capital intensive and may show higher ROIC than companies that own.",
          "**Tax.** Statutory federal rates ignore state, foreign and deferred tax.",
          "**Selection.** Requiring $10 million of revenue and of invested capital removes start-ups and some cash-rich companies.",
          "**Association, not cause.** Nothing here identifies the effect of investment on returns."):
    P(t, "List Number 2")

H("9. Conclusion")
P(f"Public SEC data can support open, reproducible benchmarks of capital intensity and ROIC for U.S. listed companies. Capital intensity benchmarks are stable and differ clearly by industry. ROIC benchmarks are sensitive to definition, vary more inside industries than between them, and rest on few companies in the groups closest to defense. No general association between the two measures was found, and the direction of the weak associations that do appear depends on the industry, the measure and the comparison. Used with their ranges and definitions, these benchmarks can inform a discussion of profit policy. They should not be read as targets or limits.")

H("Data and code availability")
P("The Archive on Zenodo (https://doi.org/10.5281/zenodo.25680074) holds the annual-report data taken from the SEC files, the reference files, the company-year dataset, the codebook and the provenance logs. The Benchmark on GitHub (https://github.com/Flavia-Abane-Ayolka/listed-company-capital-discipline-extract) holds the benchmark tables, validation file, documentation and all code, which rebuilds every table, figure and number in this note from the Archive. Source data are public at sec.gov.")
H("Conflict of interest")
P("The author is an independent researcher. Retail, grocery wholesale, food manufacturing and food service companies were excluded under a standing conflict-of-interest rule. " + NAMED + " No employer data, templates, forecasts, methods or confidential information were used. The views are the author's own.")
H("Funding")
P("This research received no funding.")
H("Use of artificial intelligence")
P("Anthropic's Claude was used to assist with developing and debugging the data-processing and statistical-analysis code, running the analysis, checking extracted values against filings, and drafting and editing the documentation and technical note. All analyses reported here are executed through the reproducible pipeline in the project repository. The author set the research requirements and exclusion rules, reviewed the code and outputs, verified the reported results against the underlying sources, edited the documentation, and takes full responsibility for the research, analysis, and content.")
H("Author contributions")
P(f"{AU['name']}: conceptualization, research requirements, exclusion rules, code review and verification of results.")

H("References")
REFS = json.loads((ROOT / "docs/references.json").read_text())
for i, r in enumerate(REFS, 1):
    p = P(f"[{i}] {r['text']}", size=9.5)
    p.paragraph_format.left_indent, p.paragraph_format.first_line_indent = Inches(.35), Inches(-.35)
D.core_properties.author, D.core_properties.title = AU["name"], "Capital Investment and Return on Invested Capital in Listed Companies"
out = ROOT / "paper" / "P1_Capital_Investment_and_ROIC.docx"
D.save(out)
print("saved", out.name)

import journal_layout
journal_layout.render(BLOCKS, AU, REFS)
