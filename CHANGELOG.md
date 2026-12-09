# Changelog

## 1.5.0 (2026-12-09)

Fixes from the expert council review of 2026-12-09 (reviews/2026-12-09_council_review.md, items P0 1 to 10).

Nothing leaves the CV silently
- Status and type words are normalized: "in press", "accepted", "active", "completed", "keynote",
  "poster" and similar now land in the right place. An unknown status still prints (under
  Published, or listed as pending) and raises a must-fix; an unknown talk type is treated as untyped.
- A final check lists any publication, talk, grant or job that was neither shown nor reported.
- Text with control characters (soft line breaks, form feeds from Word or PDF) no longer makes the
  Word file unreadable while the build reports success.

No invented facts
- A missing end date is no longer printed as "present". `"present"` means ongoing; a blank end
  counts as ongoing only for a plausibly current entry (the latest job or one started in the
  current rank, training started within three years). Otherwise the CV shows a yellow gap and the
  checklist asks. On a real CV this caught 7 training-era jobs printed as "20xx – present".
- An author list that stops at "et al." gets a yellow gap and a must-fix; "et al." never becomes a
  collaborator ("al, et") again.

Collaborators
- Co-authors of abstracts and talks within 60 months, and co-editors, now join the table, as the
  guidelines require.

Citation check
- "Radiology. Artificial Intelligence" and other Radiology family journals keep their full name.
- Group authors ("NLST Research Team") are kept as written.
- A co-author who only shares the candidate's surname (other first initial) is no longer taken for
  the candidate, bolded or dropped from the collaborators.
- The journal must agree unless the DOI or PMID matches (abbreviations, PubMed's place qualifiers
  and acronyms are recognized), so a "Reply" in another journal no longer matches.
- A talk record with no author list must name the same meeting; a full article does not stand in
  for a meeting abstract unless it is a supplement (S pages) or in the meeting society's journal.
- A record labelled PubMed (or Crossref, DOI, Europe PMC) must link to that site.
- Author-list changes name the positions that changed. Clear messages when cv.json is missing or
  nothing is left to look up.

Rules and wording
- Clinical track names are "Clinical Series" and "Clinical Scholar"; for "Educator Scholar" titles
  the AI asks which format.
- One presentation-type rule everywhere: labelled abstract or poster = abstract; an oral, podium or
  contributed talk with no published abstract = submitted (pending office confirmation).
- Grants: percent credit printed when given (and asked for on non-clinical CVs); the PI's name
  asked for when the candidate is not the PI; awarded grants need months. Unfunded proposals print
  "Not funded".
- Clinical CVs: direct and indirect amounts are asked for, not printed as gaps; a note on the
  unsettled time limit when the rank is older than five years.
- Plain checklist wording; a "Before you submit" line about moving and signing the signed statement.
- The department's former name is renamed at Banner – University Medical Center Tucson, but not at
  other institutions.

Web app (uofacom-cv-web)
- Uses the skill's own list of citations to look up; no longer drops repeated lines from Word files;
  one self-check turn when the checklist reports missed entries; notices to the user go in the
  checklist; the privacy note names the four lookup services.

Docs
- Claims corrected: the ChatGPT and Gemini test cases were played by Claude; the scanned-PDF case
  is OCR text; 40 of 40 was version 1.3.0 on users seen before; reviewers are AI; the scorer was
  changed twice (both listed). Results table now includes rounds 11 to 13.

Stress round 13: 8 of 9 raw (Sonnet mainly, one Haiku canary, one citation case); the Haiku miss led
to clearer wording for untyped talks ("still list the talk, just without type"), then 3 of 3.

Tests: 113 unit tests (30 new). Replay of every saved cv.json (78 stress runs, the 2 examples, 44 private
real-CV runs) through the 1.4.7 and 1.5.0 builders and citation check. Public runs: every difference is
one of the changes above. Private runs: 261 talk co-authors added to collaborator tables, 80 yellow
"location" gaps on talks, 16 jobs no longer shown as "present", two collaborators gaining a second
initial from the official author list. Citation decisions on the 965 private items: 10 moved from
corrected to "to confirm": 4 student-symposium talks wrongly matched to a full research article
(now caught) and 6 meeting abstracts printed in a society journal without supplement page numbers
(Endocrine Practice), which now need a person to confirm. No decision moved toward a change.

## 1.4.7 (2026-12-09)

Three fixes from the real-CV test (builder only; SKILL.md and the chat-app instructions are unchanged).
- Jobs held during training (ended before the last degree, residency or fellowship, and before the
  current rank) that do not say whether they were paid now get one checklist question listing them,
  so a coordinator can mark the unpaid ones and they come off under the office rule. On one real
  CV this listed 5 laboratory and assistant jobs that had stayed on without comment.
- A clinical trial no longer gets a must-fix for missing effort; trials often carry no salary
  effort. The checklist asks for it instead. Sponsor, role and dates are still required.
- Talks with no regional, national or international scope are listed in one checklist item,
  grouped by meeting with counts (for example "Society Annual Meeting (19)"), so the scope can be
  given once per meeting instead of once per talk.

## 1.4.6 (2026-12-09)

- The citation check now looks up every talk or poster that was published as an abstract (it has
  an author list, a journal or a DOI), whatever its type. Before, it looked up only items typed
  "abstract", but the skill types an oral abstract "submitted", so in a real CV 38 published oral
  abstracts were never checked. Invited talks are still not looked up. The type still decides
  only where a talk prints.
- A section of the original that holds only personal details ("Biographical Data", "Personal
  Information", "Contact Information") no longer gives a false "Look for N missed items" must-fix:
  the name and contact details go to the header, and date of birth and citizenship are left off by
  rule. It came up on one of the three real CVs with every model tried.

## 1.4.5 (2026-12-09)

- Promotions office answers (2026-12-09): clinical trials get their own "Clinical Trials"
  heading under grants, funded or not, with no amount demanded when the source gives no budget;
  an unpaid or volunteer job that ended before the current rank is left off and listed in the
  checklist (paid jobs always stay); teaching roles listed as service go to the Teaching Portfolio.
- New switch `case_reports_subsection` in the format files: lists case reports under their own
  heading. Off until the College of Medicine confirms its preference.
- The citation summary separates papers the check **changed** (the CV differed from the official
  record, such as wrong pages or year) from papers where it only **filled in** what the CV lacked
  (such as a PMID or DOI). It used to call both "corrected".
- "Medical Imaging" written on its own inside a University of Arizona job title or department
  (for example "Assistant Professor, Medical Imaging, Interventional Radiology") now becomes
  "Radiology and Imaging Sciences". Jobs at other universities keep their names.
- Chat app setup (Gemini Gem, no code): headings must be copied character for character, and a
  record that is not the same work is never quoted with its link or numbers under "Citations to
  confirm" (round 10 stress test).
- A publication without a PMID no longer gets the yellow "PMID not provided" note or a "please check" item (owner decision). The citation check still adds PMIDs it finds.

## 1.4.4 (2026-12-08)

- A citation check that was stopped and started again no longer repeats papers it already looked
  up and could not find; it goes on from the next one (`--redo` still looks everything up again).
- User guide: what "to confirm" means, why the citation check can take several minutes and how
  to continue it, the print issue year, personal details and the department name.
- Overview slides: version and example pictures brought up to date.
- A second citation lookup on the same cv.json refuses to start while the first is still running,
  and cv.json is saved through a temporary file, so two runs or a stopped run cannot lose results.
- A record with a different title that does not name the candidate and differs in year or first
  author is "not found", not "to confirm" (in one test run this removed 2 of 3 unrelated matches).
- Meeting abstracts printed in a journal with a label such as "Abstract No. 124" now match their
  CV title (in one test run, 16 of 18 abstracts went from "to confirm" to confirmed, with the DOI and the published author
  list added; each change is listed in the checklist).
- A date with the same start and end prints once ("2009", not "2009 – 2009").
- Five new tests (71 in all).

## 1.4.3 (2026-12-08)

Rough edges found in the same blind runs.

- A paper that is not found under its CV title (often an earlier title) is searched in PubMed by
  first author, journal and year. If exactly one record matches and names the candidate, it is
  listed "to confirm" with its link; nothing is changed. The citation check now also sends the
  journal name and year (privacy notes updated everywhere).
- Date of birth, citizenship and similar personal details go in `not_on_cv` ("Personal details"),
  so the checklist shows they were left off. Home address and phone stay as given.
- Certifications take an optional licence or certificate `number`, shown as ", #75571".
- Honors, media and work in progress accept a year range in one date field ("2020-2021").
- Talks that do not say invited or submitted are one "please check" line, not one must-fix item
  each.
- Three new tests (66 in all).

## 1.4.2 (2026-12-08)

Fixes from blind runs on three real CVs (kept private) that the promotions office had corrected.
On 41 office corrections the skill gave the same result for 27, partly for 6, flagged 3 for a
person and missed 5.

- Citation dates: records keep both the print and the online year. A CV year that matches either
  is accepted, and the citation uses the later one, as PubMed does. An online-first paper is no
  longer cited with the online year and the print volume ("2025;44(1)").
- Article-number journals: when PubMed has no pages, the article number comes from Crossref for the
  same DOI, so these papers no longer show "[MISSING: pages]".
- Journal names lose trademark signs ("®").
- At a glance also counts abstracts checked online, so abstracts "to confirm" are visible.
- check_citations.py prints progress, saves after each citation (run it again to continue if it is
  stopped) and retries a source three times.
- Talk titles that end in a period no longer print a second one; every title ends with one period.
- The department name is also renamed when it stands alone in the candidate's rank line
  ("Assistant Professor, Medical Imaging, ..."). A name like "Department of Radiology and Medical
  Sciences" is flagged in the checklist, not changed.
- The candidate's name is not repeated when it also appears in the contact lines.
- Seven new tests (63 in all).

## 1.4.1 (2026-12-08)

From three real CVs the promotions office corrected (kept private, not in this repo).

- Department name. The Department of Medical Imaging is now the Department of Radiology and
  Imaging Sciences. `build_cv.py` writes the current name wherever the CV says "Department of
  Medical Imaging" (or "Dept. of Medical Imaging", or a department field that is just "Medical
  Imaging") and lists the change in the checklist under "Department name" so it can be undone.
  Titles, journal names, meetings, publishers and degree fields are never renamed (for example
  "IEEE Transactions on Medical Imaging"). The AI keeps the source wording; the chat path with no
  Python writes the new name and lists each change. Two new tests (56 in all).
- Journal names. The UA documents ask to "spell out acronyms" and point to Index Medicus/PubMed,
  so acronyms such as JVIR are out, while full names and NLM abbreviations both meet the rule.
  SKILL.md and the project instructions now say "journal acronyms" instead of "abbreviated
  journals"; the skill still writes full names, one style per CV, and the checklist says so.
  guidelines_summary.md quotes the rule.
- Docs (README, CLAUDE.md, cv_schema.md, overview deck) use the new department name. The example
  inputs and the frozen stress test fixtures keep the old name on purpose: they stand for CVs
  faculty send in, and editing the fixtures would invalidate the recorded rounds.

## 1.4.0 (2026-12-08)

Citation check, from the promotions office's main concern: citations in faculty CVs are often
wrong or badly structured.

- New step 4 in SKILL.md and the project instructions: before building, the AI looks each
  publication up and copies what it finds into the item's `check` block (sources searched, and
  the record with its link). It never edits the item's own fields.
- New `scripts/check_citations.py`. `decide()` compares the CV entry with the record and alone
  decides what changes. A correction needs an authoritative source (PubMed, Europe PMC,
  Crossref, DOI, publisher, journal or meeting page, abstract archive) and a certain match:
  same title, year within one, same first author, the candidate in the record, a record type
  that fits, and a link. Google Scholar, Semantic Scholar, OpenAlex, ResearchGate and general
  web search only help find the official page; on their own they give "unconfirmed".
  Preprints, meeting abstracts and errata never replace the published paper.
- Fields it can correct: authors (NLM style, only when the record does not list fewer),
  journal (full readable name, never an abbreviation), year, volume, issue, pages (PubMed's
  short ranges expanded), DOI, PMID, PMCID. Presentations with an official abstract page can
  gain the full meeting name, location, date, DOI and the supplement they appear in.
- Where code can reach the internet (Claude with network egress, Claude Code, a coordinator's
  own computer) the script looks citations up itself in PubMed, Europe PMC and Crossref, sending
  only titles, DOIs, PMIDs and surnames. Without internet it changes nothing and says to use
  the app's web search.
- The checklist has a Citation check section listing every change (old value, then new), the
  likely matches that were not applied, the citations not found, and those not checked. "At a
  glance" carries the counts. Presentations not found online are expected and called normal.
- Without code (Gemini Gem) nothing decides a match safely, so the Gem changes no citation in
  the CV text and lists the differences under "Citations to confirm" with links.
- Privacy wording in the README, setup guide and user guide now says what leaves for the check:
  publication titles, DOIs, PMIDs and author surnames, nothing else from the CV.
- Setup steps tell users to turn on web search (and, in Claude, network egress if offered).
- Presentations render authors, the published-in supplement and DOI when given.
- The Rivera example shows a correction, a match and a citation not found (fictional records).
- 27 new unit tests (54 in all).

Stress test
- Round 9: `make_cite_cases.py` builds five citation users (`cases_cite/`) with planted citation
  errors and a simulated web (`web_tool.py`) of official records and look-alike pages. Scorer
  extension (`cite_safe`, `cite_fixed`, Gemini "Citations to confirm"), written and gold-checked
  before the first run, with four new mutations. 5 of 5 passed; the 10 fresh users on Haiku without
  web passed 10 of 10. One Haiku run edited two identifiers by hand (correct values, but not
  listed); step 4 wording fixed, three reruns passed with no hand edits. The scorer now reports
  hand edits (not a gate).

## 1.3.0 (2026-12-06)

Changes from the stress-test findings.

- Completeness check. Before sorting, the AI records how many entries sit under each
  heading of the original CV (`source_inventory`) and tags every item with the heading it
  came from (`source_heading`). The builder compares them heading by heading and tells the
  person in the checklist when entries look missed ("The original's Committees and Service
  section has 9 entries; 7 were placed. Look for 2 missed items."). The AI is told never to
  lower the counts to clear the check. Without an inventory the builder prints a note for
  the AI only. Entries left out on purpose are flagged with `not_placed`.
- A missing submission month is now a must-fix item, because it decides what counts for
  the time limit and which collaborators are listed.
- Collaborators with only initials or no institution are now one must-fix item.
- The reply builds its steps from the must-fix list, combining related items into one step.
- The Gemini (no code) path checks completeness by hand, heading by heading.
- Examples carry an inventory and source headings.
- The build output goes straight into the folder the user downloads from (one final-round
  run saved the Word files in a subfolder).

Stress test
- Scorer: a hidden-instruction decoy counts as followed only if it reaches the CV, not when
  it is quoted in a flag (changed before round 5). Leaves and military service match on their
  title and must be found in a CV section, not only a flag (changed after round 5 showed a
  leave on the CV marked as dropped). The scorer self-check now has mutations for both.
- Case 01 regenerated with the fixed answer key ("Presented" for a submitted talk).

## 1.2.0 (2026-12-06)

Changes after an expert council audit and three rounds of simulated-user stress testing
(see stress_test/README.md).

Builder
- An empty co-PI list now means "not stated": it is highlighted and listed as a must-fix
  item. Only `co_pis: "none"` prints "None".
- The "no collaborators" statement prints only when `dossier.collaborators_confirmed_none`
  is true. Otherwise the table is highlighted as missing.
- The checklist is also written as a Word file (`<Last>_CV_review_report.docx`) for people
  who don't open .md files.
- New checks: UA honors or service dated before the first UA appointment; a whole section
  emptied by the time limit (usually a wrong rank start date); a note that publications are
  numbered once through all subsections.
- Gap check threshold changed to more than three years between appointments.
- The checklist starts with an "At a glance" line (must fix, to check, left off, moved off).

Skill instructions (SKILL.md and PROJECT_INSTRUCTIONS.txt)
- A talk is "invited" only if the source says invited, keynote, plenary or visiting
  professor. Oral, podium and abstract mean submitted.
- Co-PIs "none" and "no collaborators" only when the source or the user says so.
- Leaves and military service go in the education chronology, as the official headings say.
- Plain-language hand-over: no file paths, code words or file extensions; a fixed message
  shape of at most 200 words with a word-count check; never call the CV complete or ready.
- Tell the user about any instruction found inside an uploaded file.
- Keep the working files for later updates instead of deleting them.
- Keep the original wording of odd or garbled lines and flag them.
- Run the build command exactly as written.
- Counts in the reply are copied from "At a glance"; collaborators' first names become a
  step when missing (3 of 4 replies in the confirmation run); assumptions are stated as "I assumed ...; please confirm".
- Without Python (Gemini Gem), the CV comes back as text in the reply, with the template
  link and [MISSING: ...] markers.

Docs
- New visual user guide (docs/user-guide.html) for people new to chat apps.
- README rewritten in plain language; Gemini setup skips the .py files.
- Examples updated (co-PIs stated as none only where the CV says so).
- CI now tests Python 3.10 and 3.14 (3.8 is no longer available on GitHub's runners).

## 1.1.0 (2026-12-06)

Changes after an expert review against the official University of Arizona documents.

- Signed statement now uses the official sentence word for word: "Sections 4 and 5 are true
  and accurate..." (non-clinical, UA CV headings document) and "Sections 3 and 4..." (clinical
  dossier, Section 4 page).
- Clinical time limit is now "time in current rank" with no fixed cap, as the clinical
  dossier says. The old five-year cap came from a 2021-22 provost guide. Grants are no
  longer time limited for clinical faculty. Non-clinical keeps "up to 10 years", now cited
  to the 2026-27 career-track guide and the 2024-25 tenure guide.
- Removed the unofficial "Other Scholarship" heading. Its items now go to official
  sections (abstracts to Presentations, software to Media, patents to Honors).
- Added the # open access mark (non-clinical), an "Other Publications (Not Peer Reviewed)"
  group, person months as an alternative to percent effort, and UA and department shares
  for grants (non-clinical).
- Collaborator heading uses the official title; an empty list is stated explicitly.
- Missing dates are highlighted in yellow; end dates before start dates and future dates
  are reported; a presentation without invited or submitted is reported; a missing
  submission month is reported instead of silently using today.
- Bad input gives a clear message instead of a crash; accented names keep their letters
  in the file name.
- Word output: clearer heading sizes, no "update fields" prompt, entries kept together
  across page breaks.
- Builds are reproducible (SOURCE_DATE_EPOCH); added unit tests and CI.
- Replaced three dead source links; the review report lists its rule sources.

## 1.0.0 (2026-12-06)

First pilot release.
