# CV data schema (what to extract)

Write one JSON file. `scripts/build_cv.py` turns it into the formatted Word CV.
Complete examples: `examples/extracted/*.json` in the GitHub repo.

**Golden rule:** copy facts from the source CV. Never invent, estimate or "complete"
anything. Leave a field out if the CV doesn't say it. The script will highlight the gap
and list it in the review report.

Dates: `"YYYY-MM"` when the month is known, otherwise `"YYYY"`. Use `null` for an
end date that is ongoing ("present").

```jsonc
{
  "dossier": {
    "format": "clinical | non_clinical",     // ask the user if unsure
    "submission_date": "2027-02"              // when the dossier goes in; default: this month
  },
  "candidate": {
    "full_name": "Jordan A. Rivera, MD",
    "name_variants": ["Rivera JA", "Rivera J"],   // EXACT strings used in author lists -> bolded
    "current_rank": "Associate Professor, Clinical Scholar Track",
    "current_rank_start": "2020-07",              // REQUIRED for the time-in-rank limit
    "track": "clinical | career | tenure",        // picks the signed-statement wording
    "orcid": "0000-0002-0000-0001",
    "contact": ["Department of Medical Imaging", "University of Arizona College of Medicine – Tucson", "email"]
  },

  "education": [{
    "start": "2004-08", "end": "2008-05",
    "degree": "Doctor of Medicine (MD)", "field": "Medicine",
    "institution": "Baylor College of Medicine", "location": "Houston, Texas",
    "date_awarded": "2008-05",
    "thesis_type": "Dissertation | Thesis", "thesis_title": "...", "advisor": "Helen Okoro, PhD"
  }],
  // Residency, fellowship, internship and postdoc go in education (training) unless the CV
  // lists them as jobs. Keep each in ONE place only.

  "certifications": [{ "start": "2013", "end": null, "name": "Diagnostic Radiology",
                       "issuer": "American Board of Radiology", "status": "active" }],

  "employment": [{ "start": "2014-08", "end": "2020-06", "title": "Assistant Professor of Radiology",
                   "department": "Department of Radiology", "institution": "University of New Mexico",
                   "location": "Albuquerque, New Mexico", "note": "joint appointment" }],

  "honors": [{ "date": "2021", "title": "Fellow", "organization": "American Society of Neuroradiology" }],
  // Grants are NOT honors (an "RSNA Research Scholar Grant" goes in grants).

  "service": [{ "category": "local_state | national_international | department | college | university | other",
                "start": "2016", "end": null, "role": "Member",
                "body": "Quality, Safety and Value Committee, American Society of Neuroradiology" }],
  // department/college/university = UA committees. Editorial boards, study sections, ad hoc
  // reviewing = "other". Professional-society committees = "national_international".

  "publications": [{
    "category": "book | chapter | journal_article | other_peer_reviewed",
    "status": "published | accepted",
    "authors": ["Rivera JA", "Okafor N"],       // ALL authors, in order, same style throughout
    "title": "...", "title_english": "(only if the title is not in English)",
    "journal": "Journal name SPELLED OUT, e.g. American Journal of Neuroradiology",
    "year": 2025, "month": 3, "volume": "314", "issue": "2", "pages": "e241122",
    "doi": "10.xxxx/...", "pmid": "12345678",
    "grad_student_work": false,                  // true -> asterisk (work done as a graduate student)
    "mentee_authors": ["Ruiz M"],                // advisees/mentees -> superscript o
    // chapters: "editors": [...], "book_title", "edition", "publisher", "publisher_location", "pages"
    // books: "publisher", "publisher_location", "edition", "isbn", "book_type"
    // other_peer_reviewed: "venue", "details", "url"
  }],
  // Preprints and manuscripts under review are NOT publications -> work_in_progress.
  // Software, abstracts, proceedings, patents, curricula -> other_scholarship.

  "other_scholarship": [{ "date": "2019", "text": "OpenDCE: open-source ... toolbox. https://..." }],
  "work_in_progress":  [{ "date": "2025", "text": "Natarajan PS, et al. ... Under review, Medical Image Analysis." }],
  "media":             [{ "date": "2024-05", "text": "Expert interview, ... (KGUN 9 News, Tucson)" }],

  "presentations": [{
    "type": "invited | submitted | abstract",
    "scope": "international | national | regional",
    "date": "2025-11", "title": "...", "meeting": "Radiological Society of North America Annual Meeting",
    "location": "Chicago, Illinois", "role": "Invited refresher course"
  }],

  "grants": [{
    "status": "awarded | pending | unawarded",
    "category": "federal | state | industry | foundation",
    "identifier": "R01 CA000001", "title": "...", "description": "(1-2 lines if title is vague)",
    "agency": "National Institutes of Health / National Cancer Institute",
    "role": "Principal Investigator", "percent_effort": 30,
    "co_pis": ["Tanaka H"],                      // [] if none; omit only if the CV doesn't say
    "start": "2021-09", "end": "2026-08", "submitted_date": "2026-04",
    "total_amount": 3100000, "direct_amount": 2000000, "indirect_amount": 1100000
  }],
  // Only compute indirect = total - direct when BOTH numbers are in the CV; say so in flags.

  "advisors": [{ "last": "Okoro", "first": "Helen", "institution": "University of Wisconsin–Madison",
                 "relationship": "Dissertation advisor" }],
  "collaborators": [{ "last": "Patel", "first": "Rohan", "institution": "University of Arizona",
                      "type": "Co-author" }],
  // Optional. The script builds the collaborator table from publication authors (last 60
  // months), grant co-PIs and advisors. Add entries here only to supply first names or
  // institutions that are actually in the source.

  "not_on_cv": [{ "category": "Teaching", "destination": "Teaching Portfolio",
                  "text": "Weekly neuroradiology case conference for residents (2020–present)" }],
  // Teaching, courses, mentoring and advising do NOT go on the dossier CV.

  "flags": [{ "section": "Grants", "item": "RSNA Research Scholar Grant",
              "issue": "Direct/indirect split not in source CV" }]
  // Everything you were unsure about: placement guesses, ambiguous dates, items you split
  // or moved, numbers you derived. One line each. The person reviewing reads these first.
}
```

## Placement cheat-sheet

| In the source CV | Goes to |
|---|---|
| Degrees, residency, fellowship, internship, postdoc | `education` |
| Board certification, medical license | `certifications` |
| Faculty and staff jobs, joint/shared UA appointments | `employment` |
| Awards, Fellow (FACR, FASNR...), visiting professorships, patents, teaching awards | `honors` |
| Grants of any kind (even ones called "award" or "scholar grant") | `grants` |
| Department/college/university committees | `service` with that category |
| Society committees, national boards, study sections | `service` national_international or other |
| Editorial boards, ad hoc reviewing | `service` other |
| Community outreach, local health fairs, state boards | `service` local_state |
| Peer-reviewed papers | `publications` journal_article |
| Accepted / in press | `publications` with status accepted |
| Submitted, under review, preprint, in preparation | `work_in_progress` |
| Abstracts, posters (not presented talks), software, proceedings | `other_scholarship` |
| Talks, grand rounds, seminars, oral presentations | `presentations` |
| TV, radio, podcasts, press quotes, patient-education material | `media` |
| Courses, lectures to trainees, mentoring, advising | `not_on_cv` |

## Spelling out acronyms

Spell out acronyms in journal names, committee, society and agency names, e.g.
"American Journal of Neuroradiology", not "AJNR". Keep article **titles** exactly as
published.
