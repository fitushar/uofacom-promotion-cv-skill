# COM–Tucson promotion dossier CV: rules in brief

Summarized from the public University of Arizona and College of Medicine – Tucson
documents below (checked 2026-12-06). Faculty Affairs revises these, and the official
documents win if anything differs.

- [Headings for the U of A Curriculum Vitae for Promotion Dossier](https://medicine.arizona.edu/sites/default/files/2023-12/cv_headings_for_the_u_of_a_curriculum_vitae.pdf) (the main source)
- [CV Guidelines, College of Medicine annotated version (2016)](https://medicine.arizona.edu/sites/default/files/2023-12/cvguidelines-comannotations-032316_0.pdf)
- [Clinical Promotion Dossier 2020/2021](https://medicine.arizona.edu/sites/default/files/2023-12/clinical_faculty_dossier_final_02.27.2020.pdf) (Section 3 and Appendix B cover the CV)
- [2026-27 Guide to the Career-Track Promotion Process](https://facultyaffairs.arizona.edu/sites/default/files/2026-03/2026-27-Guide-to-the-Career-Track-Promotion-Process.pdf)
- [2024-25 Guide to the Promotion Process for Continuing Status and Tenure Track](https://facultyaffairs.arizona.edu/sites/default/files/2024-02/24-25%20Guide%20to%20the%20Promotion%20Process%20for%20CSP%20and%20PT.pdf)
- [COM Promotion and Tenure Process page](https://medicine.arizona.edu/internal-resources/faculty-affairs/promotions-reviews/promotion-and-tenure-process)

## Everywhere
- Name and contact in any format. Every other section runs **oldest to newest**, with **dates at the left margin**.
- If a section has nothing to list, write N/A or delete the heading.
- Teaching and mentoring are **not** on the CV. They go in the teaching section of the dossier.

## Sections, in order
1. **Chronology of Education.** Month/Year, no gaps (include leaves and military service). Institutions, degrees and dates awarded; dissertation or thesis title and advisor; major field(s); **Board Certifications & Licenses** with month/year.
2. **Chronology of Employment.** Month/Year, no gaps. Include active and shared UA appointments.
3. **Honors and Awards.** No grants. Include visiting professorships, teaching awards, patents and honorary society memberships such as Fellow designations.
4. **Service/Outreach** *(time limited)*. Dates as `2015`, `2015-2017` or `2018 –`. A separate subsection for each of Local/State Outreach, National/International Outreach, Departmental, College and University Committees, and Other Committees (editorial boards and similar). Memberships in organizations are listed under outreach.
5. **Publications/Creative Activity.** Published and Accepted, oldest to newest, numbered from the earliest. Scholarly Books and Monographs (not textbooks); Chapters; Refereed Journal Articles; Other Peer-Reviewed and Electronic Publications. Work that was not peer reviewed is listed apart. All authors in order, the **candidate's name in bold**, full citation with pages, and **PMID**; `*` before work done substantially as a graduate student; English translation of foreign titles; acronyms spelled out. APA is acceptable; ORCID is optional. The career-track guide also asks for `#` by open access work and for mentee co-authors to be marked (shown as superscript `o`).
6. **Work in Progress.** Publications and other creative work in progress, including submitted manuscripts.
7. **Media.** Performances, exhibits, recordings, web-based material and patient education material.
8. **Conferences/Scholarly Presentations** *(time limited)*. Invited first, then submitted; may be split into regional, national and international; title, meeting and location for each; peer-reviewed abstracts may go at the end.
9. **Awarded Grants and Contracts** *(time limited for non-clinical)*. NIH Other Support style: title (plus a 1 or 2 line description if the title is vague), dates, percent effort or person months, role, all co-PIs, source, and amount. Non-clinical also needs direct and indirect amounts and how much comes to UA and to the department. Grouped as Federal, State, Industry, Private Foundation.
10. **Pending or Submitted Grants and Contracts.** Same fields, each marked pending or unfunded.
11. **List of Collaborators and their Organizational Affiliations.** Alphabetical by last name. Co-authors (papers and abstracts), co-editors and grant collaborators from the 60 months before submission, plus the candidate's advisors and sponsors (and, for non-clinical, mentors, supervisors and close coworkers from any time). If there are none, say so explicitly.
12. **Signed Statement by Candidate.** The exact official sentence (below).

## Journal names
The headings document says "spell out acronyms"; the COM annotation says "Spell out
acronyms in titles (refer to Index Medicus/PubMed)" and "follow standard formatting for
such citations". So acronyms such as JVIR or AJR are not allowed. Full journal names and
NLM (PubMed) abbreviations such as J Vasc Interv Radiol both meet the rule. This skill
writes full names, one style for the whole CV.

## Department name
The Department of Medical Imaging is now the Department of Radiology and Imaging
Sciences. `build_cv.py` writes the current name and lists each change in the checklist.

## Time limit (sections marked *time limited*)
| Format | Rule as written | Setting in `formats/*.json` |
|---|---|---|
| Non-clinical | Period in current rank, up to 10 years (2026-27 career-track guide; 2024-25 tenure guide) | `max_years: 10`; Service, Presentations, Grants |
| Clinical | Limited to time in current rank (clinical dossier Appendix B) | `max_years: null`; Service, Presentations |

An older provost guide (2021-22) used "the last five years in current rank". Ask Faculty
Affairs if your department still uses a cap for clinical faculty.

## Signed statement
- **Non-clinical** (headings document; last page of dossier Section 5): "Sections 4 and 5 are true and accurate statements of my activities and accomplishments. I understand that misrepresentation in securing tenure and promotion may lead to dismissal or suspension under ABOR Policy 6-201 J."
- **Clinical** (clinical dossier; last page of Section 4): "Sections 3 and 4 are true and accurate statements of my activities and accomplishments. I understand that misrepresentation in securing promotion and tenure may lead to dismissal or suspension under ABOR Policy 6-201 J."
