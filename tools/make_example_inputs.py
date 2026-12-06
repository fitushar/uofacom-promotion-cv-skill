"""Create the fictional 'before' CVs in examples/input/ (messy, real-world style).

Everything here is invented: people, papers, grants, PMIDs (99xxxxxx) and DOIs (10.0000/...).
Requires python-docx (only for this helper, not for the skill).
"""
import os
from docx import Document
from docx.shared import Pt

OUT = os.path.join(os.path.dirname(__file__), "..", "examples", "input")

RIVERA = [
    ("title", "JORDAN A. RIVERA, MD"),
    ("p", "Associate Professor (Clinical Scholar Track), Dept. of Medical Imaging, UA COM-Tucson"),
    ("p", "1501 N Campbell Ave, Tucson AZ 85724 | jrivera@example.edu | ORCID 0000-0002-0000-0001"),
    ("p", "FICTIONAL EXAMPLE – all people, papers, grants and identifiers are invented."),
    ("h", "CURRENT POSITION"),
    ("p", "July 2020 – present  Associate Professor, Clinical Scholar Track, Medical Imaging, University of Arizona COM-T, Tucson AZ"),
    ("h", "PREVIOUS POSITIONS"),
    ("p", "2014-2020  Assistant Professor of Radiology, Neuroradiology Section, University of New Mexico, Albuquerque NM (started Aug 2014, left June 2020)"),
    ("h", "TRAINING"),
    ("p", "Neuroradiology Fellowship, Johns Hopkins Hospital, 7/2013-6/2014"),
    ("p", "Diagnostic Radiology Residency, Univ. of Michigan, 7/2009 - 6/2013"),
    ("p", "Internship (Transitional), St. Joseph Mercy Hospital, Ann Arbor, 2008-2009"),
    ("p", "MD, Baylor College of Medicine, Houston TX, May 2008"),
    ("p", "BS Biochemistry, University of Texas at Austin, 2000-2004"),
    ("h", "CERTIFICATION / LICENSURE"),
    ("p", "ABR Diagnostic Radiology 2013; Neuroradiology CAQ 2015"),
    ("p", "Arizona Medical License 2020-present, New Mexico Medical License 2014-2020 (inactive)"),
    ("h", "AWARDS"),
    ("p", "2023 - Teacher of the Year, Diagnostic Radiology Residency, UA"),
    ("p", "2021 Fellow, American Society of Neuroradiology (FASNR)"),
    ("p", "2019 RSNA Research Scholar Grant ($75,000)"),
    ("p", "2012 Roentgen Resident/Fellow Research Award"),
    ("h", "COMMITTEES & SERVICE"),
    ("p", "ASNR Quality, Safety and Value Committee, member 2016-present"),
    ("p", "Vice-chair, Radiology Residency Clinical Competency Committee, Dept of Medical Imaging, 2021-"),
    ("p", "COM-T Graduate Medical Education Committee 2022-2025"),
    ("p", "UNM Radiology Residency Selection Committee 2015-2019"),
    ("p", "Ad hoc reviewer: AJNR, Radiology, JACR (ongoing)"),
    ("p", "Editorial Board, American Journal of Neuroradiology 2022 –"),
    ("p", "Volunteer, Arizona Brain Injury Alliance community stroke screening, 2023, 2024"),
    ("p", "University of Arizona Faculty Senate 2024-"),
    ("h", "TEACHING"),
    ("p", "Weekly neuroradiology case conference for residents (2020–present), ~40 hrs/yr"),
    ("p", "Mentor, 3 medical students (summer research), 2022-2024"),
    ("h", "PUBLICATIONS (most recent first)"),
    ("p", "1. Rivera JA, Okafor N, Lindqvist E, Patel R. Automated triage of non-contrast head CT for intracranial hemorrhage: a prospective multicenter evaluation. Radiology. 2025;314(2):e241122. doi:10.0000/ex.radiol.2025.1 PMID 99100001"),
    ("p", "2. Chen L, Rivera JA. Fast MRI protocols for pediatric hydrocephalus follow-up. AJNR Am J Neuroradiol 2024;45(6):780-787. PMID 99100002"),
    ("p", "3. Rivera JA, Gomez T (resident), Shah K. Reducing gadolinium use in routine follow-up of meningioma. J Am Coll Radiol. 2023;20(3):301-309."),
    ("p", "4. Okafor N, Rivera JA, Brooks M. Inter-reader agreement for ASPECTS on CT vs DWI. Am J Neuroradiol 2022;43:112-118. PMID 99100004"),
    ("p", "5. Rivera J, Martinez D, Hughes P. Imaging of spontaneous intracranial hypotension: a pictorial review. RadioGraphics 2018;38(4):1100-1117. PMID 99100005"),
    ("p", "6. Rivera JA, Patel R. Deep learning detection of large vessel occlusion on CTA. Accepted, American Journal of Neuroradiology, Nov 2026."),
    ("p", "Book chapter: Rivera JA. Intracranial hemorrhage. In: Brooks M, Lin S, eds. Emergency Neuroradiology, 3rd ed. Philadelphia: Elsevier; 2021: 45-68."),
    ("h", "INVITED TALKS / PRESENTATIONS"),
    ("p", "Nov 2025 – 'AI triage for head CT: what we learned' – RSNA Annual Meeting, Chicago IL (invited refresher course)"),
    ("p", "May 2024 – ASNR Annual Meeting, Las Vegas NV – oral presentation (submitted): Gadolinium-sparing meningioma protocol"),
    ("p", "Mar 2023 – Grand Rounds, Dept of Radiology, Mayo Clinic Arizona, Phoenix AZ – 'Imaging of headache' (invited)"),
    ("p", "Oct 2021 – Arizona Radiological Society Fall Meeting, Scottsdale AZ – invited lecture 'Stroke imaging update'"),
    ("p", "Feb 2019 – Grand Rounds, UNM Neurology, Albuquerque (invited)"),
    ("h", "RESEARCH SUPPORT"),
    ("p", "Active: Arizona Biomedical Research Centre (ABRC) – 'Prospective validation of AI hemorrhage triage', PI, 10% effort, 07/2023-06/2026, total $450,000 ($360,000 direct / $90,000 indirect)"),
    ("p", "Active: Industry research agreement, NeuroVista Imaging Inc. – reader study of LVO detection software, site PI, 5%, 01/2024-12/2025, $120,000"),
    ("p", "Completed: RSNA Research Scholar Grant 2019-2021, PI, $75,000 – gadolinium dose reduction"),
    ("p", "Pending: NIH R21 (submitted Oct 2026) – Low-field portable MRI for stroke triage in rural Arizona; PI 15%; co-I Patel R, Okafor N; $275,000 direct over 2 years"),
]

NATARAJAN = [
    ("title", "Priya S. Natarajan, Ph.D."),
    ("p", "Research Associate Professor, Department of Medical Imaging, College of Medicine – Tucson"),
    ("p", "Member, BIO5 Institute | pnatarajan@example.edu"),
    ("p", "FICTIONAL EXAMPLE – all people, papers, grants and identifiers are invented."),
    ("h", "A. Positions, Scientific Appointments and Honors"),
    ("p", "2018–present  Research Associate Professor, Dept. of Medical Imaging, University of Arizona (since Aug 2018)"),
    ("p", "2018–present  Joint appointment, Biomedical Engineering, University of Arizona"),
    ("p", "2014–2018  Research Assistant Professor, Department of Radiology, Stanford University (Sept 2014 – July 2018)"),
    ("p", "2011–2014  Postdoctoral Fellow, Stanford Radiological Sciences Lab (mentor: Dr. Alan Whitfield)"),
    ("p", "Honors: Distinguished Investigator, Academy for Radiology & Biomedical Imaging Research (2024); "
          "ISMRM Junior Fellow (2013); NSF Graduate Research Fellowship (2007-2010); "
          "UA College of Medicine Early-Career Research Award (2020)"),
    ("h", "Education"),
    ("p", "Ph.D. Electrical Engineering (Medical Imaging), University of Wisconsin–Madison, Aug 2006 – Jul 2011. Dissertation: 'Compressed sensing reconstruction for dynamic contrast-enhanced breast MRI'. Advisor: Prof. Helen Okoro"),
    ("p", "B.Tech. Electronics, Indian Institute of Technology Madras, 2002-2006"),
    ("h", "B. Contributions / Publications"),
    ("p", "*Natarajan PS, Okoro H. Compressed sensing DCE-MRI of the breast. Magn Reson Med 2011;66(3):700-710. PMID 99200001  (*dissertation work)"),
    ("p", "Natarajan PS, Whitfield A. Self-supervised denoising for low-dose PET. IEEE Trans Med Imaging. 2016;35(8):1801-1812. PMID 99200002"),
    ("p", "Ruiz M°, Natarajan PS. Federated learning for prostate MRI segmentation across five sites. Med Image Anal. 2020;64:101722. PMID 99200003  (°graduate student mentee)"),
    ("p", "Natarajan PS, Ruiz M°, Feld J, Tanaka H. Uncertainty-aware lesion detection in breast MRI. Radiology: Artificial Intelligence 2022;4(5):e220031. PMID 99200004"),
    ("p", "Banerjee A°, Natarajan PS. Foundation model for multi-sequence MRI. Nat Biomed Eng 2024;8:455-468. PMID 99200005"),
    ("p", "Natarajan PS, Banerjee A°, Feld J, Lopez C, Tanaka H. Prospective deployment of AI-assisted breast MRI triage. Radiology 2026 (accepted, in press)"),
    ("p", "Natarajan PS. Reconstruction Methods in Quantitative MRI (textbook chapter). In: Feld J, ed. Quantitative MRI. 2nd ed. Cham: Springer; 2023:210-240."),
    ("p", "Software: OpenDCE – open-source DCE-MRI reconstruction toolbox, github.com/example/opendce (2019)"),
    ("p", "Preprint: Natarajan PS, et al. Diffusion models for k-space completion. arXiv 2025 (under review at Medical Image Analysis)"),
    ("h", "C. Research Support"),
    ("p", "R01 CA000001 (Natarajan, PI)  09/01/2021 – 08/31/2026  NIH/NCI  "
          "'AI-guided abbreviated breast MRI for supplemental screening'  Role: PI, 30% effort. Co-I: Tanaka H, Feld J. "
          "Total $3,100,000 (direct $2,000,000)"),
    ("p", "U01 EB000002 (Feld, PI)  04/2020 – 03/2025  NIH/NIBIB  'Multi-site harmonization of quantitative MRI'  Role: Co-I 10%"),
    ("p", "Arizona Cancer Center Pilot (Natarajan PI) 2019-2020  $50,000 direct, 5% effort, 'Breast MRI radiomics pilot'"),
    ("p", "Pending: NSF CAREER-like award? No – American Cancer Society RSG, submitted 04/2026, PI 20%, $792,000 total, 'Equitable AI for dense-breast screening' – pending review"),
    ("p", "Not funded: NIH R21 EB (2025) 'Low-dose contrast MRI with diffusion priors', PI 15%, $410,000 total"),
    ("h", "Service"),
    ("p", "Study section: NIH BMIT-A ad hoc reviewer 2021, 2023; standing member 2024–2028"),
    ("p", "ISMRM Annual Meeting Program Committee 2022-2025"),
    ("p", "Associate Editor, Magnetic Resonance in Medicine, 2019–"),
    ("p", "Dept of Medical Imaging Research Committee 2019–present (chair since 2022)"),
    ("p", "COM-T Research Advisory Council 2021-2024"),
    ("p", "UA Research Computing Governance Committee 2023-"),
    ("p", "Tucson Girls in STEM outreach day, volunteer, 2019, 2022, 2025"),
    ("p", "Stanford Radiology Diversity Committee 2016-2018"),
    ("h", "Talks"),
    ("p", "Invited: 'Foundation models for MRI', ISMRM Annual Meeting, Singapore, May 2024"),
    ("p", "Invited: Seminar, Mayo Clinic Radiology Research, Rochester MN, Oct 2022"),
    ("p", "Submitted oral: 'Federated prostate segmentation', MICCAI 2019, Shenzhen, China, Oct 2019"),
    ("p", "Invited: UNM Biomedical Engineering seminar, Albuquerque NM, Feb 2025"),
    ("p", "Submitted: Prospective AI breast MRI triage, RSNA 2025, Chicago IL, Dec 2025"),
    ("p", "Invited: Stanford AIMI Symposium, Palo Alto CA, Aug 2017"),
    ("h", "Mentoring"),
    ("p", "PhD advisor: Marisol Ruiz (graduated 2022), Arjun Banerjee (2021-present)"),
    ("p", "Course: BME 577 Medical Image Reconstruction (co-instructor, 2020–present)"),
]


def write(name, content):
    d = Document()
    st = d.styles["Normal"]
    st.font.name, st.font.size = "Calibri", Pt(10.5)
    for kind, text in content:
        if kind == "title":
            d.add_heading(text, 0)
        elif kind == "h":
            d.add_heading(text, 2)
        else:
            d.add_paragraph(text)
    path = os.path.join(OUT, name)
    d.save(path)
    print(path)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    write("Rivera_CV_original.docx", RIVERA)
    write("Natarajan_CV_original.docx", NATARAJAN)
