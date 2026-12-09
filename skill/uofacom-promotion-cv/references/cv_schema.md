# CV data schema (what to extract)

Write one JSON file, `cv.json`. `scripts/build_cv.py` turns it into the formatted Word CV.
Complete examples are in `examples/extracted/*.json` in the GitHub repo.

**Golden rule.** Copy facts from the source documents. Never invent, estimate or "complete"
anything. Leave a field out when the source doesn't give it. The script highlights the gap
in yellow and lists it in the review report.

Dates are `"YYYY-MM"` when the month is known, otherwise `"YYYY"`. Write `"end": "present"`
for anything still going on, and leave `end` out when the source doesn't give one: the CV then
shows a yellow gap instead of "present". Convert other styles exactly: `03.2015` and `March 2015`
both become `"2015-03"`. "Spring 2019" becomes `"2019"` plus a flag.

```jsonc
{
  "source_inventory": [                       // WRITE THIS FIRST, before sorting anything (see below)
    { "heading": "Committees and Service", "entries": 9 },
    { "heading": "Publications", "entries": 24 }
  ],
  "dossier": {
    "format": "clinical | non_clinical",     // ask the user if unsure
    "submission_date": "2027-02",             // planned submission month; leave out if unknown
    "collaborators_confirmed_none": true      // ONLY after the user confirms there were no collaborators
  },
  "candidate": {
    "full_name": "Jordan A. Rivera, MD",
    "name_variants": ["Rivera JA", "Rivera J"],   // EXACT author strings used for the candidate, including a former name
    "current_rank": "Associate Professor, Clinical Scholar Track",
    "current_rank_start": "2020-07",              // needed for the time-in-rank limit
    "track": "clinical | career | tenure",        // picks the signed statement wording
    "orcid": "0000-0002-0000-0001",
    "contact": ["Department of Radiology and Imaging Sciences", "University of Arizona College of Medicine – Tucson", "email"]
  },

  "education": [{
    "start": "2004-08", "end": "2008-05",
    "degree": "Doctor of Medicine (MD)", "field": "Medicine",
    "institution": "Baylor College of Medicine", "location": "Houston, Texas",
    "date_awarded": "2008-05",                    // only if the source states it; never copy the end date
    "thesis_type": "Dissertation | Thesis", "thesis_title": "...", "advisor": "Helen Okoro, PhD"
  }],
  // Residency, fellowship, internship and postdoc go in education unless the CV lists them
  // as jobs. Leaves of absence and military service also go here, so the chronology has no
  // gaps (official CV headings: "Include any leaves, military, etc."):
  // { "start": "2017-01", "end": "2017-04", "description": "Parental leave" }
  // Don't copy notes such as "(source: ...)" into any field.
  // Keep each in ONE place only. Foreign degrees keep their own name (e.g.
  // "Dr. med.", "Habilitation"); never translate them into a US degree.

  "certifications": [{ "start": "2013-06", "end": "present", "name": "Diagnostic Radiology",
                       "issuer": "American Board of Radiology", "status": "active",
                       "number": "75571" }],          // licence or certificate number, only if the source gives it

  "employment": [{ "start": "2014-08", "end": "2020-06", "title": "Assistant Professor of Radiology",
                   "department": "Department of Radiology", "institution": "University of New Mexico",
                   "location": "Albuquerque, New Mexico", "note": "joint appointment" }],
  // Location only when the source gives it.
  // "paid": false ONLY when the source says the job was unpaid or volunteer. Such a job that ended
  // before the current rank is left off and listed in the checklist. Leave "paid" out otherwise.

  "honors": [{ "date": "2021", "title": "Fellow", "organization": "American Society of Neuroradiology" }],
  // "date" may be a year range such as "2020-2021" (also in media and work_in_progress).
  // Latin honors (cum laude, magna cum laude) go here, with the school as organization.
  // Grants are NOT honors (an "RSNA Research Scholar Grant" goes in grants). Patents,
  // visiting professorships, teaching awards and Fellow designations ARE honors.
  // For a patent, put the patent number in "description".

  "service": [{ "category": "local_state | national_international | department | college | university | other",
                "start": "2016", "end": "present", "role": "Member",
                "body": "Quality, Safety and Value Committee, American Society of Neuroradiology" }],
  // department/college/university = UA committees. Editorial boards, study sections, ad hoc
  // reviewing = "other". Professional society committees = "national_international".

  "publications": [{
    "category": "book | chapter | journal_article | other_peer_reviewed | non_peer_reviewed",
    "status": "published | accepted",
    "authors": ["Rivera JA", "Okafor N"],       // ALL authors, in order, same style throughout
    "title": "...", "title_english": "(only if the title is not in English)",
    "journal": "Journal name SPELLED OUT, e.g. American Journal of Neuroradiology",
    "year": 2025, "month": 3, "volume": "314", "issue": "2", "pages": "e241122",
    "doi": "10.xxxx/...", "pmid": "12345678",
    "open_access": true,                         // only if the source says so -> # mark (non-clinical)
    "case_report": true,                         // journal_article that is a case report (title or source says so)
    "grad_student_work": false,                  // true -> asterisk (work done as a graduate student)
    "mentee_authors": ["Ruiz M"],                // advisees/mentees -> superscript o
    // chapters: "editors": [...], "book_title", "edition", "publisher", "publisher_location", "pages"
    // books: "publisher", "publisher_location", "edition", "isbn", "book_type"
    // other_peer_reviewed and non_peer_reviewed: "venue", "details", "url"
    "check": {                                   // ONLY after looking the item up (SKILL.md step 4); see "Citation check" below
      "searched": ["PubMed", "Crossref"],
      "record": { "source": "PubMed", "url": "https://pubmed.ncbi.nlm.nih.gov/12345678/", "type": "Journal Article",
                  "title": "...", "authors": ["Rivera JA", "Okafor N"], "journal": "...", "year": 2025,
                  "volume": "314", "issue": "2", "pages": "e241122", "doi": "10.xxxx/...", "pmid": "12345678" }
    }
  }],
  // If the source shortens an author list with "et al.", copy the names that are there and end the
  // list with "et al.": the CV shows a yellow gap and the checklist asks for every author. The
  // citation check fills the full list from the official record when it finds one.

  "work_in_progress":  [{ "date": "2025", "text": "Natarajan PS, Ruiz M. ... Under review, Medical Image Analysis." }],
  "media":             [{ "date": "2024-05", "text": "Expert interview, ... (KGUN 9 News, Tucson)" }],

  "presentations": [{
    "type": "invited | submitted | abstract",    // invited ONLY if the source says invited, keynote, plenary or
                                                 // visiting professor; labelled "abstract" or "poster" = abstract;
                                                 // oral, podium or contributed talk with no published abstract =
                                                 // submitted; unknown = list the talk without "type"
    "scope": "international | national | regional",   // if not stated, infer from the meeting and flag it
    "date": "2025-11", "title": "...", "meeting": "Radiological Society of North America Annual Meeting",
    "location": "Chicago, Illinois", "role": "Invited refresher course",
    // a talk or poster published as an abstract (any type but invited) may also have these;
    // with authors, published_in or doi it is looked up by the citation check:
    "authors": ["Rivera JA", "Gomez T"], "published_in": "Radiology 2023;309(S1):S112", "doi": "10.xxxx/...",
    "check": { "searched": ["meeting website"], "record": { "source": "meeting website", "url": "...",
               "type": "meeting abstract", "title": "...", "meeting": "...", "date": "2025-11", "location": "...",
               "doi": "...", "published_in": "..." } }
  }],

  "grants": [{
    "status": "awarded | pending | unawarded",
    "category": "federal | state | industry | foundation",   // leave out for internal UA funding and flag it
    "identifier": "R01 CA000001", "title": "...", "description": "(1-2 lines if title is vague)",
    "agency": "National Institutes of Health / National Cancer Institute",
    "pi": "(name of the PI, only when the candidate is not the PI)",
    "role": "Principal Investigator",
    "percent_effort": 30,                        // or "person_months": 1.2 if that is what the source gives
    "co_pis": ["Tanaka H"],                      // names from the source; "none" ONLY if the source says none;
                                                 // otherwise leave out ([] also counts as unknown)
    "start": "2021-09", "end": "2026-08", "submitted_date": "2026-04",
    "total_amount": 3100000, "direct_amount": 2000000, "indirect_amount": 1100000,
    "ua_amount": 3100000, "department_amount": 2500000,  // only if the source gives them
    "percent_credit": 60,    // the candidate's percent credit for the award, only if the source gives it
    "clinical_trial": true   // a clinical trial (registry number such as NCT01234567 in "identifier",
                             // or the source calls it a trial). Listed under "Clinical Trials" in grants,
                             // funded or not; leave amounts out when the source gives no budget
  }],
  // Only compute indirect = total - direct when BOTH numbers are in the source; say so in flags.

  "advisors": [{ "last": "Okoro", "first": "Helen", "institution": "University of Wisconsin–Madison",
                 "relationship": "Dissertation advisor | Postdoctoral advisor | Mentor | Sponsor | Supervisor" }],
  "collaborators": [{ "last": "Patel", "first": "Rohan", "institution": "University of Arizona",
                      "type": "Co-author" }],
  // Optional. The script builds the collaborator table from publication authors (last 60
  // months), grant co-PIs and advisors. Add entries only to supply first names or
  // institutions that are actually in the source.

  "not_on_cv": [{ "category": "Teaching", "destination": "Teaching Portfolio",
                  "text": "Weekly neuroradiology case conference for residents (2020–present)" }],
  // Teaching, courses, curricula, mentoring and advising do NOT go on the dossier CV.

  "flags": [{ "section": "Grants", "item": "RSNA Research Scholar Grant",
              "issue": "Direct/indirect split not in source CV" },
            { "section": "Publications", "item": "Duplicate of item 12", "issue": "Listed twice in the CV; kept once",
              "source_heading": "Publications", "not_placed": true }]
  // Everything you were unsure about: placement choices, ambiguous dates, items you split,
  // merged or moved, numbers you derived, conflicts between documents. One line each.
}
```

## Completeness check (source_inventory and source_heading)

Before you sort anything, go through the main CV document from top to bottom and write
`source_inventory`: every heading, exactly as written, with the number of entries under it
(an entry is one degree, job, committee, paper, talk, grant, teaching line and so on, even
if it wraps onto several lines). Count only the main CV, not a biosketch or Other Support.

Then give every item you write from the main CV a `"source_heading"`: the heading it sat
under in the original, even if you move it (a talk listed under "Committees and Service"
keeps `"source_heading": "Committees and Service"` but goes in `presentations`). This
applies to every list above, including `not_on_cv`. An entry you deliberately leave out (a
duplicate, "references available on request") gets a flag with its `source_heading` and
`"not_placed": true`.

The script compares the two. If a heading has fewer placed items than entries, the
checklist tells the person to look for the missed ones. **Write the counts once and never
lower them to make the check pass.** If the check reports a shortfall, find the missing
entries and add them, or flag them with `not_placed`.

## Citation check (the `check` block)

Add `check` to a publication or presentation only after you looked it up. `searched` lists
where you looked (for example "PubMed", "Crossref", "Google Scholar", "meeting website").
If you found the same work, `record` holds its details **copied exactly as the page shows
them** (authors in whatever form the page uses; the script converts them), plus:
- `source`: one of PubMed, Europe PMC, Crossref, DOI, publisher, journal website, meeting
  website, abstract archive (official: corrections allowed), or Google Scholar, OpenAlex,
  Semantic Scholar, ResearchGate, web search (finders: the script only reports them).
- `url`: the page you read (or give `doi` or `pmid`). A record without one is not used.
- `type`: what the page says the work is (journal article, review, book chapter, preprint,
  meeting abstract, erratum...).

Leave out `record` when you found nothing. Never edit the item's own fields to match the
record and never fill `record` from memory: the script applies corrections only when the
title, first author, year (within one) and the candidate's name all match, the type fits,
and the source is official. Everything else goes to the checklist for a person.

## Placement guide

| In the source | Goes to |
|---|---|
| Degrees, residency, fellowship, internship, postdoc | `education` |
| Board certification, medical license | `certifications` |
| Faculty and staff jobs, joint/shared UA appointments | `employment` |
| Leaves of absence, military service | `education` (official headings put them in the education chronology) |
| Awards, Fellow (FACR, FASNR...), visiting professorships, named lectureships, patents, teaching awards, AOA | `honors` |
| Grants of any kind (even ones called "award" or "scholar grant"), contracts, clinical trial agreements | `grants` |
| Clinical trials (site PI, sub-investigator, with or without funding) | `grants` with `"clinical_trial": true`, status awarded (active or completed) |
| Department/college/university committees | `service` with that category |
| Society committees, national boards, society memberships (role "Member") | `service` national_international (or local_state for local and state groups) |
| Editorial boards, study sections, ad hoc reviewing | `service` other |
| Community outreach, health fairs, state boards | `service` local_state |
| Peer-reviewed papers | `publications` journal_article |
| Accepted, in press, forthcoming | `publications` with status accepted |
| Peer-reviewed proceedings papers, MedEdPORTAL, peer-reviewed software papers | `publications` other_peer_reviewed |
| Letters, editorials, newsletters, magazine pieces, non-reviewed proceedings | `publications` non_peer_reviewed |
| Submitted, under review, preprint, in preparation, ongoing research projects | `work_in_progress` |
| Talks, grand rounds, seminars, oral presentations without a published abstract | `presentations` invited or submitted |
| Anything the source labels an abstract or a poster | `presentations` abstract |
| Software, websites, videos, TV, radio, podcasts, press quotes, patient education material | `media` |
| Courses, lectures to trainees, curricula, mentoring, advising, learner evaluations | `not_on_cv`, Teaching Portfolio |
| Teaching roles listed as service, such as case conference facilitator or board exam remediation counselor | `not_on_cv`, Teaching Portfolio |
| RVUs, case volumes, clinical quality metrics, privileges | `not_on_cv`, clinical portfolio (not CV) |
| Date of birth, age, citizenship, visa status, marital status, photo, ID numbers other than licences | `not_on_cv`, category "Personal details", destination "Not part of the dossier CV" |
| Home address, phone, personal email | keep in `candidate.contact` as given (name and contact have no set format) |

## Spelling out acronyms

Spell out acronyms in journal, committee, society, meeting and agency names, e.g.
"American Journal of Neuroradiology", not "AJNR". Keep article **titles** exactly as
published. If you are not sure what an abbreviation stands for, keep it and add a flag.
