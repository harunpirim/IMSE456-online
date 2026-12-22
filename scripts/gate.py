#!/usr/bin/env python3
"""Stage the asynchronous Quarto site. A week controls its notes, slides and studio."""
from __future__ import annotations

import argparse
import datetime as dt
from pathlib import Path
import re
import shutil
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

import yaml

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "_online-build"
WEEKS = range(1, 17)
STUDIOS = set(WEEKS) - {8, 14, 16}
GENERATED = {"schedule.qmd", "studios.qmd"}


def metadata(path):
    match = re.match(r"\A---\n(.*?)\n---\n", path.read_text(encoding="utf8"), re.S)
    if not match:
        raise ValueError(f"Missing front matter in {path}")
    return yaml.safe_load(match[1])


def stage():
    # Never refresh a previous in-person build or copy unrelated local course work.
    marker = BUILD / ".online-stage"
    if BUILD.is_symlink() or (BUILD.exists() and not marker.is_file()):
        raise RuntimeError(f"Refusing to overwrite unrecognized directory {BUILD}")
    if BUILD.exists():
        shutil.rmtree(BUILD)
    BUILD.mkdir()
    marker.touch()
    config = yaml.safe_load((ROOT / "_quarto.yml").read_text())["project"]
    sources = ["_quarto.yml", ".nojekyll", "styles.scss", "styles-slides.scss",
               "images/favicon.png", "images/week*/*.svg",
               "weeks/_metadata.yml", "labs/_metadata.yml", "slides/_metadata.yml"]
    for pattern in sources + config["resources"] + config["render"]:
        if pattern in GENERATED:
            continue
        paths = list(ROOT.glob(pattern))
        if not paths:
            raise FileNotFoundError(pattern)
        for path in paths:
            dest = BUILD / path.relative_to(ROOT)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, dest)


def recording(meta, kind):
    label = "Lecture video" if kind == "lecture" else "Studio video (TA worked example)"
    video = meta[f"{kind}-video"]

    def link(key, name):
        url = video[key].strip()
        if not url:
            return f"**{name}** — pending"
        parsed = urlsplit(url)
        if parsed.scheme != "https" or not parsed.hostname or re.search(r'[<>\s"]', url):
            raise ValueError(f"Check {kind} {key} for week {meta['week']}")
        return f"[{name}](<{url}>)"

    return f'{link("url", label)} · {link("transcript", kind.capitalize() + " transcript")}'


def replace(path, token, text):
    source = path.read_text(encoding="utf8")
    if source.count(token) != 1:
        raise ValueError(f"Expected one {token} in {path}")
    path.write_text(source.replace(token, text), encoding="utf8")


def generate(today, all_weeks):
    schedule, studios = [], []
    for sub, prefix, expected in [("weeks", "week", WEEKS), ("slides", "week", range(1, 16)),
                                  ("labs", "lab", STUDIOS)]:
        actual = {p.name for p in (BUILD / sub).glob("[!_]*.qmd")}
        if actual != {f"{prefix}-{n:02}.qmd" for n in expected}:
            raise ValueError(f"Unexpected or missing pages in {sub}: {actual}")

    for n in WEEKS:
        week = Path(f"weeks/week-{n:02}.qmd")
        deck = Path(f"slides/week-{n:02}.qmd")
        lab = Path(f"labs/lab-{n:02}.qmd")
        meta = metadata(BUILD / week)
        if meta["week"] != n or ("studio-video" in meta) != (n in STUDIOS):
            raise ValueError(f"Week or video mismatch in {week}")
        date = meta["release"]
        if date is not None:
            date = dt.date.fromisoformat(str(date))
        locked = bool(date and date > today and not all_weeks)
        topic = meta["title"].split(" · ", 1)[-1]
        materials = [f"[Lecture and notes]({week})"]
        if (BUILD / deck).exists():
            materials.append(f"[Slides]({deck})")
        exercise = "No studio"
        if n in STUDIOS:
            info = metadata(BUILD / lab)
            if info["week"] != n:
                raise ValueError(f"Week mismatch in {lab}")
            title = info["title"].split(" · ", 1)[-1]
            exercise = f"[{title}]({lab})"
            studios.append(f"- **Week {n}** — " + (title + " (pending)" if locked else exercise))
        if locked:
            for path in (week, lab, deck):
                dest = BUILD / path
                if dest.exists():
                    front = yaml.safe_dump({"title": metadata(dest)["title"]}, allow_unicode=True)
                    dest.write_text(f"---\n{front}---\n\nMaterials pending. Return to the [schedule](../schedule.qmd).\n")
            resources = "Pending"
            if n in STUDIOS:
                exercise = title
        else:
            block = [recording(meta, "lecture")]
            if n in STUDIOS:
                studio = recording(meta, "studio")
                block.extend([studio, f"[Individual exercise {n} · {title}](../{lab})"])
                replace(BUILD / lab, "<!-- STUDIO -->", studio)
            links = [f"[Slides](../{deck})"] if (BUILD / deck).exists() else []
            links.append("[Schedule](../schedule.qmd)")
            if meta["reading"]:
                links.insert(0, "Optional reading · " + meta["reading"])
            block.append(" · ".join(links))
            replace(BUILD / week, "<!-- WEEK -->", "::: {.week-meta}\n" + "\n\n".join(block) + "\n:::")
            resources = " · ".join(materials)
        schedule.append(f"| {n} | {topic} | {meta['reading'] or '—'} | {resources} | {exercise} |")
        print(f"Week {n:02}  " + (f"opens {date}" if locked else "available" if date else "release pending"))
    (BUILD / "schedule.qmd").write_text("""---
title: "Schedule"
subtitle: "IMSE 456/656 · Asynchronous online"
toc: false
---

Use this sequence to find the materials for each week. Release dates, deadlines and time zone are pending confirmation. Dates inside fictional cases belong to the examples.

**Lecture and notes** opens the lecture video, transcript and reading. On [studio weeks](studios.qmd), the exercise link opens a separate **TA studio video**, its transcript and your individual case. Pending media are labeled on those pages.

| Week | Topic | Optional reading | Lecture materials | Studio video and exercise |
|:--|:--|:--|:--|:--|
""" + "\n".join(schedule) + '\n\n: {tbl-colwidths="[8,31,14,21,26]"}\n', encoding="utf8")
    (BUILD / "studios.qmd").write_text("""---
title: "Individual studios"
subtitle: "13 independent exercises"
toc: false
---

## How to complete a studio

1. Review the lecture and chapter notes. Watch the TA’s **studio video** for a worked example. The example is separate from your assignment.
2. Open the fictional case below and build your own answer **without AI**. Work independently. All people and organizations are simulated.
3. Ask AI for a comparison, verify it against the case and course materials, and explain at least two points you kept, revised or rejected and why. Include your [AI acknowledgement](syllabus.qmd#how-to-disclose).
4. Submit the requested work and reconciliation as **one PDF to Blackboard** by the posted deadline. Deadlines and the time zone are pending.

## Choose your exercise

""" + "\n".join(studios) + """

Weeks 8, 14 and 16 have no studio. Return to the [full schedule](schedule.qmd) for their lecture materials.
""", encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--date", type=dt.date.fromisoformat, help="Preview on YYYY-MM-DD")
    parser.add_argument("--all", action="store_true", help="Show all weeks in the local preview")
    args = parser.parse_args()
    stage()
    generate(args.date or dt.datetime.now(ZoneInfo("America/Chicago")).date(), args.all)
