# Changelog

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
