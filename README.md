# UA COM–Tucson Promotion CV Formatter (AI skill)

Reformats a faculty member's existing CV, NIH biosketch or activity lists into the
**University of Arizona College of Medicine – Tucson promotion dossier CV**, for both
the **clinical** and **non-clinical** dossiers. You get a Word file and a review
report listing everything a person still needs to check.

It runs inside the chat apps faculty already use: **Claude, ChatGPT or Gemini**. There
is nothing to install and no server to host.

> ⚠️ **Status: pilot.** The rules come from the public COM–Tucson Faculty Affairs
> documents (checked 2026-12-06). A person must review every CV before submission.

---

## For faculty and staff: three steps

1. **Set it up once** in your chat app: see [`chat-app-setup/`](chat-app-setup/README.md).
   For Claude, upload [`dist/uofacom-promotion-cv.zip`](dist/uofacom-promotion-cv.zip) under *Customize → Skills*.
2. **Upload your current CV** (Word, PDF or pasted text; a biosketch or Other Support helps too)
   and ask: *"Format my CV for the COM–Tucson promotion dossier."*
3. **Review** the Word file (yellow = something to fill in) and the report. Reply with any
   missing details and the AI rebuilds the CV.

Prefer to type it yourself? Use the blank templates:
[`Clinical`](templates/COM-Tucson_CV_Template_Clinical.docx) ·
[`Non-clinical`](templates/COM-Tucson_CV_Template_NonClinical.docx).

## What it does automatically

- Puts every section in the required order and sorts entries **oldest to newest**, with dates at the left margin
- Applies the **time-in-rank limit** to Service, Presentations and Grants, and lists what it removed
- **Bolds the candidate's name** in every author list; adds `*` for graduate-student work and superscript `o` for mentee co-authors
- Formats grants in NIH Other Support style and **flags missing effort, co-PIs, and direct/indirect amounts**
- Splits presentations into invited and submitted, and by international, national and regional scope
- **Builds the collaborator table** from the last 60 months of co-authors and grant collaborators, plus lifetime advisors
- Moves teaching and mentoring **off the CV** (they belong in the Teaching Portfolio)
- Never invents missing information. Gaps are highlighted and listed in the report.

## See it work (fictional examples)

| | Clinical example (Dr. Rivera) | Non-clinical example (Dr. Natarajan) |
|---|---|---|
| Before | [original CV](examples/input/Rivera_CV_original.docx) | [original CV](examples/input/Natarajan_CV_original.docx) |
| What the AI extracts | [rivera.json](examples/extracted/rivera.json) | [natarajan.json](examples/extracted/natarajan.json) |
| After | [formatted CV](examples/output/Rivera_COM-Tucson_CV_Clinical.docx) | [formatted CV](examples/output/Natarajan_COM-Tucson_CV_NonClinical.docx) |
| Review report | [report](examples/output/Rivera_CV_review_report.md) | [report](examples/output/Natarajan_CV_review_report.md) |

All people, papers, grants and identifiers in the examples are invented.

## How it works

```
 Your CV (any format)
        │   AI reads it and sorts each item  →  cv.json   (judgment: placement, flags)
        ▼
 scripts/build_cv.py  +  formats/<clinical|non_clinical>.json        (exact, repeatable rules)
        ▼
 Formatted .docx   +   review report (must-fix / please-check / removed / moved)
```

The AI only does the reading and sorting. A plain-Python script (no extra packages)
does every formatting rule, so the result is the same in every chat app.

## Keeping the rules current (for Faculty Affairs / admins)

The rules live in two editable files, not in the code:
[`formats/non_clinical.json`](skill/uofacom-promotion-cv/formats/non_clinical.json) and
[`formats/clinical.json`](skill/uofacom-promotion-cv/formats/clinical.json). They hold the
section titles and order, time limits (`max_years`), required grant fields and
signed-statement text. After editing, run `python tools/package_skill.py` to rebuild
the ZIPs, templates and examples.

**Confirm before wide use:**
- [ ] Clinical time limit: the guideline reads "current rank, or the last five years in current rank". The setting is `max_years: 5`.
- [ ] Signed-statement wording: paste the exact official text into `signed_statement` in both files.
- [ ] How internal UA funding (e.g. Cancer Center pilots) should be categorised.
- [ ] Whether publications should be numbered (`number_publications`).

## Repository layout

```
skill/uofacom-promotion-cv/     the skill (what gets zipped and uploaded)
  SKILL.md                    instructions the AI follows
  references/                 extraction schema + rules summary
  formats/                    clinical.json, non_clinical.json (editable rules)
  scripts/                    build_cv.py, docx_writer.py (standard-library Python)
chat-app-setup/               setup guides for Claude, ChatGPT, Gemini
dist/                         ready-to-upload ZIPs
templates/                    blank Word templates (clinical, non-clinical)
examples/                     fictional before / extracted / after / report
tools/                        packaging and example generators
```

## Run it locally (optional)

```bash
python skill/uofacom-promotion-cv/scripts/build_cv.py examples/extracted/rivera.json --out out/
python skill/uofacom-promotion-cv/scripts/build_cv.py --template clinical --out out/
```

## Privacy

CVs contain personal information. Use an AI account approved by the University for
this kind of data. This tool doesn't store or send anything itself; the chat app you
choose processes the CV.

## Roadmap

1. Pilot with the Department of Medical Imaging promotion team (5–10 CVs): measure time saved and accuracy.
2. Optional PubMed/ORCID lookup for missing PMIDs.
3. More formats (NIH biosketch, other UA colleges) as additional `formats/*.json` files.
4. A web front end for staff, if the pilot shows demand.

## Credits & license

Developed by the [Tushar Lab](https://tusharlabratory.github.io/), University of Arizona,
with the Department of Medical Imaging. MIT License. This is not an official College of
Medicine product; the official Faculty Affairs guidelines take precedence.
