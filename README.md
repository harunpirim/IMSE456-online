# IMSE 456/656 — Program and Project Management

This is the asynchronous Quarto section at North Dakota State University. The online site has 16 weekly pages, 15 decks and 13 individual studios. Weeks 8, 14 and 16 have lecture materials only.

## Online source

This is an independent repository. Keep the in-person materials and TA reference
copies in their own location. To switch sections, open the other folder in your
editor. Check `git status --short --branch` and `git remote -v` in each before
working. Changes stay in their respective folders.

Planned public repository [IMSE456-online](https://github.com/harunpirim/IMSE456-online)
and [course site](https://harunpirim.github.io/IMSE456-online/). The links become
available only after publication.

## Build and check the online site

Use Python 3.12 with PyYAML and Quarto 1.6.43. Run from the online root with the Python environment active.

```sh
python3 scripts/check_public.py
python3 scripts/gate.py --all
quarto render _online-build
python3 scripts/audit_online.py --urls
git diff --cached --check
git status --short --branch
```

Open `_online-build/_site/index.html` or run `quarto preview _online-build`. Run the gate again after source changes. It regenerates the entire marked `_online-build/` directory from selected inputs, including the schedule and studio index. Edit the source files in the online root.

Review and stage only the intended sources before running the full-preview audit. It checks the Git index against the files used for the build. It checks studio content, tables, workbook XML, media slots, local references, anchors, downloads, search and sitemap. It lists external URLs for separate verification. Check the staged diff and file names before committing.

Only `_online-build/_site/` is publishable. The GitHub workflow requires a manual dispatch. Preview locally and review the output before any separately authorized publication.

## Update a week

Edit `weeks/week-NN.qmd`. Keep the title, week number, optional reading, and one `<!-- WEEK -->` marker. The following fields are in the YAML header.

```yaml
release: null
lecture-video: {url: "", transcript: ""}
studio-video: {url: "", transcript: ""}
```

Omit the entire studio field in weeks 8, 14 and 16. Enter approved HTTPS viewing and accessible transcript links separately. An empty value displays “pending”. The studio video is the TA example. The same link appears on the week page and at `<!-- STUDIO -->` in the corresponding independent exercise. The shared AI comparison and one-PDF instructions live in `labs/_submission.qmd`. Keep reusable student downloads in the explicit list in `_quarto.yml` and link each in the notes. Keep answers, teaching scripts and original studio instructions outside the online source.

A null release leaves materials visible for review, even in a default build. For an approved release, set an ISO date (YYYY-MM-DD) on the week. Its notes, slides and exercise open together. Run the gate without `--all` to use today's date, or pass `--date YYYY-MM-DD` for a test. The inherited build clock uses America/Chicago. Confirm timing before using it. The gate controls page display only. Public Git history and shared downloads remain accessible. It does not enforce deadlines or protect confidential content.

## Before release

- Confirm the term, weekly releases, deadlines, time zone and Blackboard settings. Update pending wording in the home page, syllabus, generated schedule and studio index in `scripts/gate.py`, and shared submission text.
- Confirm grading criteria and weights, late and drop rules, assessments, graduate expectations, teamwork outcome assessment and end-of-course arrangements.
- Supply instructor details, the remote TA contact, response window, office hours and accessible alternatives for required tools.
- Test both video types and transcripts with student permissions. Pilot the workload and check the individual cases against the TA examples. Test PDF submission and feedback in Blackboard.
