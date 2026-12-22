#!/usr/bin/env python3
"""Check a complete online preview, including local links, anchors and downloads."""
from html.parser import HTMLParser
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree
from zipfile import ZipFile

import yaml

from gate import BUILD, ROOT, STUDIOS, WEEKS

STALE = re.compile(
    r"before leaving|Thursday lab|Ag Hill Center|Offerdahl 102|before you leave|in[- ]class\b|work in pairs|"
    r"Thursday (?:session|studio)|Tuesday (?:session|class)|bring a laptop|"
    r"Fall 2026|\bFP[0-4]\b|your final project|final presentations?|"
    r"project\.(?:qmd|html)\b|posts after the session|week16/slot|"
    r"submission (?:order|evidence)|peer contribution assessment|\bteam project\b|"
    r"\bSA\d+_|closed (?:book|notes)|Vevox|\bSA1[–-]SA14|"
    r"\b(?:faria\.farzana|kazi\.kibria)@|(?:_build|private|raw_notes)/",
    re.I,
)


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.ids, self.urls, self.words = set(), [], []
        self.tables = []
        self.in_body = False
        self.feed(path.read_text(encoding="utf8"))
        self.close()
        self.text = " ".join(" ".join(self.words).split())

    def handle_data(self, data):
        self.words.append(data)

    def handle_endtag(self, tag):
        if tag == "tbody":
            self.in_body = False

    def handle_starttag(self, tag, attrs):
        if tag == "tbody":
            self.tables.append([])
            self.in_body = True
        if self.in_body and tag == "tr":
            self.tables[-1].append(0)
        if self.in_body and tag in ("td", "th"):
            self.tables[-1][-1] += 1
        if tag in ("td", "th"):
            self.words.append("|")
        for key, value in attrs:
            if not value:
                continue
            if key == "id" or key == "name" and tag == "a":
                self.ids.add(value)
            if key in ("href", "src", "data-src", "poster", "xlink:href"):
                self.urls.append(value)


def workbook_text(path):
    with ZipFile(path) as z:
        for member in z.namelist():
            if member.startswith("xl/") and member.endswith(".xml"):
                yield " ".join(ElementTree.fromstring(z.read(member)).itertext())


def audit(site):
    site = site.resolve()
    errors, external = [], set()
    pages = {p: Page(p) for p in site.rglob("*.html") if "site_libs" not in p.parts}
    config = yaml.safe_load((ROOT / "_quarto.yml").read_text())
    base = config["website"]["site-url"].rstrip("/") + "/"
    links = table_count = 0
    referenced = set()

    def check(condition, message):
        if not condition:
            errors.append(str(message))

    def stale(path, text):
        for hit in set(STALE.findall(text)):
            errors.append(f"{path}: stale text or path {hit!r}")

    # Refuse to certify a preview of different content from the intended commit.
    tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
    candidate = set(tracked.decode().strip("\0").split("\0"))
    if subprocess.run(["git", "diff", "--quiet", "--"], cwd=ROOT).returncode:
        sys.exit("Tracked source differs from the index. Review changes and rebuild before auditing.")
    required = {"labs/_submission.qmd", "scripts/audit_online.py"}
    check(required <= candidate, f"Missing from index: {required - candidate}")
    labs = {f"labs/lab-{n:02}.qmd" for n in STUDIOS}
    actual = {name for name in candidate if name.startswith("labs/") and name.endswith(".qmd")}
    check(actual == labs | {"labs/_submission.qmd"}, "Unexpected or missing studio sources")
    for name in sorted(labs):
        text = (ROOT / name).read_text()
        for mark in ("Individual exercise · Asynchronous online", "<!-- STUDIO -->",
                     "## Your case", "## Build your answer without AI", "include _submission.qmd"):
            check(mark in text, f"{name}: missing {mark}")
    expected = set(config["project"]["resources"])
    downloads = {name for name in candidate if name.startswith("files/")}
    check(downloads == expected, f"Source downloads differ from allowlist: {downloads ^ expected}")
    for name in sorted(candidate):
        source = ROOT / name
        check(source.is_file(), f"Missing source {name}")
        if source.suffix.lower() in (".xlsx", ".xlsm"):
            check(name in expected, f"Unlisted workbook {name}")
            for text in workbook_text(source):
                stale(name, text)
                check(not re.search(r"Blackboard|screenshot|studio|reconciliation|\bsubmit\b", text, re.I),
                      f"Check workbook for assignment instructions: {name}")
        elif source.suffix in (".qmd", ".svg", ".ipynb", ".yml") or name.startswith("files/"):
            stale(name, source.read_text())
        check(name not in {"project.qmd", "_docx/syllabus.docx", "images/week16/slot.svg"},
              f"Obsolete source {name}")
    print(f"{len(candidate)} proposed source files, {len(downloads)} listed downloads")

    check(len(pages) == 49, f"Expected 49 pages, got {len(pages)}")
    for path, page in pages.items():
        rel = path.relative_to(site)
        stale(rel, page.text)
        check("tbl-colwidths" not in page.text, f"{rel}: raw table attribute")
        source = (BUILD / rel.with_suffix(".qmd")).read_text()
        blocks = re.findall(r"(?:^ *\|.*\| *\n){2,}", source + "\n", re.M)
        expected_rows = []
        for block in blocks:
            lines = block.splitlines()
            expected_rows.append([lines[1].count("|") - 1] * (len(lines) - 2))
        check(page.tables == expected_rows, f"{rel}: table dimensions differ from source")
        if str(rel) == "syllabus.html":
            check(page.tables == [[3] * 7], "Expected seven ABET rows of three cells each")
        table_count += len(page.tables)
        for url in page.urls:
            if url.startswith(base):
                url = "/" + url[len(base):]
            parts = urlsplit(url)
            if parts.netloc or parts.scheme:
                if parts.scheme in ("http", "https"):
                    external.add(url)
                continue
            links += 1
            raw = unquote(parts.path)
            target = (site / raw.lstrip("/") if raw.startswith("/") else path.parent / raw if raw else path).resolve()
            if target.is_dir():
                target /= "index.html"
            check(target.is_relative_to(site) and target.is_file(), f"{rel}: missing {url}")
            referenced.add(target)
            anchor = unquote(parts.fragment)
            if anchor and target in pages and not anchor.startswith("/"):
                check(anchor in pages[target].ids, f"{rel}: missing anchor {url}")

    for n in WEEKS:
        week = site / f"weeks/week-{n:02}.html"
        studio = site / f"labs/lab-{n:02}.html"
        check(week in pages, f"Missing {week}")
        check((studio in pages) == (n in STUDIOS), f"Studio availability {n}")
        if week not in pages:
            continue
        page = pages[week]
        for word in ("Lecture video", "Lecture transcript"):
            check(word in page.text, f"Week {n}: {word}")
        for word in ("Studio video (TA worked example)", "Studio transcript"):
            check((word in page.text) == (n in STUDIOS), f"Week {n}: {word}")
        if n in STUDIOS and studio in pages:
            check("../labs/" + studio.name in page.urls, f"Missing exercise {n}")
            for word in ("Studio video (TA worked example)", "Studio transcript", "Your case",
                         "without AI", "at least two", "AI acknowledgement", "one PDF to Blackboard"):
                check(word in pages[studio].text, f"Studio {n}: {word}")
            for index in ("schedule.html", "studios.html"):
                check(any(url.removeprefix("./") == f"labs/{studio.name}"
                          for url in pages[site / index].urls), f"{index}: studio {n}")
        check(any(url.removeprefix("./") == f"weeks/{week.name}"
                  for url in pages[site / "schedule.html"].urls), f"Missing schedule week {n}")
    for name in ("search.json", "sitemap.xml"):
        stale(name, (site / name).read_text())
    files = {str(p.relative_to(site)) for p in (site / "files").rglob("*") if p.is_file()}
    check(files == expected, f"Unexpected or missing downloads: {files ^ expected}")
    for path in site.rglob("*.xlsx"):
        check(str(path.relative_to(site)) in expected, f"Unexpected workbook {path}")
    for name in sorted(files):
        path = site / name
        check(path in referenced, f"Unlinked download {name}")
        check(path.read_bytes() == (ROOT / name).read_bytes(), f"Download mismatch {name}")
        if path.suffix == ".xlsx":
            for text in workbook_text(path):
                stale(name, text)
        else:
            stale(name, path.read_text())
    print(f"{len(pages)} pages, {table_count} tables, {links} local references, {len(files)} downloads, "
          f"{len(external)} distinct external URLs (not fetched)")
    if "--urls" in sys.argv:
        print(*sorted(external), sep="\n")
    if errors:
        sys.exit("\n".join(sorted(set(errors))))
    print("Online audit passed")


if __name__ == "__main__":
    audit(BUILD / "_site")
