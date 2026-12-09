# CLAUDE.md: project brief for Claude Code

## What this is
An AI skill that reformats a faculty member's existing CV (or biosketch, Other Support,
activity lists) into the **University of Arizona College of Medicine – Tucson promotion
dossier CV**, in both **clinical** and **non-clinical** formats. It was built for the
Department of Radiology and Imaging Sciences promotions office. Status: **pilot**.

Target users run it inside web chat apps (Claude.ai, ChatGPT, Gemini), not a CLI. So:
- skill scripts must stay **Python standard library only** (no pip installs);
- everything must also work when files are uploaded flat into one folder (ChatGPT Projects, Gemini Gems).

## How it works
1. The AI reads the source CV and writes `cv.json` (schema: `skill/uofacom-promotion-cv/references/cv_schema.md`).
2. `skill/uofacom-promotion-cv/scripts/build_cv.py` applies every rule deterministically and writes
   `<Last>_COM-Tucson_CV_<Clinical|NonClinical>.docx`, `<Last>_CV_review_report.docx` (for people)
   and `<Last>_CV_review_report.md` (for the AI to read back).
3. `docx_writer.py` is a minimal stdlib .docx writer (styles, footer page numbers, tables, highlights).

The rules live in **`skill/uofacom-promotion-cv/formats/{clinical,non_clinical}.json`**: section order,
time limit (`max_years`: clinical `null` = whole time in rank, non-clinical 10; `applies_to` lists the
sections), required and recommended grant fields, grant categories, the verbatim signed statement, and
the source documents. Change rules there, not in code.

## Commands
```bash
# rebuild templates, example outputs and dist/ ZIPs (run after ANY change; output is reproducible)
python tools/package_skill.py
# unit tests (also run in GitHub Actions on Python 3.10 and 3.14)
python -m unittest discover -s tests -v
# regenerate the fictional "before" CVs (needs python-docx; tools only)
python tools/make_example_inputs.py
# run one CV
python skill/uofacom-promotion-cv/scripts/build_cv.py examples/extracted/rivera.json --out out/
python skill/uofacom-promotion-cv/scripts/build_cv.py --template clinical --out out/
# visual check (if LibreOffice is installed)
soffice --headless --convert-to pdf --outdir out/ examples/output/*.docx
```

## Rules to keep
- **Never invent data.** Missing fields render as yellow `[MISSING: …]` and go in the report. Do not
  add code that guesses dates, amounts, PMIDs, names or institutions.
- Exception (owner decision 2026-12-09): a publication without a PMID prints nothing and raises no
  check. The citation check still adds PMIDs it finds in an official record.
- Nothing is dropped silently: time-limit exclusions → report; teaching/mentoring → `not_on_cv`.
- `SKILL.md` frontmatter `description` must stay **≤ 200 characters** (Claude.ai limit);
  `package_skill.py` checks it. `name` = folder name = `uofacom-promotion-cv`.
- `dist/uofacom-promotion-cv.zip` must contain the folder `uofacom-promotion-cv/` at its root.
- Example data is **fictional**: PMIDs 99xxxxxx, DOIs 10.0000/…. Keep it that way; never put real
  faculty CVs in this repo.
- Signed-statement text is the official sentence, word for word; `tests/test_build_cv.py` checks it.
- No "Other Scholarship" heading: it is not in any official document (see cv_schema.md placement guide).
- Statements of fact need a source. `co_pis: []` or missing = unknown (must fix); only `"none"` prints
  None. The no-collaborators sentence needs `dossier.collaborators_confirmed_none: true`, which the AI
  sets only after the user confirms.
- Citation check (`scripts/check_citations.py`, 1.4.0): the AI only finds a record and copies it into the
  item's `check` block; `decide()` alone decides what changes. Corrections come only from authoritative
  sources (PubMed, Europe PMC, Crossref, DOI, publisher/journal/meeting pages); finders (Google Scholar,
  Semantic Scholar, OpenAlex, ResearchGate, web search) give "unconfirmed" at most. A certain match needs
  same title, year ±1, same first author, the candidate in the record, a fitting record type and a link.
  Preprints, meeting abstracts and errata never replace an article. Every change is listed in the checklist.
  The lookup sends only titles, DOIs, PMIDs, first-author surnames, journal names and years, never the user's email.
- Keep SKILL.md and `chat-app-setup/PROJECT_INSTRUCTIONS.txt` in step; both carry the version number.
- Completeness check: `source_inventory` (entries per heading of the main CV, written once before sorting)
  vs items tagged `source_heading` (flags with `not_placed: true` count too). A shortfall is a plain-words
  must-fix for the person; a missing inventory is a console note for the AI only. Never let the AI clear it
  by lowering counts.
- After changing SKILL.md, the instructions or the builder, rerun the stress test (stress_test/README.md).
  Don't edit `stress_test/score.py` to make a round pass; fix the skill, or fix a proven answer-key bug
  in `make_cases.py` and say so in the results.

## Open questions (from the promotions office)
- Clinical time limit: the 2020 clinical dossier says only "time in current rank" (`max_years: null`).
  The 2021-22 provost guide said five years, the 2026-27 career-track guide says 10. Confirm with Faculty
  Affairs (COM–Tucson clinical questions go to the Vice Dean's office).
- Category for internal UA funding (e.g. Cancer Center pilots); not Federal/State/Industry/Foundation.
- Whether the # open access and mentee marks apply to clinical dossiers (currently: mentee yes, # no).
- Presentation type rule (1.5.0, pending office confirmation): anything the source labels "abstract" or
  "poster" is `abstract`; an oral, podium or contributed talk with no published abstract is `submitted`.
- End dates (1.5.0): `"present"` means ongoing; a missing end is unknown (yellow gap + must fix). A blank or
  null end in education, employment or grants counts as ongoing only for a plausibly current entry
  (latest job, a job started in the current rank, training started within three years).
- Clinical track names: "Clinical Series" and "Clinical Scholar". For "Educator Scholar" titles the AI asks.
- Whether career-track faculty use the same signed statement as tenure-track (the CV headings document
  gives one sentence for all non-clinical tracks; that is what we use).

Settled 2026-12-09 (promotions office answers to the admin comparison): journal names in full, one
style per CV; clinical trials under a "Clinical Trials" sub-heading in grants, funded or not; paid jobs
stay in the chronology, an unpaid job (`"paid": false`) that ended before the current rank is left off
and listed; teaching roles listed as service go to the Teaching Portfolio; date of birth and
citizenship come off. Still open: case reports as their own sub-heading (office leans yes, checking
with the College); switch `case_reports_subsection` in formats/*.json, off for now.

Settled 2026-12-06: signed statement wording (official text found); publications are numbered (COM
annotations: "numbered, in chronological order from earliest publication").

## Next steps / ideas
- Pilot on 5–10 real CVs (with permission, never committed); measure time saved and error rate.
- Try the ChatGPT Project and Gemini Gem setups in the real apps (simulated runs passed); update
  `chat-app-setup/README.md`.
- More formats as extra `formats/*.json` (e.g. NIH biosketch).

## Rule sources (checked 2026-12-06; the old facultyaffairs.medicine.arizona.edu links are dead)
- https://medicine.arizona.edu/sites/default/files/2023-12/cv_headings_for_the_u_of_a_curriculum_vitae.pdf
- https://medicine.arizona.edu/sites/default/files/2023-12/cvguidelines-comannotations-032316_0.pdf
- https://medicine.arizona.edu/sites/default/files/2023-12/clinical_faculty_dossier_final_02.27.2020.pdf
- https://facultyaffairs.arizona.edu/sites/default/files/2026-03/2026-27-Guide-to-the-Career-Track-Promotion-Process.pdf
- https://facultyaffairs.arizona.edu/sites/default/files/2024-02/24-25%20Guide%20to%20the%20Promotion%20Process%20for%20CSP%20and%20PT.pdf
