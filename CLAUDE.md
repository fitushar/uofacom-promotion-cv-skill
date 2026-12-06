# CLAUDE.md: project brief for Claude Code

## What this is
An AI skill that reformats a faculty member's existing CV (or biosketch, Other Support,
activity lists) into the **University of Arizona College of Medicine – Tucson promotion
dossier CV**, in both **clinical** and **non-clinical** formats. It was built for the
Department of Medical Imaging promotions office. Status: **pilot**.

Target users run it inside web chat apps (Claude.ai, ChatGPT, Gemini), not a CLI. So:
- skill scripts must stay **Python standard library only** (no pip installs);
- everything must also work when files are uploaded flat into one folder (ChatGPT Projects, Gemini Gems).

## How it works
1. The AI reads the source CV and writes `cv.json` (schema: `skill/uofacom-promotion-cv/references/cv_schema.md`).
2. `skill/uofacom-promotion-cv/scripts/build_cv.py` applies every rule deterministically and writes
   `<Last>_COM-Tucson_CV_<Clinical|NonClinical>.docx` and `<Last>_CV_review_report.md`.
3. `docx_writer.py` is a minimal stdlib .docx writer (styles, footer page numbers, tables, highlights).

The rules live in **`skill/uofacom-promotion-cv/formats/{clinical,non_clinical}.json`**: section order,
time-in-rank limit (`max_years`: clinical 5, non-clinical 10), grant required fields, grant categories,
signed-statement text. Change rules there, not in code.

## Commands
```bash
# rebuild templates, example outputs and dist/ ZIPs (run after ANY change)
python tools/package_skill.py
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
- Nothing is dropped silently: time-limit exclusions → report; teaching/mentoring → `not_on_cv`.
- `SKILL.md` frontmatter `description` must stay **≤ 200 characters** (Claude.ai limit);
  `package_skill.py` checks it. `name` = folder name = `uofacom-promotion-cv`.
- `dist/uofacom-promotion-cv.zip` must contain the folder `uofacom-promotion-cv/` at its root.
- Example data is **fictional**: PMIDs 99xxxxxx, DOIs 10.0000/…. Keep it that way; never put real
  faculty CVs in this repo.
- Signed-statement text is a paraphrase flagged for replacement with the official wording.

## Open questions (from the promotions office)
- Clinical time limit: "current rank, or the last five years in current rank". Currently `max_years: 5`.
- Exact official signed-statement wording for each track.
- Category for internal UA funding (e.g. Cancer Center pilots); not Federal/State/Industry/Foundation.
- Whether publications should be numbered (`number_publications`).

## Next steps / ideas
- Pilot on 5–10 real CVs (with permission, never committed); measure time saved and error rate.
- Test the ChatGPT (skill + Project) and Gemini (Gem) setups end to end; update `chat-app-setup/README.md`.
- Optional PubMed lookup for missing PMIDs (as flags, user-confirmed).
- More formats as extra `formats/*.json` (e.g. NIH biosketch).

## Rule sources (checked 2026-12-06)
- https://facultyaffairs.medicine.arizona.edu/sites/default/files/CV_Guidelines_for_College_of_Medicine_Tucson.pdf
- https://medicine.arizona.edu/sites/default/files/2023-12/cv_headings_for_the_u_of_a_curriculum_vitae.pdf
- https://facultyaffairs.medicine.arizona.edu/sites/default/files/documents/clinical_faculty_dossier_with_appendices.pdf
