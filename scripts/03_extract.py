#!/usr/bin/env python3
"""Step 3. Pull annual-report rows out of the quarterly ZIPs into compact parquet files.

Keeps, for forms 10-K, 10-K/A, 10-KT and 10-KT/A:
  sub   all submission records
  num   consolidated, unsegmented U.S. dollar facts that are balances (qtrs 0) or annual flows (qtrs 4)
  pre   non-parenthetical balance sheet, income statement and cash flow lines (tag and label)
Nothing is corrected or imputed here. One set of files per source quarter; safe to resume.
"""
import tempfile, zipfile, sys
from pathlib import Path
import duckdb
from common import RAW, INT

CSV = "delim='\t', header=true, quote='', escape='', all_varchar=true, strict_mode=false, null_padding=true"
only = set(sys.argv[1:])
for z in sorted(RAW.glob("20*q*.zip")):
    q = z.stem
    if (only and q not in only) or (INT / f"pre_{q}.parquet").exists():
        continue
    with tempfile.TemporaryDirectory(dir=INT) as t, zipfile.ZipFile(z) as f:
        for m in ("sub", "num", "pre"):
            f.extract(f"{m}.txt", t)
        con = duckdb.connect()
        con.execute("set memory_limit='9GB'; set threads=2")
        con.execute(f"""create table sub as select adsh, cast(cik as bigint) cik, name, try_cast(sic as int) sic, countryba, stprba,
            countryinc, former, changed, afs, wksi, fye, form, period, fy, fp, filed, accepted, prevrpt, instance, try_cast(nciks as int) nciks, '{q}' src
            from read_csv('{t}/sub.txt', {CSV}) where form in ('10-K','10-K/A','10-KT','10-KT/A','10-K405')""")
        con.execute(f"copy sub to '{INT}/sub_{q}.parquet' (format parquet, compression zstd)")
        con.execute(f"""copy (select n.adsh, n.tag, n.version, n.ddate, cast(n.qtrs as int) qtrs, try_cast(n.value as double) val
            from read_csv('{t}/num.txt', {CSV}) n semi join sub using (adsh)
            where n.uom='USD' and (n.segments is null or n.segments='') and (n.coreg is null or n.coreg='')
              and n.qtrs in ('0','4') and n.value is not null) to '{INT}/num_{q}.parquet' (format parquet, compression zstd)""")
        con.execute(f"""copy (select p.adsh, cast(p.report as int) report, cast(p.line as int) line, p.stmt, p.tag, p.version, p.plabel, p.negating
            from read_csv('{t}/pre.txt', {CSV}) p semi join sub using (adsh)
            where p.stmt in ('BS','IS','CF','CI') and p.inpth='0') to '{INT}/pre_{q}.parquet' (format parquet, compression zstd)""")
        n = [con.execute(f"select count(*) from '{INT}/{m}_{q}.parquet'").fetchone()[0] for m in ("sub", "num", "pre")]
        print(q, *n, flush=True)
