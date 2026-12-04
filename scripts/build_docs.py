"""Build the project documentation from docs/DOCUMENTATION.md.

The Markdown file is the single source of the documentation. This script
  1. refreshes the generated blocks  <!-- AUTO:name args -->  ...  <!-- /AUTO -->  with facts taken from the code,
     the tests and the evaluation results (so numbers in the document never go stale),
  2. renders every ```mermaid diagram to a PNG in docs/diagrams/ (needs Playwright + internet for mermaid.js),
  3. converts the Markdown into docs_build/Project_documentation.docx for submission.

Usage:
  python scripts/build_docs.py              # everything (runs pytest to get the test results)
  python scripts/build_docs.py --no-tests   # reuse the last test results in docs_build/pytest.xml
  python scripts/build_docs.py --check      # only list the TODO markers that are still open
Run scripts/evaluate.py and scripts/e2e_ui.py first when retrieval or the UI changed: their JSON results are read here.
"""
import argparse
import ast
import datetime as dt
import hashlib
import json
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from collections import OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
DOC = ROOT / "docs" / "DOCUMENTATION.md"
DIAGRAMS = ROOT / "docs" / "diagrams"
BUILD = ROOT / "docs_build"
DOCX = BUILD / "Project_documentation.docx"
AUTO_RE = re.compile(r"(<!-- AUTO:(\S+)([^>]*?)-->\n)(.*?)(<!-- /AUTO -->)", re.S)


# ---------------------------------------------------------------- facts
def md_table(header, rows):
    esc = lambda v: str(v).replace("|", "\\|").replace("\n", " ")
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(esc(c) for c in r) + " |" for r in rows]
    return "\n".join(lines)


def corpus():
    from app.ingest import chunk_body, load_markdown_file
    docs = [load_markdown_file(p) for p in sorted((ROOT / "data" / "docs").glob("*.md"))]
    for d in docs:
        d["chunks"] = len(chunk_body(d["body"]))
    return docs


def make_app():
    from app.config import Settings
    from app.main import create_app
    s = Settings()
    s.db_path = Path(tempfile.mkdtemp()) / "docs.db"
    s.gemini_api_key = s.anthropic_api_key = None
    return create_app(s), s


def run_tests(skip: bool):
    xml = BUILD / "pytest.xml"
    if not skip:
        subprocess.run([sys.executable, "-m", "pytest", "-q", f"--junitxml={xml}"], cwd=ROOT,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    results = OrderedDict()
    if xml.exists():
        for case in ET.parse(xml).getroot().iter("testcase"):
            failed = any(child.tag in ("failure", "error") for child in case)
            skipped = any(child.tag == "skipped" for child in case)
            results[case.get("name")] = {"file": case.get("classname", "").split(".")[-1], "time": float(case.get("time", 0)),
                                         "status": "failed" if failed else "skipped" if skipped else "passed"}
    return results


TEST_LEVELS = [("test_ut_", "Unit"), ("test_it_", "Integration (API)"), ("test_api_", "Integration (API)"),
               ("test_at_", "Acceptance"), ("test_us", "Acceptance")]


def test_level(name):
    return next((label for prefix, label in TEST_LEVELS if name.startswith(prefix)), "Other")


def humanize(name):
    name = re.sub(r"^test_(ut|it|api|at)_[a-z]*_?\d+_|^test_us\d+_\d+_|^test_", "", name)
    return name.replace("_", " ").capitalize()


def gwt_tests():
    """Acceptance tests with Given / When / Then comments, in story order."""
    out = []
    for path in sorted((ROOT / "tests").glob("test_*.py")):
        source = path.read_text(encoding="utf-8")
        for node in ast.parse(source).body:
            if not isinstance(node, ast.FunctionDef):
                continue
            lines = source.splitlines()[node.lineno - 1:node.end_lineno]
            comments = [l.strip()[2:].strip() for l in lines if l.strip().startswith("# ")]
            parts = {"Given": [], "When": [], "Then": []}
            for c in comments:
                key = c.split(" ", 1)[0]
                if key in parts:
                    parts[key].append(c.split(" ", 1)[1] if " " in c else "")
            if not all(parts.values()):
                continue
            m = re.match(r"test_us(\d+)_(\d+)", node.name)
            story = f"US{m.group(1)}.{m.group(2)}" if m else next(
                (re.search(r"US\d+\.\d+", c).group(0) for c in comments if c.startswith("Story:")), "")
            out.append((story, node.name, *("; ".join(parts[k]) for k in ("Given", "When", "Then"))))
    key = lambda r: [int(x) for x in re.findall(r"\d+", r[0])] or [99]
    return sorted(out, key=key)


def code_snippet(args):
    """<!-- AUTO:code app/qa.py build_prompt -->  or  Class.method"""
    file, name = args.split()
    source = (ROOT / file).read_text(encoding="utf-8")
    tree = ast.parse(source)
    target = None
    parts = name.split(".")
    scope = tree.body
    for part in parts:
        target = next(n for n in scope if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name == part)
        scope = target.body
    if not target:
        for n in ast.walk(tree):
            if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name == parts[-1]:
                target = n
    start = min([d.lineno for d in target.decorator_list] + [target.lineno])
    lines = source.splitlines()[start - 1:target.end_lineno]
    indent = min(len(l) - len(l.lstrip()) for l in lines if l.strip())
    body = "\n".join(l[indent:] for l in lines)
    return f"`{file}` (lines {start}-{target.end_lineno})\n\n```python\n{body}\n```"


def git(*args):
    try:
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    except OSError:
        return ""


def loc(patterns):
    return sum(len(p.read_text(encoding="utf-8").splitlines()) for pat in patterns for p in ROOT.glob(pat))


class Facts:
    def __init__(self, skip_tests):
        self.skip_tests = skip_tests
        self._cache = {}

    def get(self, key, fn):
        if key not in self._cache:
            self._cache[key] = fn()
        return self._cache[key]

    @property
    def tests(self):
        return self.get("tests", lambda: run_tests(self.skip_tests))

    @property
    def corpus(self):
        return self.get("corpus", corpus)

    @property
    def app(self):
        return self.get("app", make_app)

    # ---- generators: one per AUTO block name
    def stats(self, _):
        tests = self.tests
        passed = sum(1 for t in tests.values() if t["status"] == "passed")
        e2e = json.loads((BUILD / "e2e_results.json").read_text()) if (BUILD / "e2e_results.json").exists() else []
        ev = json.loads((BUILD / "eval.json").read_text()) if (BUILD / "eval.json").exists() else {}
        from fastapi.routing import APIRoute
        routes = [r for r in self.app[0].routes if isinstance(r, APIRoute) and r.include_in_schema]
        rows = [
            ("Documents in the knowledge base", len(self.corpus)),
            ("Chunks (retrieval units)", sum(d["chunks"] for d in self.corpus)),
            ("Document categories", len({d["category"] for d in self.corpus})),
            ("REST API endpoints", len(routes)),
            ("Automated tests (pytest)", f"{passed} of {len(tests)} pass"),
            ("Browser walkthrough tasks", f"{sum(r['success'] for r in e2e)} of {len(e2e)} pass"),
            ("Correct source cited (gold set)", f"{ev.get('correct_source_cited', 0):.1%} of {ev.get('answerable_questions', 0)} questions"),
            ("Back-end code (Python)", f"{loc(['app/*.py'])} lines"),
            ("Front-end code (HTML, CSS, JS)", f"{loc(['static/*.html', 'static/*.css', 'static/*.js'])} lines"),
            ("Test code", f"{loc(['tests/*.py', 'scripts/e2e_ui.py', 'scripts/evaluate.py'])} lines"),
            ("Built from commit", f"{git('rev-parse', '--short', 'HEAD') or 'n/a'} ({git('rev-parse', '--abbrev-ref', 'HEAD')}), "
                                  f"{dt.date.today():%d %B %Y}"),
        ]
        return md_table(["Metric", "Value"], rows)

    def corpus_table(self, _):
        rows = [(d["title"], d["category"], d["chunks"], f"[{d['source_url'].split('//')[-1][:45]}]({d['source_url']})")
                for d in sorted(self.corpus, key=lambda d: (d["category"], d["title"]))]
        return md_table(["Document", "Category", "Chunks", "Official source"], rows)

    def api(self, _):
        from fastapi.routing import APIRoute
        rows = []
        for r in self.app[0].routes:
            if not (isinstance(r, APIRoute) and r.include_in_schema):
                continue
            access = ("Administrator (token or admin e-mail)" if r.path.startswith("/api/admin")
                      else "Signed-in user" if r.path.startswith("/api/conversations") else "Public")
            doc = (r.endpoint.__doc__ or r.name).strip().split("\n")[0]
            rows.append((", ".join(sorted(r.methods)), f"`{r.path}`", doc, access))
        return md_table(["Method", "Path", "Purpose", "Access"], rows)

    def schema(self, _):
        conn = self.app[0] and sqlite3.connect(self.app[1].db_path)
        out = []
        tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY rowid")]
        for t in tables:
            fks = {r[3]: f"FK → {r[2]}.{r[4]}" for r in conn.execute(f"PRAGMA foreign_key_list({t})")}
            uniques = set()
            for idx in conn.execute(f"PRAGMA index_list({t})"):
                if idx[2]:
                    cols = [c[2] for c in conn.execute(f"PRAGMA index_info({idx[1]})")]
                    if len(cols) == 1:
                        uniques.add(cols[0])
            rows = []
            for cid, name, ctype, notnull, default, pk in conn.execute(f"PRAGMA table_info({t})"):
                keys = ", ".join(filter(None, ["PK" if pk else "", fks.get(name, ""), "unique" if name in uniques else "",
                                               "not null" if notnull and not pk else ""]))
                rows.append((name, ctype, keys, default or ""))
            out.append(f"**{t}**\n\n" + md_table(["Column", "Type", "Keys / constraints", "Default"], rows))
        return "\n\n".join(out)

    def er(self, _):
        conn = sqlite3.connect(self.app[1].db_path)
        tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY rowid")]
        lines = ["```mermaid", "%% name: datamodel", "erDiagram"]
        for t in tables:
            fks = {r[3] for r in conn.execute(f"PRAGMA foreign_key_list({t})")}
            for r in conn.execute(f"PRAGMA foreign_key_list({t})"):
                lines.append(f"    {r[2].upper()} ||--o{{ {t.upper()} : \"{r[3]}\"")
            lines.append(f"    {t.upper()} {{")
            for _, name, ctype, _, _, pk in conn.execute(f"PRAGMA table_info({t})"):
                key = " PK" if pk else " FK" if name in fks else ""
                lines.append(f"        {(ctype or 'TEXT').split('(')[0]} {name}{key}")
            lines.append("    }")
        lines.append("```")
        return "\n".join(lines)

    def config(self, _):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        block = readme.split("## Configuration", 1)[1].split("\n## ", 1)[0]
        return "\n".join(l for l in block.splitlines() if l.startswith("|"))

    def tests_table(self, _):
        rows = [(test_level(n), t["file"], humanize(n), "✅" if t["status"] == "passed" else "❌ " + t["status"])
                for n, t in self.tests.items()]
        order = {"Unit": 0, "Integration (API)": 1, "Acceptance": 2, "Other": 3}
        rows.sort(key=lambda r: (order[r[0]], r[1]))
        summary = OrderedDict()
        for level, *_ in rows:
            summary[level] = summary.get(level, 0) + 1
        head = ", ".join(f"{k}: {v}" for k, v in summary.items())
        passed = sum(1 for t in self.tests.values() if t["status"] == "passed")
        return f"Result of the last run: **{passed} of {len(self.tests)} tests pass** ({head}).\n\n" + md_table(
            ["Level", "File", "What is checked", "Result"], rows)

    def gwt(self, _):
        status = self.tests
        rows = [(s, g, w, t, f"`{n}` " + ("✅" if status.get(n, {}).get("status") == "passed" else "❔"))
                for s, n, g, w, t in gwt_tests()]
        return md_table(["Story", "Given", "When", "Then", "Automated test"], rows)

    def e2e(self, _):
        path = BUILD / "e2e_results.json"
        if not path.exists():
            return "_Run `python scripts/e2e_ui.py` to produce the results._"
        res = json.loads(path.read_text())
        key = lambda r: [int(x) for x in re.findall(r"\d+", r["story"])]
        rows = [(r["story"], r["task"], r["actions"], f"{r['seconds']:.1f} s", r["success_criteria"], "✅" if r["success"] else "❌")
                for r in sorted(res, key=key)]
        ok = sum(r["success"] for r in res)
        return (f"**{ok} of {len(res)} tasks completed**, median {sorted(r['actions'] for r in res)[len(res) // 2]} user actions "
                f"per task.\n\n" + md_table(["Story", "Task", "Actions", "Time", "Success criterion", "Result"], rows))

    def eval(self, _):
        path = BUILD / "eval.json"
        if not path.exists():
            return "_Run `python scripts/evaluate.py` to produce the results._"
        ev = json.loads(path.read_text())
        rows = [("Answerable questions in the gold set", ev["answerable_questions"]),
                ("Answered", f"{ev['answered_rate']:.1%}"),
                ("Correct document ranked first", f"{ev['top1_source_correct']:.1%}"),
                ("Correct document among the cited sources", f"{ev['correct_source_cited']:.1%}"),
                ("Unanswerable (off-topic) questions", ev["unanswerable_questions"]),
                ("Correctly refused", f"{ev['correctly_refused']:.1%}"),
                ("Retrieval latency, median / 95th percentile", f"{ev['median_latency_ms']} ms / {ev['p95_latency_ms']} ms")]
        fails = "\n".join(f"- \"{f['q']}\": {'answered from a wrong document' if f['answered'] else 'refused'} "
                          f"(confidence {f['confidence']:.2f})" for f in ev.get("failures", []))
        return md_table(["Measure", "Value"], rows) + ("\n\nQuestions the system still gets wrong:\n\n" + fails if fails else "")

    def code(self, args):
        return code_snippet(args.strip())

    def tree(self, _):
        skip = {".git", ".venv", "__pycache__", ".pytest_cache", "img", "raw", "diagrams", "mockups"}
        lines = []

        def walk(path, prefix, depth):
            items = sorted([p for p in path.iterdir() if p.name not in skip and not p.name.startswith(".")],
                           key=lambda p: (p.is_file(), p.name))
            if path.name == "docs" and path.parent.name == "data":
                lines.append(f"{prefix}└── … {len(list(path.glob('*.md')))} Markdown documents")
                return
            for i, p in enumerate(items):
                last = i == len(items) - 1
                lines.append(f"{prefix}{'└── ' if last else '├── '}{p.name}{'/' if p.is_dir() else ''}")
                if p.is_dir() and depth < 2:
                    walk(p, prefix + ("    " if last else "│   "), depth + 1)

        walk(ROOT, "", 0)
        return "```text\n" + "\n".join(l for l in lines if not l.endswith((".json", ".xml", ".docx", ".db"))) + "\n```"


def refresh_auto_blocks(text, facts):
    generators = {"stats": facts.stats, "corpus": facts.corpus_table, "api": facts.api, "schema": facts.schema,
                  "er": facts.er, "config": facts.config, "tests": facts.tests_table, "gwt": facts.gwt,
                  "e2e": facts.e2e, "eval": facts.eval, "code": facts.code, "tree": facts.tree}

    def replace(m):
        name, args = m.group(2), m.group(3)
        if name not in generators:
            raise SystemExit(f"Unknown AUTO block: {name}")
        return m.group(1) + generators[name](args).rstrip() + "\n" + m.group(5)

    return AUTO_RE.sub(replace, text)


# ---------------------------------------------------------------- diagrams
MERMAID_RE = re.compile(r"```mermaid\n(.*?)```", re.S)


def diagram_name(src, i):
    m = re.search(r"%% name: (\S+)", src)
    return m.group(1) if m else f"diagram-{i + 1}"


def render_diagrams(text):
    DIAGRAMS.mkdir(parents=True, exist_ok=True)
    todo = []
    for i, m in enumerate(MERMAID_RE.finditer(text)):
        src = m.group(1)
        name = diagram_name(src, i)
        digest = hashlib.sha1(src.encode()).hexdigest()[:12]
        stamp = DIAGRAMS / f"{name}.sha"
        if (DIAGRAMS / f"{name}.png").exists() and stamp.exists() and stamp.read_text() == digest:
            continue
        todo.append((name, src, digest))
    if not todo:
        return
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("! Playwright is not installed: diagrams were not re-rendered")
        return
    html = ("<html><body style='margin:0;background:white'><div id='out'></div>"
            "<script src='https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.min.js'></script></body></html>")
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get("PLAYWRIGHT_CHROMIUM") or None)
        page = browser.new_page(device_scale_factor=2, viewport={"width": 1400, "height": 1000})
        page.set_content(html)
        page.wait_for_function("window.mermaid !== undefined", timeout=30000)
        page.evaluate("mermaid.initialize({startOnLoad:false, theme:'neutral', fontFamily:'Arial', "
                      "flowchart:{htmlLabels:true, curve:'basis'}, er:{layoutDirection:'LR'}})")
        for name, src, digest in todo:
            svg = page.evaluate("async (src) => (await mermaid.render('d' + Date.now(), src)).svg", src)
            page.evaluate("(svg) => { const o = document.getElementById('out'); o.innerHTML = svg; "
                          "const s = o.querySelector('svg'); s.style.maxWidth = 'none'; "
                          "s.setAttribute('width', s.viewBox.baseVal.width); s.setAttribute('height', s.viewBox.baseVal.height); }", svg)
            page.locator("#out svg").screenshot(path=str(DIAGRAMS / f"{name}.png"))
            (DIAGRAMS / f"{name}.sha").write_text(digest)
            print("  diagram", name)
        browser.close()


# ---------------------------------------------------------------- Markdown -> DOCX
def build_docx(text):
    from docx import Document
    from docx.enum.section import WD_ORIENT  # noqa: F401
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Inches, Pt, RGBColor

    NAVY = RGBColor(0x1F, 0x2D, 0x6B)
    doc = Document()
    sec = doc.sections[0]
    sec.left_margin = sec.right_margin = Inches(0.9)
    sec.top_margin = sec.bottom_margin = Inches(0.8)
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10.5)
    normal.paragraph_format.space_after = Pt(4)
    for lvl, size in ((1, 20), (2, 15), (3, 12.5), (4, 11)):
        st = doc.styles[f"Heading {lvl}"]
        st.font.name = "Calibri"
        st.font.size = Pt(size)
        st.font.color.rgb = NAVY
        st.font.bold = True
    width = sec.page_width - sec.left_margin - sec.right_margin

    def add_hyperlink(par, url, label):
        part = par.part
        r_id = part.relate_to(url, "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink", is_external=True)
        link = OxmlElement("w:hyperlink")
        link.set(qn("r:id"), r_id)
        run = OxmlElement("w:r")
        rpr = OxmlElement("w:rPr")
        color = OxmlElement("w:color")
        color.set(qn("w:val"), "1F4FB4")
        under = OxmlElement("w:u")
        under.set(qn("w:val"), "single")
        rpr.append(color)
        rpr.append(under)
        run.append(rpr)
        t = OxmlElement("w:t")
        t.text = label
        t.set(qn("xml:space"), "preserve")
        run.append(t)
        link.append(run)
        par._p.append(link)

    INLINE = re.compile(r"(\*\*.+?\*\*|`[^`]+`|\[[^\]]+\]\([^)]+\)|(?<![\w*])\*[^*\s][^*]*?\*(?![\w*])|<br>)")

    def add_inline(par, text, bold=False, size=None):
        for piece in INLINE.split(text):
            if not piece:
                continue
            if piece == "<br>":
                par.add_run().add_break()
                continue
            if piece.startswith("**") and piece.endswith("**"):
                add_inline(par, piece[2:-2], bold=True, size=size)
                continue
            if piece.startswith("`") and piece.endswith("`"):
                run = par.add_run(piece[1:-1])
                run.font.name = "Consolas"
                run.font.size = Pt((size or 10.5) - 1)
                run.font.color.rgb = RGBColor(0x8A, 0x1C, 0x3C)
                run.bold = bold
                continue
            m = re.match(r"\[([^\]]+)\]\(([^)]+)\)", piece)
            if m:
                label, url = m.groups()
                if url.startswith(("http://", "https://", "mailto:")):
                    add_hyperlink(par, url, label.strip("`"))
                else:
                    par.add_run(label.strip("`"))
                continue
            if piece.startswith("*") and piece.endswith("*") and len(piece) > 2:
                run = par.add_run(piece[1:-1])
                run.italic = True
                run.bold = bold
                continue
            run = par.add_run(piece.replace("\\|", "|"))
            run.bold = bold
            if size:
                run.font.size = Pt(size)

    def shade(cell, hex_color):
        tc_pr = cell._tc.get_or_add_tcPr()
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), hex_color)
        tc_pr.append(shd)

    def add_table(rows):
        cells = [[c.strip() for c in re.split(r"(?<!\\)\|", r.strip().strip("|"))] for r in rows]
        cells = [r for r in cells if not (any(cells_ := [c for c in r if c]) and
                                          all(re.fullmatch(r":?-{3,}:?", c) for c in cells_))]
        header = any(cells[0])  # "| | |" = table without a header row
        if not header:
            cells = cells[1:]
        n = max(len(r) for r in cells)
        table = doc.add_table(rows=0, cols=n)
        table.style = "Table Grid"
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        for ri, r in enumerate(cells):
            row = table.add_row().cells
            for ci in range(n):
                par = row[ci].paragraphs[0]
                par.paragraph_format.space_after = Pt(1)
                first = ri == 0 and header
                add_inline(par, r[ci] if ci < len(r) else "", bold=first or (not header and ci == 0), size=9)
                if first:
                    shade(row[ci], "DCE4F5")
        doc.add_paragraph()

    def add_image(path, caption, w):
        p = (DOC.parent / path).resolve()
        if not p.exists():
            doc.add_paragraph(f"[missing image: {path}]")
            return
        par = doc.add_paragraph()
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        par.add_run().add_picture(str(p), width=min(Inches(w), width))
        if caption:
            cap = doc.add_paragraph()
            cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = cap.add_run(caption)
            r.italic = True
            r.font.size = Pt(9)

    def add_image_row(images):
        table = doc.add_table(rows=2, cols=len(images))
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        for i, (cap, path, w) in enumerate(images):
            p = (DOC.parent / path).resolve()
            par = table.cell(0, i).paragraphs[0]
            par.alignment = WD_ALIGN_PARAGRAPH.CENTER
            if p.exists():
                par.add_run().add_picture(str(p), width=Inches(w))
            c = table.cell(1, i).paragraphs[0]
            c.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = c.add_run(cap)
            r.italic = True
            r.font.size = Pt(8.5)
        doc.add_paragraph()

    def add_code(lines):
        for line in lines or [""]:
            par = doc.add_paragraph()
            par.paragraph_format.space_after = Pt(0)
            par.paragraph_format.left_indent = Inches(0.15)
            run = par.add_run(line if line else " ")
            run.font.name = "Consolas"
            run.font.size = Pt(8)
            run._element.rPr.rFonts.set(qn("w:eastAsia"), "Consolas")
        doc.add_paragraph().paragraph_format.space_after = Pt(2)

    def add_toc():
        par = doc.add_paragraph()
        run = par.add_run()
        for tag, attr in (("w:fldChar", "begin"), ("w:instrText", 'TOC \\o "1-2" \\h \\z \\u'), ("w:fldChar", "separate")):
            el = OxmlElement(tag)
            if tag == "w:fldChar":
                el.set(qn("w:fldCharType"), attr)
            else:
                el.set(qn("xml:space"), "preserve")
                el.text = attr
            run._r.append(el)
        run.add_text("Right-click here and choose Update Field to show the table of contents.")
        end = OxmlElement("w:fldChar")
        end.set(qn("w:fldCharType"), "end")
        run._r.append(end)

    IMG_RE = re.compile(r'!\[([^\]]*)\]\(([^)\s]+)(?:\s+"w=([\d.]+)")?\)')
    lines = re.sub(r"<!--(?! pagebreak| toc).*?-->", "", text, flags=re.S).splitlines()
    i = 0
    mermaid_index = 0
    while i < len(lines):
        line = lines[i]
        s = line.strip()
        if s == "<!-- pagebreak -->":
            doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
        elif s == "<!-- toc -->":
            add_toc()
        elif s.startswith("```"):
            lang = s[3:].strip()
            block = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                block.append(lines[i])
                i += 1
            if lang == "mermaid":
                name = diagram_name("\n".join(block), mermaid_index)
                mermaid_index += 1
                add_image(f"diagrams/{name}.png", "", 6.6)
            else:
                add_code(block)
        elif re.match(r"#{1,4} ", s):
            level = len(s.split(" ")[0])
            h = doc.add_heading(level=level)
            add_inline(h, s[level + 1:])
        elif s.startswith("|"):
            block = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                block.append(lines[i])
                i += 1
            add_table(block)
            continue
        elif IMG_RE.fullmatch(s) or (IMG_RE.match(s) and not IMG_RE.sub("", s).strip()):
            images = [(c, p, float(w or 6.3)) for c, p, w in IMG_RE.findall(s)]
            if len(images) == 1:
                add_image(images[0][1], images[0][0], images[0][2])
            else:
                add_image_row(images)
        elif re.match(r"(\s*)([-*]|\d+\.) ", line):
            m = re.match(r"(\s*)([-*]|\d+\.) (.*)", line)
            depth = len(m.group(1)) // 2
            style = "List Number" if m.group(2)[0].isdigit() else "List Bullet"
            if depth:
                style += " 2"
            item = [m.group(3)]
            while i + 1 < len(lines) and re.match(r"\s{2,}\S", lines[i + 1]) and not re.match(
                    r"\s*([-*]|\d+\.) ", lines[i + 1]):
                i += 1
                item.append(lines[i].strip())  # continuation line of the same item
            par = doc.add_paragraph(style=style)
            par.paragraph_format.space_after = Pt(2)
            add_inline(par, " ".join(item))
        elif s.startswith(">"):
            par = doc.add_paragraph()
            par.paragraph_format.left_indent = Inches(0.3)
            add_inline(par, s.lstrip("> "))
            for r in par.runs:
                r.italic = True
        elif s == "---":
            pass
        elif s:
            buf = [s]
            while i + 1 < len(lines) and lines[i + 1].strip() and not re.match(
                    r"\s*(#{1,4} |\||```|!\[|[-*] |\d+\. |>|<!--)", lines[i + 1]):
                i += 1
                buf.append(lines[i].strip())
            par = doc.add_paragraph()
            add_inline(par, " ".join(buf))
        i += 1

    # page numbers in the footer
    footer = sec.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = footer.add_run()
    for tag, val in (("w:fldChar", "begin"), ("w:instrText", "PAGE"), ("w:fldChar", "end")):
        el = OxmlElement(tag)
        if tag == "w:fldChar":
            el.set(qn("w:fldCharType"), val)
        else:
            el.text = val
        run._r.append(el)
    BUILD.mkdir(exist_ok=True)
    doc.save(DOCX)


def open_todos(text):
    return [(n + 1, l.strip()) for n, l in enumerate(text.splitlines()) if re.search(r"TODO\(|\| TODO", l)]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--no-tests", action="store_true", help="do not run pytest, reuse docs_build/pytest.xml")
    ap.add_argument("--check", action="store_true", help="only list open TODO markers")
    args = ap.parse_args()
    text = DOC.read_text(encoding="utf-8")
    if not args.check:
        print("1/3 refreshing generated blocks")
        text = refresh_auto_blocks(text, Facts(args.no_tests))
        DOC.write_text(text, encoding="utf-8")
        print("2/3 rendering diagrams")
        render_diagrams(text)
        print("3/3 writing", DOCX.relative_to(ROOT))
        build_docx(text)
    todos = open_todos(text)
    if todos:
        print(f"\n{len(todos)} TODO markers are still open in {DOC.relative_to(ROOT)}:")
        for n, l in todos:
            print(f"  line {n}: {l[:110]}")


if __name__ == "__main__":
    main()
