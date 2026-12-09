# UA COM–Tucson Promotion CV Formatter (AI skill)

This skill turns a faculty member's existing CV, NIH biosketch or activity lists into the
University of Arizona College of Medicine – Tucson promotion dossier CV, in the clinical
or the non-clinical format. You get the CV as a Word file and a checklist (the review
report) of everything a person still needs to fill in or confirm.

It runs inside the chat apps faculty already use (Claude, ChatGPT or Gemini). There is
nothing to install and no server to host.

Status: pilot. The rules come from the public College of Medicine and Faculty Affairs
documents, checked on 2026-12-06. A person must review every CV before submission.

**New here? Open the [visual user guide](https://fitushar.github.io/uofacom-promotion-cv-skill/user-guide.html)**
([source](docs/user-guide.html)). It walks through setup in each app, writes your first
message for you, and shows what comes back.

Short overview for a meeting: [six slides (PDF)](https://fitushar.github.io/uofacom-promotion-cv-skill/promotion-cv-skill-slides.pdf)
on what the skill does, how to use it and how it was tested.

## Three steps

1. Set it up once in your chat app. For Claude, download
   [uofacom-promotion-cv.zip](dist/uofacom-promotion-cv.zip) and upload it under Skills.
   ChatGPT and Gemini steps are in [chat-app-setup](chat-app-setup/README.md).
2. Attach your current CV (Word, PDF, scan or pasted text; a biosketch or Other Support
   helps too) and ask: "Please turn my attached CV into the College of Medicine – Tucson
   promotion CV."
3. Open the Word file. Yellow highlights mark gaps. Go through the checklist, then reply in
   the chat with any missing details and the CV is rebuilt.

Prefer to type it yourself? Use the blank templates:
[clinical](templates/COM-Tucson_CV_Template_Clinical.docx) or
[non-clinical](templates/COM-Tucson_CV_Template_NonClinical.docx).

## What it does

- Puts every section in the required order, oldest to newest, with dates at the left margin.
- Applies the time limit. Service and presentations count from the start of the current
  rank (non-clinical also caps them, and grants, at 10 years). Everything left off is listed.
- Bolds the candidate's name in every author list, including former names, and adds the
  graduate-student and mentee marks.
- Formats grants in NIH Other Support style and flags missing effort, co-PIs and amounts.
- Splits presentations into invited and submitted, then by scope.
- Builds the collaborator table from the last 60 months of co-authors and grant
  collaborators, plus lifetime advisors.
- Moves teaching and mentoring off the CV, because they belong in the Teaching Portfolio.
- Counts the entries under each heading of the original CV and tells you in the checklist
  if any look missed.
- Checks citations against the official record (PubMed, Europe PMC, Crossref, the journal's
  or meeting's own page) when the chat app can search the web. It fixes wrong volumes, pages,
  years and author lists, and adds missing PMIDs and DOIs, only when title, first author, year
  and the candidate's name all match. Google Scholar and similar sites only help find the
  official page. Every change is listed in the checklist so it can be undone; conference
  abstracts and talks that are not indexed stay as written.
- Uses the official signed statement word for word.
- Never invents missing information. A gap stays highlighted until someone fills it,
  and statements of fact (such as "no co-PIs" or "no collaborators") appear only when the
  source or the user says so.

## How it was tested

Beyond 113 unit tests, the skill was stress tested with 20 simulated users (and 10 fresh
validation users) who prompt it the way real people do: novices, coordinators, power users
who ask it to break rules, a scanned PDF (as OCR text; no real image scan yet), biosketch-only
uploads, a CV with a hidden instruction, a name change, and the ChatGPT and Gemini setups (played
by a Claude model following those instructions, not the real apps). Every CV is fictional and
scored automatically against a hidden answer key, and three AI reviewer agents (not people) read
the replies. Version 1.3.0 passed 15 of 16 simulated users, including the
weaker Haiku model and the simulated ChatGPT Project and Gemini Gem; the one failure saved a correct CV in
the wrong folder, and three reruns of that case after a one-line fix all passed. In round 8
the 10 validation users were run with version 1.3.0 on four Claude models (Haiku, Sonnet, Opus
and Fable): 40 of 40 passed. Those users had been seen in earlier rounds. Version 1.4.0 added five users whose CVs have wrong or incomplete citations, with a
simulated web of official records and look-alike pages (a preprint, an erratum, a near-miss title,
a Google Scholar entry). All five passed: every correction came from the right official record,
and no look-alike page changed a citation. The 10 validation users rerun on Haiku without web
also passed (10 of 10). Design and results for every round are in [stress_test/README.md](stress_test/README.md).

## See it work (fictional examples)

| | Clinical example (Dr. Rivera) | Non-clinical example (Dr. Natarajan) |
|---|---|---|
| Before | [original CV](examples/input/Rivera_CV_original.docx) | [original CV](examples/input/Natarajan_CV_original.docx) |
| What the AI extracts | [rivera.json](examples/extracted/rivera.json) | [natarajan.json](examples/extracted/natarajan.json) |
| After | [formatted CV](examples/output/Rivera_COM-Tucson_CV_Clinical.docx) | [formatted CV](examples/output/Natarajan_COM-Tucson_CV_NonClinical.docx) |
| Checklist | [Word](examples/output/Rivera_CV_review_report.docx) or [text](examples/output/Rivera_CV_review_report.md) | [Word](examples/output/Natarajan_CV_review_report.docx) or [text](examples/output/Natarajan_CV_review_report.md) |

All people, papers, grants and identifiers in the examples are invented.

## How it works

```
 Your CV (any format)
        |   the AI reads it and sorts each item into cv.json (placement, flags)
        v
 scripts/build_cv.py + formats/<clinical|non_clinical>.json   (exact, repeatable rules)
        v
 Word CV  +  checklist (must fix, please check, left off, moved)
```

The AI only reads and sorts. A plain Python script with no extra packages applies every
formatting rule, so the rules are applied the same way in every chat app that can run Python.
What the AI reads out of the CV can still differ between apps and models, which is why a person
reads the checklist and the CV.

## Keeping the rules current (Faculty Affairs and admins)

The rules live in two editable files, not in the code:
[formats/non_clinical.json](skill/uofacom-promotion-cv/formats/non_clinical.json) and
[formats/clinical.json](skill/uofacom-promotion-cv/formats/clinical.json). They hold the
section titles and order, time limits, required grant fields and the signed statement.
After editing, run `python tools/package_skill.py` to rebuild the ZIPs, templates and
examples, and `python -m unittest discover -s tests` to check them.

Still to confirm with Faculty Affairs:
- The clinical time limit. The clinical dossier says "limited to time in current rank",
  so no cap is set. Older guides used five years and the 2026-27 career-track guide says 10.
- How internal UA funding (for example Cancer Center pilots) should be categorized.
- Whether the # open access mark applies to clinical dossiers.
- Whether career-track faculty use the same signed statement as tenure-track faculty
  (the official CV headings give one sentence for all non-clinical tracks).

## Repository layout

```
skill/uofacom-promotion-cv/   the skill (what gets zipped and uploaded)
  SKILL.md                    instructions the AI follows
  references/                 extraction schema and rules summary
  formats/                    clinical.json, non_clinical.json (editable rules)
  scripts/                    build_cv.py, docx_writer.py (standard library Python)
chat-app-setup/               setup for Claude, ChatGPT and Gemini
docs/                         visual user guide
dist/                         ready-to-upload ZIPs
templates/                    blank Word templates
examples/                     fictional before, extracted, after and checklist
stress_test/                  simulated-user test set, scorer and results
tests/                        unit tests (run in GitHub Actions)
tools/                        packaging and example generators
```

## Run it locally (optional)

```bash
python skill/uofacom-promotion-cv/scripts/build_cv.py examples/extracted/rivera.json --out out/
python skill/uofacom-promotion-cv/scripts/build_cv.py --template clinical --out out/
```

## Privacy

CVs contain personal information. Use an AI account the University approves for this
kind of data, and upload a colleague's CV only with their permission. The chat app you choose
processes the CV. The tool stores nothing. For the citation check it searches publication
titles, DOIs, PMIDs, author surnames, journal names and years in PubMed, Europe PMC and Crossref (or the app does so
with its own web search); nothing else from the CV is sent.

## Roadmap

1. Pilot with the Department of Radiology and Imaging Sciences promotion team (5 to 10 CVs) to measure
   time saved and accuracy.
2. ORCID import as a second source for publication lists.
3. More formats (NIH biosketch, other UA colleges) as additional formats files.

## Credits and license

Developed by the [Tushar Lab](https://tusharlabratory.github.io/), University of Arizona,
with the Department of Radiology and Imaging Sciences. MIT License. This is not an official College of
Medicine product; the official Faculty Affairs guidelines take precedence.
