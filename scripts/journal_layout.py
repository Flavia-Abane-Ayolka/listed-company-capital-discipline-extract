"""Typeset the technical note as a two-column journal article (REVTeX 4.2, Palatino).

Called by 09_manuscript.py with the same text blocks that make the Word file, so both carry the same words and numbers.
Writes manuscript/latex/ and, where pdflatex is installed, the PDF.
"""
import importlib.util
import re
import shutil
import subprocess
from pathlib import Path
from common import ROOT

TEX = ROOT / "manuscript" / "latex"
NAME = "P1_Capital_Investment_and_ROIC"
FIGNO = {"figure_2.png": ("figure_1", "fig1"), "figure_1.png": ("figure_2", "fig2"), "figure_3.png": ("figure_3", "fig3")}

PRE = r"""\documentclass[aps,prd,twocolumn,10pt,letterpaper,nofootinbib,superscriptaddress,floatfix]{revtex4-2}
\usepackage[T1]{fontenc}
\usepackage[utf8]{inputenc}
\usepackage{mathpazo}
\usepackage{microtype}
\usepackage{amsmath,graphicx,array,enumitem,xcolor}
\usepackage{caption}
\captionsetup{justification=centering,labelsep=colon,font=normalsize}
\captionsetup[table]{name=TABLE}
\captionsetup[figure]{name=FIG.}
\usepackage[colorlinks=true,linkcolor=red,citecolor=blue,urlcolor=blue]{hyperref}
\usepackage{orcidlink}
\urlstyle{same}
\setlist{leftmargin=*,itemsep=2pt,topsep=3pt,parsep=0pt}
\renewcommand{\arraystretch}{1.08}
\newcolumntype{L}[1]{>{\raggedright\arraybackslash}p{#1}}
\setcounter{topnumber}{3}\setcounter{dbltopnumber}{3}
\renewcommand{\topfraction}{.95}\renewcommand{\dbltopfraction}{.95}\renewcommand{\textfraction}{.05}
\renewcommand{\floatpagefraction}{.75}\renewcommand{\dblfloatpagefraction}{.75}
\emergencystretch=1.5em
"""


def esc(t):
    urls = []

    def keep(m):
        u = m.group(0).rstrip(".,;)")
        urls.append(u)
        return f"@@{len(urls)-1}@@" + m.group(0)[len(u):]
    t = re.sub(r"https?://\S+", keep, t)
    t = t.replace("\\", r"\textbackslash{}")
    for a in "%&$#_":
        t = t.replace(a, "\\" + a)
    t = re.sub(r"(?<![\w-])(?<!Doc\. )(?<!Release No\. )(\d+)-(\d+)(?![\w-])", r"\1--\2", t)
    t = re.sub(r"\u2212(\d[\d.,]*)", r"$-$\1", t)
    for a, b in (("\u2212", "$-$"), ("\u201c", "``"), ("\u201d", "''"), ("\u2019", "'"), ("\u2013", "--"), ("\u00d7", r"$\times$")):
        t = t.replace(a, b)
    for i, u in enumerate(urls):
        t = t.replace(f"@@{i}@@", r"\url{" + u + "}")
    return t


def txt(t):
    t = esc(t)
    t = re.sub(r"\[(\d+)\]", r"\\cite{r\1}", t)
    t = re.sub(r"Section (\d(?:\.\d)?)", r"Sec.~\\ref{s\1}", t)
    t = re.sub(r"Table (\d)", r"Table~\\ref{t\1}", t)
    t = re.sub(r"Figure (\d)", r"Fig.~\\ref{f\1}", t)
    return re.sub(r"\*\*(.+?)\*\*", r"\\textbf{\1}", t)


def cap(t):
    m = re.match(r"\*\*(Table|Figure) (\d)\.\*\* (.*)", t, re.S)
    return m.group(2), txt(m.group(3))


def table(head, rows, caption):
    k, c = cap(caption)
    one = len(head) == 3
    env = "table" if one else "table*"
    first = {3: "L{1.75in}", 7: "l", 5: "l", 6: "l"}[len(head)]
    long = max(len(str(r[0])) for r in rows) > 60 and not one
    if long:
        first = "L{3.0in}"
    # long headings wrap inside their own small box
    def h(x):
        words = {"Filings or company-years": r"Filings or\\company-years", "Capex / revenue 25th / median / 75th": r"Capex / revenue\\25th / median / 75th",
                 "Pretax ROIC 25th / median / 75th": r"Pretax ROIC\\25th / median / 75th", "95% interval, median pretax ROIC": r"95\% interval,\\median pretax ROIC",
                 "Rank correlation of industry medians with baseline": r"Rank correlation\\with baseline$^{\rm a}$"}
        return r"\begin{tabular}[b]{@{}c@{}}" + words[x] + r"\end{tabular}" if x in words else esc(x)
    b = [rf"\begin{{{env}}}[t]", rf"\caption{{\label{{t{k}}}{c}}}", r"\begin{ruledtabular}", r"\footnotesize" if len(head) != 7 else r"\small",
         r"\begin{tabular}{" + first + "r" * (len(head) - 1) + "}", " & ".join(h(x) for x in head) + r" \\ \colrule"]
    prev = None
    strut = r"\rule{0pt}{2.6ex}"
    for r in rows:
        grp = str(r[0]).split(":")[0]
        if long and prev and grp != prev:
            b.append(r"\colrule")
            strut = r"\rule{0pt}{2.6ex}"
        prev = grp
        b.append(strut + " & ".join(esc(str(v)) for v in r) + r" \\")
        strut = ""
    b += [r"\end{tabular}", r"\end{ruledtabular}"]
    if long:
        b.append(r"\par\vspace{3pt}\raggedright\footnotesize $^{\rm a}$ Rank correlation of industry medians with the baseline.")
    return "\n".join(b + [rf"\end{{{env}}}"])


def render(blocks, au, refs):
    TEX.mkdir(parents=True, exist_ok=True)
    spec = importlib.util.spec_from_file_location("figs", Path(__file__).with_name("08_figures.py"))
    figs = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(figs)
    for src, (dst, _) in FIGNO.items():
        f = getattr(figs, src.replace("figure_", "fig")[:-4])()
        f.savefig(TEX / f"{dst}.pdf", metadata={"CreationDate": None})
        figs.plt.close(f)
    title = next(b[1] for b in blocks if b[0] == "title")
    name = esc(au["name"])
    out = [PRE + r"\hypersetup{pdftitle={" + esc(title) + "},pdfauthor={" + name + "}}", r"\begin{document}", r"\title{" + esc(title) + "}",
           r"\author{" + name + r"\,\orcidlink{" + au["orcid"] + "}}", r"\email{" + au["email"] + "}", r"\affiliation{" + esc(au["affiliation"]) + "}"]
    i = [b[0:2] for b in blocks].index(("h", "Abstract"))
    out += [r"\begin{abstract}", txt(blocks[i + 1][1]) + r"\\[2pt]", r"\noindent " + txt(blocks[i + 2][1]), r"\end{abstract}", r"\maketitle"]
    lst = None
    for b in blocks[i + 3:]:
        kind = b[0]
        want = {"List Number": "enumerate", "List Number 2": "enumerate", "List Bullet": "itemize"}.get(b[2]) if kind == "p" else None
        if lst and want != lst:
            out.append(rf"\end{{{lst}}}")
            lst = None
        if kind == "h":
            t, lv = b[1], b[2]
            if t == "References":
                break
            m = re.match(r"(\d(?:\.\d)?)\.? (.*)", t)
            cmd = "section" if lv == 1 else "subsection"
            out.append((rf"\{cmd}{{{esc(m.group(2))}}}\label{{s{m.group(1)}}}" if m else rf"\{cmd}*{{{esc(t)}}}") + "\n")
        elif kind == "p" and b[1].startswith("ROIC = ["):
            out.append(r"""\begin{equation}
\mathrm{ROIC}=\frac{\mathrm{EBIT}-t\,\max(\mathrm{EBIT},0)}{\operatorname{average}(D+E+M-C-I)},
\end{equation}
where $D$ is debt, $E$ equity, $M$ redeemable interests, $C$ cash and $I$ short-term investments.
""")
        elif kind == "p":
            if want and not lst:
                out.append(rf"\begin{{{want}}}")
                lst = want
            out.append((r"\item " if want else "") + txt(b[1]) + "\n")
        elif kind == "t":
            out.append(table(*b[1:]))
        elif kind == "f":
            k, c = cap(b[2])
            tall = b[1] == "figure_1.png"
            out.append("\n".join([r"\begin{figure*}[t]", r"\centering", r"\includegraphics[" + (r"width=\textwidth,height=.84\textheight,keepaspectratio" if tall else r"width=.88\textwidth") + "]{" + FIGNO[b[1]][0] + ".pdf}",
                                  rf"\caption{{\label{{f{k}}}{c}}}", r"\end{figure*}"]))
    out += [r"\begin{thebibliography}{99}"] + [rf"\bibitem{{r{j}}} {esc(r['text'])}" for j, r in enumerate(refs, 1)] + [r"\end{thebibliography}", r"\end{document}", ""]
    (TEX / f"{NAME}.tex").write_text("\n".join(out))
    if not shutil.which("pdflatex"):
        print("pdflatex not found: LaTeX source written, PDF not rebuilt")
        return
    for _ in range(3):
        p = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", NAME], cwd=TEX, capture_output=True, text=True, errors="replace")
        if p.returncode:
            raise SystemExit(p.stdout[p.stdout.find("\n!"):][:1500])
    shutil.move(TEX / f"{NAME}.pdf", ROOT / "manuscript" / f"{NAME}.pdf")
    print("\n".join(x for x in p.stdout.splitlines() if re.search(r"Overfull|undefined|Warning|Output written", x)))
    for x in ("aux", "log", "out"):
        (TEX / f"{NAME}.{x}").unlink(missing_ok=True)
    (TEX / f"{NAME}Notes.bib").unlink(missing_ok=True)
