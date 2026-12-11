"""Chuyển report_assets/chapter3.tex -> chapter3.md (bảng từ tables/*.tex, hình PNG, đánh số như LaTeX).
    .venv/bin/python -B experiments/chapter3_markdown.py
"""
import re
import sys
from pathlib import Path

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]
A = ROOT / "report_assets"
src = (A / "chapter3.tex").read_text(encoding="utf-8")
CH = 3
CITATIONS = {
    "FrenchDataLibrary": "[Kenneth French Data Library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html)",
    "Son2026": "[Nguyễn Thế Sơn (2026)](../reference/DATN_NguyenTheSon.pdf)",
    "Brodie2009": "[Brodie và cộng sự (2009)](../reference/Brodie2009_arXiv0708.0046v3.pdf)",
    "cholamjiak2021": "Cholamjiak, Hiếu và Cho (2021)",
    "DeMiguel2009": "DeMiguel, Garlappi và Uppal (2009)",
    "JobsonKorkie1981": "Jobson và Korkie (1981)",
    "Memmel2003": "Memmel (2003)",
    "LedoitWolf2008": "[Ledoit và Wolf (2008)](../reference/LedoitWolf2008_IEW_WP320.pdf)",
}

# ---------------------------------------------------------------- numbering pass
labels = {}
sec = [0, 0, 0]
ntab = nfig = 0
lines = src.split("\n")
last = None
for ln in lines:
    m = re.match(r"\\(section|subsection|subsubsection)\{(.*)\}", ln)
    if m:
        lvl = ["section", "subsection", "subsubsection"].index(m.group(1))
        sec[lvl] += 1
        for j in range(lvl + 1, 3):
            sec[j] = 0
        last = ".".join([str(CH)] + [str(s) for s in sec[:lvl + 1]])
    m = re.match(r"\\input\{\\assetdir/(tables/.*\.tex)\}", ln)
    if m:
        ntab += 1
        lab = re.search(r"\\label\{(.*?)\}", (A / m.group(1)).read_text(encoding="utf-8")).group(1)
        labels[lab] = f"{CH}.{ntab}"
    if ln.startswith(r"\begin{figure}"):
        nfig += 1
        last = f"{CH}.{nfig}"
    m = re.match(r"\\label\{(.*?)\}", ln)
    if m:
        labels[m.group(1)] = last
    if ln.startswith(r"\chapter"):
        last = str(CH)

appendix = (A / "chapter3_appendix.tex").read_text(encoding="utf-8")
for number, path in enumerate(re.findall(r"\\input\{\\assetdir/(tables/[^}]+)\}", appendix), 1):
    label = re.search(r"\\label\{([^}]+)\}", (A / path).read_text(encoding="utf-8")).group(1)
    labels[label] = f"A.{number}"


def ref(lab):
    return labels[lab]


def text_outside_math(s, fn):
    parts = re.split(r"(\$\$.*?\$\$|\$[^$]*\$)", s, flags=re.S)
    return "".join(p if p.startswith("$") else fn(p) for p in parts)


def inline(s):
    s = re.sub(r"\\ref\{(.*?)\}", lambda m: ref(m.group(1)), s)
    s = re.sub(r"\\cannguon\{(.*?)\}", r"**[Cần bổ sung nguồn: \1]**", s)
    s = re.sub(r"\\nguon\{(.*?)\}", r"[\1]", s)
    s = re.sub(r"\\citep(?:\[([^\]]+)\])?\{([^}]+)\}",
               lambda m: "(" + ", ".join(CITATIONS[k] for k in m.group(2).split(","))
               + (f", {m.group(1)}" if m.group(1) else "") + ")", s)

    def tx(p):
        p = re.sub(r"\\emph\{(.*?)\}", r"*\1*", p)
        p = re.sub(r"\\textbf\{(.*?)\}", r"**\1**", p)
        p = p.replace("\\%", "%").replace("\\,", " ").replace("~", " ").replace("--", "–")
        return p
    return text_outside_math(s, tx)


def isnum(c):
    return re.fullmatch(r"-?[\d.]+(e[-+]?\d+)?|\d+/\d+/\d+|\d+/\d+|-?[\d.]+\$\^\*\$", c) is not None


def table_md(path):
    t = path.read_text(encoding="utf-8")
    cap = re.search(r"\\caption\{(.*)\}", t).group(1)
    body = t.split("\\toprule\n", 1)[1]
    head, rest = body.split("\\midrule\n", 1)
    rows = rest.split("\\bottomrule", 1)[0].strip().split("\n")
    note = re.search(r"\\footnotesize (.*)\}\n\\end\{table\}", t)

    def cells(line):
        line = re.sub(r"\s*\\\\\s*$", "", line.strip())
        return [inline(c.strip()).replace("|", "\\|") for c in line.split(" & ")]
    h = cells(head)
    lab = re.search(r"\\label\{(.*?)\}", t).group(1)
    out = [f'<a id="{lab}"></a>', f"**Bảng {ref(lab)}.** {inline(cap)}", "",
           "| " + " | ".join(h) + " |", "|" + "|".join("--:" if all(isnum(cells(r)[k]) for r in rows) else "---" for k in range(len(h))) + "|"]
    out += ["| " + " | ".join(cells(r)) + " |" for r in rows]
    if note:
        out += ["", f"*Ghi chú:* {inline(note.group(1))}"]
    return "\n".join(out)


# ---------------------------------------------------------------- conversion pass
out = ["<!-- Bản Markdown được sinh từ chapter3.tex, các bảng TeX và hình PNG. -->", ""]
i = 0
sec = [0, 0, 0]
while i < len(lines):
    ln = lines[i]
    s = ln.strip()
    if s.startswith("%") or s.startswith("\\providecommand") or s.startswith("\\label"):
        i += 1
        continue
    m = re.match(r"\\chapter\{(.*)\}", s)
    if m:
        out.append(f"# Chương {CH}. {inline(m.group(1))}")
        i += 1
        continue
    m = re.match(r"\\(section|subsection|subsubsection)\{(.*)\}", s)
    if m:
        lvl = ["section", "subsection", "subsubsection"].index(m.group(1))
        sec[lvl] += 1
        for j in range(lvl + 1, 3):
            sec[j] = 0
        num = ".".join([str(CH)] + [str(x) for x in sec[:lvl + 1]])
        nxt = lines[i + 1].strip() if i + 1 < len(lines) else ""
        lab = re.match(r"\\label\{(.*?)\}", nxt)
        if lab:
            out.append(f'<a id="{lab.group(1)}"></a>')
        out.append("#" * (lvl + 2) + f" {num}. {inline(m.group(2))}")
        i += 1
        continue
    m = re.match(r"\\input\{\\assetdir/(tables/.*\.tex)\}", s)
    if m:
        out.append(table_md(A / m.group(1)))
        i += 1
        continue
    if s.startswith(r"\begin{figure}"):
        j = i
        while not lines[j].startswith(r"\end{figure}"):
            j += 1
        blk = "\n".join(lines[i:j])
        img = re.search(r"\\includegraphics\[.*?\]\{\\assetdir/(.*?)\.pdf\}", blk).group(1)
        cap = re.search(r"\\caption\{(.*)\}", blk).group(1)
        lab = re.search(r"\\label\{(.*?)\}", blk).group(1)
        out += [f'<a id="{lab}"></a>', f"![]({img}.png)", "", f"**Hình {ref(lab)}.** {inline(cap)}"]
        i = j + 1
        continue
    if s.startswith(r"\begin{align*}"):
        j = i + 1
        body = []
        while not lines[j].startswith(r"\end{align*}"):
            body.append(lines[j]); j += 1
        out += ["$$", r"\begin{aligned}"] + body + [r"\end{aligned}", "$$"]
        i = j + 1
        continue
    if s == r"\[":
        j = i + 1
        body = []
        while lines[j].strip() != r"\]":
            body.append(lines[j]); j += 1
        out += ["$$"] + body + ["$$"]
        i = j + 1
        continue
    if s in (r"\begin{enumerate}", r"\end{enumerate}"):
        out.append("")
        i += 1
        continue
    if s.startswith(r"\item"):
        out.append("1. " + inline(s[len(r"\item"):].strip()))
        i += 1
        continue
    m = re.match(r"\\paragraph\{(.*?)\}\s*(.*)", s)
    if m:
        out.append(f"**{inline(m.group(1))}** {inline(m.group(2))}".rstrip())
        i += 1
        continue
    out.append(inline(ln))
    i += 1

md = "\n".join(out)
md = re.sub(r"\n{3,}", "\n\n", md)
assert all(cmd not in md for cmd in ("\\ref", "\\input", "\\citep")), "chưa chuyển hết"
(A / "chapter3.md").write_text(md.rstrip() + "\n", encoding="utf-8")
print("tables", ntab, "figures", nfig)
