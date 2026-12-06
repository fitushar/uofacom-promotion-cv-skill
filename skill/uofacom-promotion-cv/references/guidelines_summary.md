# COM–Tucson promotion dossier CV: rules in brief

Summarised from the public College of Medicine – Tucson Faculty Affairs documents
(checked 2026-12-06). Faculty Affairs revises these; the official PDFs win if anything differs.

- CV guidelines (non-clinical): https://facultyaffairs.medicine.arizona.edu/sites/default/files/CV_Guidelines_for_College_of_Medicine_Tucson.pdf
- Headings for the UA CV: https://medicine.arizona.edu/sites/default/files/2023-12/cv_headings_for_the_u_of_a_curriculum_vitae.pdf
- Clinical dossier with appendices (Appendix B = CV): https://facultyaffairs.medicine.arizona.edu/sites/default/files/documents/clinical_faculty_dossier_with_appendices.pdf
- Process page: https://www.medicine.arizona.edu/internal-resources/faculty-affairs/promotions-reviews/promotion-and-tenure-process

## Everywhere
- Name & contact: any format. Every other section runs **oldest to newest**, with **dates at the left margin**.
- Empty section: write N/A or delete the heading.
- Teaching and mentoring are **not** on the CV; they go in the Teaching Portfolio section of the dossier.

## Sections, in order
1. **Chronology of Education.** Month/Year, no gaps (include leaves and military service). Institutions, degrees and dates awarded; dissertation/thesis title and advisor; major field(s); **Board Certifications & Licenses**.
2. **Chronology of Employment.** Month/Year, no gaps. Include active and shared UA appointments.
3. **Honors and Awards.** No grants. Include visiting professorships, teaching awards, patents and Fellow designations.
4. **Service/Outreach** *(time-limited)*. Dates as `2015`, `2015-2017`, `2018 –`. Separate subsections: Local/State Outreach; National/International Outreach; Departmental, College and University Committees; Other Committees (editorial boards, etc.).
5. **Publications/Creative Activity.** Published and Accepted, oldest to newest, in four groups: Scholarly Books & Monographs (not textbooks); Chapters; Refereed Journal Articles; Other Peer-Reviewed and Electronic Publications. List all authors in order, with the **candidate's name in bold**, full citation with pages, and **PMID**; `*` before work done substantially as a graduate student; superscript `o` after advisee or mentee co-authors; English translation of foreign titles; spell out acronyms. APA is acceptable; ORCID optional.
6. **Other Scholarship.** Abstracts, software, proceedings, curricula, patents, pamphlets, research projects.
7. **Work in Progress.**
8. **Media.** Interviews, exhibits, recordings, web and patient-education material.
9. **Conferences/Scholarly Presentations** *(time-limited)*. Invited first, then submitted; may be split into regional, national and international; title, meeting and location for each; peer-reviewed abstracts may go at the end.
10. **Awarded Grants and Contracts** *(time-limited)*. NIH Other Support style: title (plus a 1–2 line description if the title is vague), dates, % effort, role, all co-PIs, source, full amount with direct and indirect. Grouped as Federal, State, Industry, Private Foundation.
11. **Submitted Grants/Contracts** *(time-limited)*. Same fields, each marked Pending or Unawarded.
12. **List of Collaborators and Organizational Affiliations.** Table of last name, first name, institution and type. Co-authors and grant collaborators from the last 60 months, plus lifetime advisors, mentors and sponsors.
13. **Signed Statement by Candidate.** Use the wording from the current official template.

## Time limit (sections marked *time-limited*)
| Format | Rule as written | Setting in `formats/*.json` |
|---|---|---|
| Non-clinical | Time in current rank at COM–Tucson, up to ten years | `max_years: 10` |
| Clinical | Current rank, or the last five years in current rank | `max_years: 5`; confirm locally |

## Signed statement placement
- Non-clinical: last page of dossier Section 5; certifies Sections 4 and 5.
- Clinical: last page of Section 4 (Candidate Statement); certifies Sections 3 and 4.
