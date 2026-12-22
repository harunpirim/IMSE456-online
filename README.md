# IMSE 456/656 — Program and Project Management

This is the asynchronous Quarto section at North Dakota State University. The online site has 16 weekly pages, 15 decks and 13 individual studios. Weeks 8, 14 and 16 have lecture materials only.

[Live course site](https://harunpirim.github.io/IMSE456-online/) · [Public source repository](https://github.com/harunpirim/IMSE456-online)

## Switch sections

Save your edits, then open the appropriate folder in your editor. In the
maintainer’s local setup, these paths are relative to the online repository root.

| Folder | Branch | Use |
| --- | --- | --- |
| `.` (IMSE456-online) | `main` | Edit and publish the online course in this independent repository. |
| `../imse456-in-person` | `in-person` | Open the preserved in-person baseline at `5454f76` for the original studios and TA examples. |
| `../imse456-1` | `main` | Preserve the original working folder with its local conversion edits and untracked files. |

Both repositories have a `main` branch. Verify the folder, branch and remote
before editing or publishing. The online remote should end in
`harunpirim/IMSE456-online.git`.

```sh
git rev-parse --show-toplevel
git status --short --branch
git remote -v
```

The in-person worktree shares Git metadata with `imse456-1`. Keep both
folders and their local backups intact. Switching only requires opening the
other folder. Avoid resetting, cleaning, switching branches or copying files
over either worktree.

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

## Publish updates

Review the local preview and staged diff before committing. **Every push to
`main` starts the [Publish course site workflow](https://github.com/harunpirim/IMSE456-online/actions/workflows/publish.yml).**
GitHub Actions checks the source, applies the weekly release dates and renders
the site with Quarto. A successful build deploys only `_online-build/_site/`
to GitHub Pages. After deployment, check the updated pages on the live site.

To rebuild without a new push, open the workflow and choose **Run workflow**
on `main`. This is useful when a release date arrives. There is no scheduled build.

## Update a week

Edit `weeks/week-NN.qmd`. Keep the title, week number, optional reading, and one `<!-- WEEK -->` marker. The following fields are in the YAML header.

```yaml
release: null
lecture-video: {url: "", transcript: ""}
studio-video: {url: "", transcript: ""}
```

Omit the entire studio field in weeks 8, 14 and 16. Enter approved HTTPS viewing and accessible transcript links separately. An empty value displays “pending”. The studio video is the TA example. The same link appears on the week page and at `<!-- STUDIO -->` in the corresponding independent exercise. The shared AI comparison and one-PDF instructions live in `labs/_submission.qmd`. Keep reusable student downloads in the explicit list in `_quarto.yml` and link each in the notes. Keep answers, teaching scripts and original studio instructions outside the online source.

`release: null` makes the week visible on the public site. For a dated release,
set `release` to an ISO date (YYYY-MM-DD). The first successful deployment built
on or after that date makes the notes, slides and exercise available together.

The full preview above uses `--all` to show every week. To preview what a build
would publish today, run `python3 scripts/gate.py` without `--all`, then render
again. The build uses the America/Chicago date. Use `--date YYYY-MM-DD` to test
a different day. The gate controls page display only. Public Git history and
shared downloads remain accessible. It does not enforce deadlines or protect
confidential content.

## Before each teaching term

- Confirm the term, weekly releases, deadlines, time zone and Blackboard settings. Update pending wording in the home page, syllabus, generated schedule and studio index in `scripts/gate.py`, and shared submission text.
- Confirm grading criteria and weights, late and drop rules, assessments, graduate expectations, teamwork outcome assessment and end-of-course arrangements.
- Supply instructor details, the remote TA contact, response window, office hours and accessible alternatives for required tools.
- Test both video types and transcripts with student permissions. Pilot the workload and check the individual cases against the TA examples. Test PDF submission and feedback in Blackboard.
