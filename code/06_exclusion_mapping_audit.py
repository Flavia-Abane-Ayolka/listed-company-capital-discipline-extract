#!/usr/bin/env python3
"""Step 6. Audit how well SIC ranges stand in for the NAICS exclusions.

Uses the Census Bureau 1987 SIC to 2002 NAICS concordance. Reports (a) excluded SIC codes that map to
NAICS industries outside the rule (over-exclusion), (b) NAICS industries inside the rule that map from SIC
codes outside the ranges (possible leaks), (c) remaining companies whose SIC code or name suggests a
retail, grocery, food or restaurant business.
"""
import re
import pandas as pd
from common import COI, INT, REF, TAB, WORK

c = pd.read_excel(REF / "1987_SIC_to_2002_NAICS.xls", dtype=str)
c.columns = ["sic", "sic_title", "naics", "naics_title"][: c.shape[1]]
c = c.dropna(subset=["sic", "naics"])
c["sic"] = pd.to_numeric(c.sic.str.extract(r"(\d+)")[0], errors="coerce")
c["naics"] = c.naics.str.strip()
R = [v["sic"] for v in COI["sic_ranges"].values()]
inside = c.sic.map(lambda s: any(a <= s <= b for a, b in R))
rule = c.naics.str.match(r"44|45|4244|311|722")
c["sic_excluded"], c["naics_in_rule"] = inside, rule
over = c[inside & ~rule]
leak = c[~inside & rule]
X = pd.read_parquet(WORK / "company_year_full.parquet")
n = X.groupby("sic").cik.nunique()
over.assign(kind="over-exclusion: SIC excluded, NAICS outside rule").to_csv(TAB / "sic_naics_over_exclusion.csv", index=False)
leak = leak.assign(kind="possible leak: NAICS in rule, SIC not excluded", companies_in_sample_with_this_sic=leak.sic.map(n).fillna(0).astype(int))
leak.sort_values("companies_in_sample_with_this_sic", ascending=False).to_csv(TAB / "sic_naics_possible_leaks.csv", index=False)

KW = r"\b(food|foods|grocer\w*|supermarket\w*|restaurant\w*|pizza|burger|kitchen|coffee|bakery|bakeries|snack\w*|dairy|meats?|poultry|produce|farms?|beverage\w*|brew\w*|catering|dining|cafe|grill|diner|stores?|retail|outlet|mart)\b"
last = X.sort_values("fiscal_year").groupby("cik").agg(name=("name", "last"), sic=("sic", "last"), first_year=("fiscal_year", "min"), last_year=("fiscal_year", "max"), company_years=("adsh", "size"))
r1 = last[last.name.str.contains(KW, case=False, regex=True)].assign(reason="name keyword")
near = {5150: "farm-product raw materials wholesale", 5180: "beer, wine and spirits wholesale", 5190: "miscellaneous nondurable wholesale", 6794: "patent owners and lessors (franchisors)",
        100: "agricultural crops", 200: "agricultural livestock", 900: "fishing", 700: "agricultural services"}
r2 = last[last.sic.isin(near) & ~last.index.isin(r1.index)]
r2 = r2.assign(reason=r2.sic.map(near))
rev = pd.concat([r1, r2]).reset_index().sort_values(["reason", "name"])
rev.to_csv(TAB / "exclusion_review_list.csv", index=False)
print("concordance rows", len(c), "| excluded SIC to NAICS outside rule:", len(over), "rows,", over.sic.nunique(), "codes | rule NAICS from other SIC:", len(leak), "rows,", leak.sic.nunique(), "codes")
print("companies in sample carrying a leak SIC code:", int(X[X.sic.isin(leak.sic)].cik.nunique()), "| review list:", len(rev))
if __name__ == "__main__":
    print(over.groupby("naics").size().to_string()[:900]); print(leak.sort_values("companies_in_sample_with_this_sic", ascending=False).drop_duplicates("sic").head(15)[["sic", "sic_title", "naics", "naics_title", "companies_in_sample_with_this_sic"]].to_string()); print(rev[["name", "sic", "reason"]].to_string())
