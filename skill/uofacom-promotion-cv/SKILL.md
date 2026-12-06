---
name: uofacom-promotion-cv
description: Reformat a faculty CV, biosketch or list of activities into the University of Arizona College of Medicine–Tucson promotion dossier CV (clinical or non-clinical) as a Word file.
---

# UA College of Medicine – Tucson promotion CV formatter

Turns whatever a faculty member already has (their own CV, an NIH biosketch, Other
Support, a list of talks) into the CV format required for the College of Medicine –
Tucson promotion dossier. The output is a Word file plus a review report that lists
everything a person must check.

The work is split in two. **You** read the source documents and sort every item into
structured data. **The script** (`scripts/build_cv.py`) does everything that must be
exact: section order, oldest-to-newest sorting, the time-in-rank limit, bolding the
candidate's name, grant fields, the collaborator table, and the report. Never format
the CV by hand when the script can run.

## Non-negotiable rules

1. **Never invent or "complete" anything.** No guessed dates, PMIDs, dollar amounts,
   first names, institutions or titles. If the source doesn't say it, leave the field out.
   The script highlights the gap in yellow and lists it in the report.
2. **Don't drop anything silently.** Every item in the source ends up in the CV, in
   `not_on_cv` (teaching and mentoring), or in `flags` with a reason.
3. **Keep publication titles exactly as published.** Spell out acronyms in journal,
   committee, society, meeting and agency names.
4. **A person reviews the result.** Say so when you hand it over.

## Workflow

### 1. Collect what you need (one short question at most)

You need four facts. Read the documents first and only ask about what they don't show:
- **Format:** `clinical` (clinical faculty dossier) or `non_clinical` (tenure, career,
  research, educator tracks).
- **Current rank and the month/year it started.** This drives the time-in-rank limit.
- **Track** for the signed statement: `clinical`, `career` or `tenure`.
- **Planned submission month.** Default to the current month.

If the user can't answer right away, continue. Leave the field out; the report will flag it.

### 2. Read every source document completely

Read all uploaded files end to end, including Word, PDF and pasted text. Long CVs hide
items in odd places, such as awards inside a positions list or talks inside service.

### 3. Extract to JSON

Write `cv.json` following **`references/cv_schema.md`**. Read that file before you
start: it has every field, a placement cheat-sheet and examples. Key points:
- `candidate.name_variants` must contain the exact author strings used for the
  candidate (e.g. `"Rivera JA"`, `"Rivera J"`), or the name won't be bolded.
- Write authors in one consistent style, NLM `"Last FM"` by default, listing all authors.
- Residency, fellowship and postdoc training go in `education`. Grants never go in
  `honors`. Preprints and submitted manuscripts go in `work_in_progress`. Teaching,
  courses and mentoring go in `not_on_cv`.
- Include items from before the current rank too. The script applies the time limit
  and reports what it removed.
- Put every judgment call in `flags`, one line each: placement guesses, split entries,
  derived numbers (e.g. indirect = total − direct), expanded acronyms you weren't sure of.

### 4. Build

```bash
python scripts/build_cv.py cv.json --out <output folder>
```
Use the path to `scripts/` inside this skill. It needs Python 3 and no extra packages.
The script prints the paths of the `.docx` and the `_review_report.md`, plus counts.

### 5. Check your own extraction against the report

Open the report. "Must fix" items caused by *your* extraction get fixed in `cv.json`,
and then you rebuild. Examples: the candidate's name was not found because a variant
is missing, or a category is wrong. Items that are genuinely missing from the source
stay missing. Do not fill them in.

### 6. Hand over

Give the user the Word file and the report, then a short summary:
- the number of **must-fix** gaps, naming the top few (e.g. "3 grants are missing the
  direct/indirect split");
- what was **left off for the time limit**, and what was **moved to the Teaching Portfolio**;
- that yellow highlights in the Word file mark the gaps;
- that they can reply with the missing details and you'll rebuild. To do that, update
  `cv.json` and run step 4 again. Don't re-extract from scratch.

Offer once, without pushing it: if you have web access, you can look up missing PMIDs
on PubMed by exact title. Record each one you add in `flags`.

## If you cannot run Python

Some chat apps can't run code. Then produce the CV as clean text, following
`references/guidelines_summary.md` exactly: the same section order, oldest to newest,
the time limit, the candidate's name in **bold**, and `[MISSING: …]` for gaps. Tell the
user to paste it into the blank Word template (`templates/` in the GitHub repo).
Then list the must-fix gaps.

## Files

- `references/cv_schema.md`: the JSON fields and where each kind of item goes. **Read before extracting.**
- `references/guidelines_summary.md`: the COM–Tucson rules in brief, with source links.
- `formats/clinical.json`, `formats/non_clinical.json`: section order, time limits,
  grant fields and statement text. Faculty Affairs staff edit these, not the code, when rules change.
- `scripts/build_cv.py`, `scripts/docx_writer.py`: the builder (standard-library Python).
