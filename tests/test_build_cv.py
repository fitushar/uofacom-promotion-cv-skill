"""Tests for the CV builder. Standard library only.

    python -m unittest discover -s tests -v
"""
import copy
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
import zipfile
import xml.dom.minidom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, "skill", "uofacom-promotion-cv")
BUILD = os.path.join(SKILL, "scripts", "build_cv.py")
sys.path.insert(0, os.path.join(SKILL, "scripts"))
import build_cv  # noqa: E402

# The official wording, copied from the source documents (see references/guidelines_summary.md).
OFFICIAL_NON_CLINICAL = ("Sections 4 and 5 are true and accurate statements of my activities and accomplishments. "
                         "I understand that misrepresentation in securing tenure and promotion may lead to "
                         "dismissal or suspension under ABOR Policy 6-201 J.")
OFFICIAL_CLINICAL = ("Sections 3 and 4 are true and accurate statements of my activities and accomplishments. "
                     "I understand that misrepresentation in securing promotion and tenure may lead to "
                     "dismissal or suspension under ABOR Policy 6-201 J.")


def load(name):
    with open(os.path.join(ROOT, "examples", "extracted", f"{name}.json"), encoding="utf-8") as f:
        return json.load(f)


def short_title(g):
    return g["title"][:30]


def read(path, mode="r"):
    with open(path, mode, **({} if "b" in mode else {"encoding": "utf-8"})) as f:
        return f.read()


def fmt(name):
    return build_cv.load_format(name)


def docx_text(path):
    with zipfile.ZipFile(path) as z:
        xml_text = z.read("word/document.xml").decode("utf-8")
    paras = re.findall(r"<w:p[ >].*?</w:p>", xml_text, re.S)
    return "\n".join("".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", p)) for p in paras), xml_text


def run_build(cv, outdir, *extra):
    path = os.path.join(outdir, "cv.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(cv, f)
    return subprocess.run([sys.executable, BUILD, path, "--out", outdir, *extra],
                          capture_output=True, text=True, env=dict(os.environ, SOURCE_DATE_EPOCH="1796558400"))


def build(cv, format_name=None):
    b = build_cv.Builder(copy.deepcopy(cv), fmt(format_name or cv["dossier"]["format"]))
    doc, rep = b.build()
    return b, doc, rep


class Dates(unittest.TestCase):
    def test_parse(self):
        p = build_cv.parse_date
        self.assertEqual(p("2021-03").my(), "03/2021")
        self.assertEqual(p("2021").my(), "2021")
        self.assertEqual(p("3/2021").my(), "03/2021")
        self.assertEqual(p("March 2021").my(), "03/2021")
        self.assertEqual(p(2021).my(), "2021")
        self.assertIsNone(p("present"))
        self.assertIsNone(p(None))
        with self.assertRaises(ValueError):
            p("Spring 2020")

    def test_safe_filename_keeps_letters(self):
        self.assertEqual(build_cv.safe("Müller-Ñúñez"), "Muller-Nunez")
        self.assertEqual(build_cv.safe(""), "Candidate")

    def test_plain_number(self):
        self.assertEqual(build_cv.plain_number("$1,100,000 and 10,325 items"), "$1100000 and 10325 items")


class Rules(unittest.TestCase):
    def test_signed_statements_are_verbatim(self):
        nc = fmt("non_clinical")["signed_statement"]["text_by_track"]
        self.assertEqual(nc["career"], OFFICIAL_NON_CLINICAL)
        self.assertEqual(nc["tenure"], OFFICIAL_NON_CLINICAL)
        self.assertEqual(fmt("clinical")["signed_statement"]["text_by_track"]["clinical"], OFFICIAL_CLINICAL)

    def test_time_limits_match_sources(self):
        c, n = fmt("clinical")["time_limit"], fmt("non_clinical")["time_limit"]
        self.assertIsNone(c["max_years"])
        self.assertEqual(set(c["applies_to"]), {"service", "presentations"})
        self.assertEqual(n["max_years"], 10)
        self.assertIn("grants_awarded", n["applies_to"])

    def test_no_unofficial_sections_and_sources_live_domains(self):
        for name in ("clinical", "non_clinical"):
            f = fmt(name)
            keys = [s["key"] for s in f["sections"]]
            self.assertNotIn("other_scholarship", keys)
            self.assertEqual(keys[0], "contact")
            self.assertEqual(keys[-1], "signature")
            for s in f["sources"]:
                self.assertNotIn("facultyaffairs.medicine.arizona.edu", s["url"], "dead link domain")

    def test_skill_md_frontmatter(self):
        text = read(os.path.join(SKILL, "SKILL.md"))
        fm = re.search(r"^---\n(.*?)\n---", text, re.S).group(1)
        desc = re.search(r"^description:\s*(.*)$", fm, re.M).group(1).strip()
        name = re.search(r"^name:\s*(.*)$", fm, re.M).group(1).strip()
        self.assertLessEqual(len(desc), 200)
        self.assertEqual(name, "uofacom-promotion-cv")


class Department(unittest.TestCase):
    def test_former_department_name_is_replaced_and_listed(self):
        cv = load("natarajan")
        b, doc, rep = build(cv)
        dumped = json.dumps(b.cv)
        self.assertNotIn("Department of Medical Imaging", dumped)
        self.assertIn("Department of Radiology and Imaging Sciences", dumped)
        pubs = [p.get("journal") for p in b.cv["publications"]]
        self.assertIn("IEEE Transactions on Medical Imaging", pubs, "journal names are never renamed")
        self.assertIn("Electrical Engineering (Medical Imaging)", dumped, "degree fields are never renamed")
        lines = [m for sec, m in rep.check if sec == "Department name"]
        self.assertEqual(len(lines), 1)
        self.assertIn("Change it back", lines[0])

    def test_no_line_when_name_is_current(self):
        cv = json.loads(json.dumps(load("natarajan")).replace("Department of Medical Imaging",
                                                              "Department of Radiology and Imaging Sciences"))
        b, doc, rep = build(cv)
        self.assertFalse([m for sec, m in rep.check if sec == "Department name"])


    def test_bare_name_in_rank_line_and_name_not_repeated(self):
        cv = load("natarajan")
        cv["candidate"]["current_rank"] = "Assistant Professor, Medical Imaging, Interventional Radiology"
        cv["candidate"]["contact"] = [cv["candidate"]["full_name"]] + cv["candidate"].get("contact", [])
        with tempfile.TemporaryDirectory() as d:
            run_build(cv, d)
            text, _ = docx_text(next(os.path.join(d, f) for f in os.listdir(d) if f.endswith("_NonClinical.docx")))
        self.assertIn("Assistant Professor, Radiology and Imaging Sciences, Interventional Radiology", text)
        self.assertEqual(text.count(cv["candidate"]["full_name"] + "\n"), 1, "name printed once at the top")

    def test_bare_name_in_ua_job_title_and_department_is_renamed(self):
        cv = load("natarajan")
        cv["employment"] = [
            {"start": "2019-07", "title": "Assistant Professor, Medical Imaging, Interventional Radiology",
             "institution": "University of Arizona", "location": "Tucson, Arizona"},
            {"start": "2016-07", "end": "2019-06", "title": "Instructor", "department": "Medical Imaging, Neuroradiology",
             "institution": "University of Arizona"},
            {"start": "2012-07", "end": "2016-06", "title": "Research Fellow, Medical Imaging",
             "institution": "University of Toronto"}]
        b, doc, rep = build(cv)
        jobs = b.cv["employment"]
        self.assertEqual(jobs[0]["title"], "Assistant Professor, Radiology and Imaging Sciences, Interventional Radiology")
        self.assertEqual(jobs[1]["department"], "Radiology and Imaging Sciences, Neuroradiology")
        self.assertEqual(jobs[2]["title"], "Research Fellow, Medical Imaging", "other universities keep their names")
        self.assertTrue(any("employment" in m for sec, m in rep.check if sec == "Department name"))

    def test_near_miss_department_name_is_flagged_not_changed(self):
        cv = load("natarajan")
        cv["candidate"]["contact"] = ["Department of Radiology and Medical Sciences"]
        b, doc, rep = build(cv)
        self.assertIn("Department of Radiology and Medical Sciences", json.dumps(b.cv))
        self.assertTrue(any("is not the department's current name" in m for sec, m in rep.check if sec == "Department name"))


class PolishV147(unittest.TestCase):
    """Real-CV findings, 2026-12-09."""

    def _text(self, doc):
        with tempfile.TemporaryDirectory() as d:
            return docx_text(doc.save(os.path.join(d, "x.docx")))[0]

    def test_job_during_training_with_unknown_pay_is_asked_about(self):
        cv = load("rivera")
        cv["employment"] += [
            {"start": "2006-06", "end": "2006-08", "title": "Summer Laboratory Assistant", "institution": "Example Lab"},
            {"start": "2006-09", "end": "2007-05", "title": "Paid Tutor", "institution": "Example School", "paid": True}]
        b, doc, rep = build(cv)
        msgs = [m for _, m in rep.check if "held during training" in m]
        self.assertEqual(len(msgs), 1)
        self.assertIn("Summer Laboratory Assistant (2006)", msgs[0])
        self.assertNotIn("Paid Tutor", msgs[0])
        self.assertIn("Summer Laboratory Assistant", self._text(doc), "the job stays until someone says it was unpaid")

    def test_faculty_job_after_training_is_not_asked_about(self):
        b, doc, rep = build(load("rivera"))
        self.assertFalse(any("held during training" in m for _, m in rep.check))

    def test_trial_without_effort_is_a_check_not_a_must_fix(self):
        cv = load("rivera")
        cv["grants"].append({"status": "awarded", "clinical_trial": True, "identifier": "NCT09999998",
                             "title": "Device registry trial", "agency": "Example Device Company",
                             "role": "Site Principal Investigator", "co_pis": "none", "start": "2022-01", "end": "2025-12"})
        b, doc, rep = build(cv)
        self.assertFalse(any("Device registry" in m for _, m in rep.must))
        self.assertTrue(any("no effort stated" in m and "Device registry" in m for _, m in rep.check))
        trial = self._text(doc).split("NCT09999998")[1].split("\n\n")[0]
        self.assertNotIn("MISSING: % effort", trial)

    def test_trial_still_needs_role_and_dates(self):
        cv = load("rivera")
        cv["grants"].append({"status": "awarded", "clinical_trial": True, "identifier": "NCT09999997",
                             "title": "Registry two", "agency": "Example Device Company", "co_pis": "none"})
        b, doc, rep = build(cv)
        self.assertTrue(any("Registry two" in m and "role" in m and "start" in m for _, m in rep.must))

    def test_talks_without_scope_are_grouped_by_meeting(self):
        cv = load("rivera")
        for i in range(3):
            cv["presentations"].append({"type": "submitted", "date": f"2024-0{i + 3}", "title": f"Scope test talk {i}",
                                        "meeting": "Example Society Annual Meeting", "location": "Denver, Colorado"})
        b, doc, rep = build(cv)
        msgs = [m for _, m in rep.check if "no regional, national or international scope" in m]
        self.assertEqual(len(msgs), 1)
        self.assertIn("Example Society Annual Meeting (3)", msgs[0])
        cv["presentations"] = cv["presentations"][:-2]
        b, doc, rep = build(cv)
        self.assertTrue(any("1 talk has no regional" in m and "so it is under" in m for _, m in rep.check))


class CouncilFixes150(unittest.TestCase):
    """Council review 2026-12-09, P0 items."""

    def _text(self, doc):
        with tempfile.TemporaryDirectory() as d:
            return docx_text(doc.save(os.path.join(d, "x.docx")))[0]

    def test_status_synonyms_are_not_dropped(self):
        cv = load("rivera")
        cv["publications"].append({"category": "journal_article", "status": "In Press", "authors": ["Rivera J"],
                                   "title": "A paper that is in press", "journal": "Radiology", "year": 2026})
        cv["grants"].append({"status": "active", "category": "federal", "title": "An active grant", "agency": "NIH",
                             "role": "Principal Investigator", "start": "2024-01", "end": "2028-12",
                             "total_amount": 100000})
        b, doc, rep = build(cv)
        text = self._text(doc)
        self.assertIn("A paper that is in press", text)
        self.assertIn("An active grant", text)

    def test_unknown_status_is_shown_and_must_fix(self):
        cv = load("rivera")
        cv["publications"].append({"category": "journal_article", "status": "zzz", "authors": ["Rivera J"],
                                   "title": "Odd status paper", "journal": "Radiology", "year": 2026})
        cv["grants"].append({"status": "zzz", "category": "federal", "title": "Odd status grant", "agency": "NIH",
                             "role": "Principal Investigator", "start": "2024-01", "end": "2028-12",
                             "total_amount": 1})
        b, doc, rep = build(cv)
        text = self._text(doc)
        self.assertIn("Odd status paper", text)
        self.assertIn("Odd status grant", text)
        must = " ".join(m for _, m in rep.must)
        self.assertIn("Odd status paper", must)
        self.assertIn("Odd status grant", must)

    def test_every_item_is_accounted_for_in_examples(self):
        for name in ("rivera", "natarajan"):
            b, doc, rep = build(load(name))
            self.assertFalse(any("could not be placed" in m
                                 for _, m in rep.must), name)

    def test_control_characters_do_not_break_the_docx(self):
        cv = load("rivera")
        cv["publications"][0]["title"] += "\x0b with a vertical tab\x01"
        with tempfile.TemporaryDirectory() as d:
            r = run_build(cv, d)
            self.assertEqual(r.returncode, 0, r.stderr)
            for f in os.listdir(d):
                if f.endswith(".docx"):
                    with zipfile.ZipFile(os.path.join(d, f)) as z:
                        xml.dom.minidom.parseString(z.read("word/document.xml"))

    def test_old_job_without_end_is_not_present(self):
        cv = load("rivera")
        cv["employment"][0]["end"] = None
        b, doc, rep = build(cv)
        text = self._text(doc)
        self.assertIn("MISSING: end", text)
        self.assertTrue(any("End date missing" in m for _, m in rep.must))
        self.assertRegex(text, r"2020\s*[–-]\s*present", "the current job still reads present")

    def test_old_education_without_end_is_flagged(self):
        cv = load("rivera")
        cv["education"].append({"start": "2008-07", "end": None, "degree": "Residency", "field": "Radiology",
                                "institution": "Example Hospital", "location": "Houston, Texas"})
        b, doc, rep = build(cv)
        self.assertNotRegex(self._text(doc), r"2008\s*[–-]\s*present")
        self.assertTrue(any("Residency" in m or "end" in m.lower() for _, m in rep.must))

    def test_end_present_word_is_ongoing(self):
        cv = load("rivera")
        cv["employment"][1]["end"] = "present"
        b, doc, rep = build(cv)
        self.assertRegex(self._text(doc), r"2020\s*[–-]\s*present")
        self.assertFalse(any("End date missing" in m for _, m in rep.must))

    def test_et_al_is_flagged_not_printed_as_author(self):
        cv = load("rivera")
        cv["publications"].append({"category": "journal_article", "status": "published",
                                   "authors": ["Rivera J", "Martinez D", "et al."],
                                   "title": "Paper with truncated authors", "journal": "Radiology", "year": 2024})
        b, doc, rep = build(cv)
        text = self._text(doc)
        self.assertNotIn("al, et", text)
        self.assertIn("MISSING: all authors", text)
        self.assertTrue(any("Paper with truncated authors" in m for _, m in rep.must))

    def test_author_string_is_split(self):
        cv = load("rivera")
        cv["publications"].append({"category": "journal_article", "status": "published",
                                   "authors": "Rivera J, Martinez D, Hughes P",
                                   "title": "Paper with string authors", "journal": "Radiology", "year": 2024})
        b, doc, rep = build(cv)
        self.assertIn("Rivera J, Martinez D, Hughes P", self._text(doc))

    def test_presentation_coauthors_are_collaborators(self):
        cv = load("rivera")
        cv["presentations"].append({"type": "abstract", "scope": "national", "date": "2025-05",
                                    "authors": ["Rivera J", "Zylberstein Q"], "title": "Abstract talk",
                                    "meeting": "Some Meeting", "location": "Denver, Colorado"})
        b, doc, rep = build(cv)
        self.assertIn("Zylberstein", self._text(doc))

    def test_null_section_is_empty_list(self):
        cv = load("rivera")
        cv["media"] = None
        b, doc, rep = build(cv)
        self.assertFalse(any("should be a list" in m for _, m in rep.must))

    def test_department_rename_home_vs_elsewhere(self):
        cv = load("rivera")
        cv["employment"].append({"start": "2010-07", "end": "2014-07", "title": "Fellow",
                                 "department": "Department of Medical Imaging",
                                 "institution": "Banner University Medical Center", "location": "Tucson, Arizona"})
        cv["employment"].append({"start": "2009-07", "end": "2010-06", "title": "Visiting Fellow",
                                 "department": "Department of Medical Imaging",
                                 "institution": "Example University Hospital", "location": "Boston, Massachusetts"})
        b, doc, rep = build(cv)
        text = self._text(doc)
        self.assertRegex(text, r"Fellow, Department of Radiology and Imaging Sciences, Banner")
        self.assertRegex(text, r"Visiting Fellow, Department of Medical Imaging, Example University Hospital")

    def test_numeric_fields_become_text(self):
        cv = load("rivera")
        cv["publications"][0]["volume"] = 38
        cv["publications"][0]["pmid"] = 99100005
        b, doc, rep = build(cv)
        self.assertIn("38", self._text(doc))


class PersonalHeading(unittest.TestCase):
    def test_biographical_section_is_not_a_completeness_shortfall(self):
        cv = load("rivera")
        inv = cv.get("source_inventory") or []
        cv["source_inventory"] = inv + [{"heading": "BIOGRAPHICAL DATA:", "entries": 5},
                                        {"heading": "Awards and Honors Extra", "entries": 3}]
        b, doc, rep = build(cv)
        msgs = " ".join(m for _, m in rep.must)
        self.assertNotIn("BIOGRAPHICAL DATA", msgs)
        self.assertIn("Awards and Honors Extra section has 3 entries", msgs)


class OfficeRules(unittest.TestCase):
    """Promotions office answers, 2026-12-09."""

    def _text(self, doc):
        with tempfile.TemporaryDirectory() as d:
            return docx_text(doc.save(os.path.join(d, "x.docx")))[0]

    def test_clinical_trials_get_their_own_heading_and_no_amount_demand(self):
        cv = load("rivera")
        cv["grants"].append({"status": "awarded", "clinical_trial": True, "identifier": "NCT09999999",
                             "title": "Thrombectomy imaging selection trial", "agency": "Example Device Company",
                             "role": "Site Principal Investigator", "percent_effort": 5, "co_pis": "none",
                             "start": "2022-01", "end": "2025-12"})
        b, doc, rep = build(cv)
        text = self._text(doc)
        self.assertRegex(text, r"Clinical Trials\n[^\n]*NCT09999999")
        self.assertNotIn("Total award: [MISSING", text.split("Clinical Trials")[1].split("Pending Grants")[0])
        self.assertFalse(any("Thrombectomy" in m for _, m in rep.must), "no must-fix for a trial without a budget")
        self.assertTrue(any("Clinical trial with no budget stated" in m for _, m in rep.check))

    def test_unpaid_job_before_rank_is_left_off_and_listed_paid_job_stays(self):
        cv = load("rivera")
        cv["employment"] += [
            {"start": "2005-06", "end": "2006-08", "title": "Volunteer Research Assistant", "institution": "Example Lab", "paid": False},
            {"start": "2006-09", "end": "2007-05", "title": "Paid Research Assistant", "institution": "Example Lab"}]
        b, doc, rep = build(cv)
        text = self._text(doc)
        self.assertNotIn("Volunteer Research Assistant", text)
        self.assertIn("Paid Research Assistant", text)
        self.assertTrue(any("Volunteer Research Assistant" in l and "unpaid" in l for _, l in rep.excluded))

    def test_case_reports_heading_only_when_switched_on(self):
        cv = load("rivera")
        art = next(p for p in cv["publications"] if p.get("category") == "journal_article")
        art["case_report"] = True
        self.assertNotIn("Case Reports", self._text(build(cv)[1]))
        f = fmt("clinical"); f["case_reports_subsection"] = True
        b = build_cv.Builder(copy.deepcopy(cv), f)
        doc, rep = b.build()
        self.assertIn("Case Reports", self._text(doc))


class PresentationText(unittest.TestCase):
    def test_title_gets_one_period(self):
        with tempfile.TemporaryDirectory() as d:
            cv = load("rivera")
            for pr in cv["presentations"][:2]:
                pr["title"] = pr["title"].rstrip(".") + "."
            run_build(cv, d)
            text, _ = docx_text(next(os.path.join(d, f) for f in os.listdir(d) if f.endswith("_Clinical.docx")))
            self.assertNotIn(".”.", text)
            self.assertNotRegex(text, r"[^.?!]” [A-Z]")


class Examples(unittest.TestCase):
    def test_rivera_clinical(self):
        b, doc, rep = build(load("rivera"))
        with tempfile.TemporaryDirectory() as d:
            path = doc.save(os.path.join(d, "x.docx"))
            text, xml_text = docx_text(path)
        self.assertIn(OFFICIAL_CLINICAL, text)
        self.assertIn("Stroke imaging update", text)          # 10/2021 talk is in rank (since 07/2020)
        self.assertIn("Gadolinium dose reduction", text)      # grants are not time limited for clinical
        self.assertNotIn("Residency Selection Committee", text)  # 2015-2019, before current rank
        self.assertEqual(len(rep.excluded), 2)
        self.assertIn('<w:b/></w:rPr><w:t xml:space="preserve">Rivera JA</w:t>', xml_text)
        self.assertNotIn("Other Scholarship", text)

    def test_missing_pmid_is_neither_marked_nor_flagged(self):
        cv = load("rivera")
        arts = [p for p in cv["publications"] if p.get("category") == "journal_article" and p.get("pmid")]
        self.assertTrue(arts)
        for p in arts:
            p.pop("pmid")
        b, doc, rep = build(cv)
        with tempfile.TemporaryDirectory() as d:
            text, _ = docx_text(doc.save(os.path.join(d, "x.docx")))
        self.assertNotIn("PMID not provided", text)
        self.assertFalse(any("PMID" in m for _, m in rep.check + rep.must))

    def test_natarajan_non_clinical(self):
        b, doc, rep = build(load("natarajan"))
        with tempfile.TemporaryDirectory() as d:
            text, xml_text = docx_text(doc.save(os.path.join(d, "x.docx")))
        self.assertIn(OFFICIAL_NON_CLINICAL, text)
        self.assertIn("OpenDCE", text)
        self.assertFalse(any("Other Scholarship" in m for _, m in rep.must))

    def test_docx_parts_are_well_formed(self):
        with tempfile.TemporaryDirectory() as d:
            r = run_build(load("natarajan"), d)
            self.assertEqual(r.returncode, 0, r.stderr)
            path = [os.path.join(d, f) for f in os.listdir(d) if f.endswith(".docx")][0]
            with zipfile.ZipFile(path) as z:
                for name in z.namelist():
                    xml.dom.minidom.parseString(z.read(name))
                self.assertNotIn(b"updateFields", z.read("word/settings.xml"))

    def test_reproducible_with_source_date_epoch(self):
        outs = []
        for _ in range(2):
            with tempfile.TemporaryDirectory() as d:
                self.assertEqual(run_build(load("rivera"), d).returncode, 0)
                files = sorted(os.listdir(d))
                outs.append({f: read(os.path.join(d, f), "rb") for f in files if f != "cv.json"})
        self.assertEqual(outs[0], outs[1])


class BadInput(unittest.TestCase):
    def test_wrong_types_do_not_crash(self):
        cv = load("rivera")
        cv["publications"] = "oops"
        cv["honors"] = [1, {"date": "2020", "title": "Award"}]
        b, doc, rep = build(cv)
        msgs = " ".join(m for _, m in rep.must)
        self.assertIn("'publications' should be a list", msgs)
        self.assertIn("not objects", msgs)

    def test_end_before_start_and_future(self):
        cv = load("rivera")
        cv["service"].append({"category": "other", "start": "2025", "end": "2021", "role": "Member", "body": "Board X"})
        cv["honors"].append({"date": "2099", "title": "Future Award"})
        b, doc, rep = build(cv)
        self.assertTrue(any("before start date" in m for _, m in rep.must))
        self.assertTrue(any("after the submission month" in m for _, m in rep.check))

    def test_presentation_without_type_is_flagged(self):
        cv = load("rivera")
        cv["presentations"].append({"scope": "national", "date": "2024-04", "title": "Untyped talk",
                                    "meeting": "Some Meeting", "location": "Denver, Colorado"})
        b, doc, rep = build(cv)
        self.assertTrue(any("does not say invited or submitted" in m and "Untyped talk" in m for _, m in rep.check))
        self.assertFalse(any("invited or submitted" in m.lower() for _, m in rep.must), "a missing type is not a must fix")

    def test_year_range_in_single_date_field(self):
        cv = load("rivera")
        cv["honors"].append({"date": "2020-2021", "title": "Chief Resident"})
        cv["media"] = [{"date": "2019 – present", "text": "Podcast host"}]
        b, doc, rep = build(cv)
        self.assertFalse([m for _, m in rep.must if "unrecognised date" in m])
        with tempfile.TemporaryDirectory() as d:
            run_build(cv, d)
            text, _ = docx_text(next(os.path.join(d, f) for f in os.listdir(d) if f.endswith("_Clinical.docx")))
        self.assertIn("2020 – 2021", text)

    def test_certification_number_shown(self):
        cv = load("rivera")
        cv["certifications"][0]["number"] = "75571"
        with tempfile.TemporaryDirectory() as d:
            run_build(cv, d)
            text, _ = docx_text(next(os.path.join(d, f) for f in os.listdir(d) if f.endswith("_Clinical.docx")))
        self.assertIn(", #75571", text)

    def test_same_start_and_end_shown_once(self):
        cv = load("rivera")
        cv["employment"].append({"title": "Laboratory Assistant", "institution": "Example Institute",
                                 "start": "2009", "end": "2009"})
        with tempfile.TemporaryDirectory() as d:
            run_build(cv, d)
            text, _ = docx_text(next(os.path.join(d, f) for f in os.listdir(d) if f.endswith("_Clinical.docx")))
        self.assertNotIn("2009 – 2009", text)
        self.assertIn("2009", text)

    def test_missing_dates_are_highlighted(self):
        b, doc, rep = build(load("rivera"))
        body = "".join(doc.body)
        self.assertIn('<w:highlight w:val="yellow"/></w:rPr><w:t xml:space="preserve">[?]</w:t>', body)
        self.assertIn("[MISSING: date]", body)

    def test_missing_submission_date_is_reported(self):
        cv = load("rivera")
        cv["dossier"].pop("submission_date")
        b, doc, rep = build(cv)
        self.assertTrue(any("submission month not given" in m.lower() for _, m in rep.must))

    def test_legacy_other_scholarship_not_dropped_silently(self):
        cv = load("rivera")
        cv["other_scholarship"] = [{"date": "2020", "text": "Legacy software item"}]
        b, doc, rep = build(cv)
        self.assertTrue(any("Legacy software item" in m for _, m in rep.must))

    def test_empty_collaborators_need_confirmation(self):
        cv = {"dossier": {"format": "non_clinical", "submission_date": "2027-02"},
              "candidate": {"full_name": "A B", "current_rank_start": "2020-01", "track": "tenure"}}
        b, doc, rep = build(cv)
        body = "".join(doc.body)
        self.assertNotIn("no collaborators in the 60 months", body)   # no statement of fact without confirmation
        self.assertTrue(any("No collaborators were found" in m for _, m in rep.must))
        cv["dossier"]["collaborators_confirmed_none"] = True
        b, doc, rep = build(cv)
        self.assertIn("no collaborators in the 60 months", "".join(doc.body))
        self.assertFalse(any("No collaborators were found" in m for _, m in rep.must))

    def test_empty_co_pi_list_is_a_gap_not_none(self):
        cv = load("rivera")
        g = cv["grants"][0]
        for value, gap in (([], True), (None, True), ("none", False), (["None"], False), (["Lee K"], False)):
            g["co_pis"] = value
            b, doc, rep = build(cv)
            flagged = any("Co-PIs not stated" in m and short_title(g) in m for _, m in rep.must)
            self.assertEqual(flagged, gap, f"co_pis={value!r}")

    def test_inventory_shortfall_is_reported_by_heading(self):
        cv = load("rivera")
        for it in cv["service"]:
            it["source_heading"] = "ZZ Committees and Service"
        n = len(cv["service"])
        cv["source_inventory"] = [{"heading": "ZZ Committees and Service", "entries": n + 2}]
        b, doc, rep = build(cv)
        self.assertTrue(any("has %d entries; %d were placed. Look for 2 missed items" % (n + 2, n) in m
                            for _, m in rep.must))
        self.assertNotIn("ZZ Committees", "".join(doc.body))   # the new fields never reach the CV
        # the two talks that sat under that heading are found and placed: the shortfall goes away
        for p in cv["presentations"][:2]:
            p["source_heading"] = "ZZ committees AND service"
        b, doc, rep = build(cv)
        self.assertFalse(any(sec == "Completeness" for sec, _ in rep.must))
        # an entry deliberately left out counts when it is flagged as not placed
        cv["source_inventory"][0]["entries"] = n + 3
        cv["flags"].append({"section": "Service", "item": "duplicate", "issue": "listed twice",
                            "source_heading": "ZZ Committees and Service", "not_placed": True})
        b, doc, rep = build(cv)
        self.assertFalse(any(sec == "Completeness" for sec, _ in rep.must))

    def test_inventory_totals_when_items_have_no_heading(self):
        cv = load("rivera")
        for k in list(build_cv.Builder.INVENTORY_KEYS) + ["flags"]:
            for it in cv.get(k) or []:
                it.pop("source_heading", None)
                it.pop("not_placed", None)
        total = sum(len(cv.get(k) or []) for k in build_cv.Builder.INVENTORY_KEYS)
        cv["source_inventory"] = [{"heading": "Everything", "entries": total + 1}]
        b, doc, rep = build(cv)
        self.assertTrue(any("Look for 1 missed items" in m for sec, m in rep.must if sec == "Completeness"))

    def test_missing_inventory_is_a_note_for_the_ai_only(self):
        cv = load("rivera")
        cv.pop("source_inventory", None)
        b, doc, rep = build(cv)
        self.assertFalse(any(sec == "Completeness" for sec, _ in rep.must))
        self.assertTrue(b.warnings)
        with tempfile.TemporaryDirectory() as d:
            r = run_build(cv, d)
            self.assertIn("Note for you (not for the user)", r.stdout)
            report = read(os.path.join(d, [f for f in os.listdir(d) if f.endswith(".md")][0]))
            self.assertNotIn("source_inventory", report)

    def test_collaborators_without_first_name_or_institution_are_must_fix(self):
        cv = {"dossier": {"format": "non_clinical", "submission_date": "2027-02"},
              "candidate": {"full_name": "A B", "current_rank_start": "2020-01", "track": "tenure"},
              "collaborators": [{"last": "Lee", "first": "K", "institution": "University of Utah", "type": "Co-author"},
                                {"last": "Ortiz", "first": "Maria", "type": "Co-author"},
                                {"last": "Chen", "first": "Wei", "institution": "Duke University", "type": "Co-author"}]}
        b, doc, rep = build(cv)
        hits = [m for sec, m in rep.must if sec == "Collaborators"]
        self.assertEqual(len(hits), 1)
        self.assertIn("2 collaborators need a first name or an institution", hits[0])
        self.assertNotIn("Chen", hits[0])

    def test_report_also_written_as_word(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(run_build(load("rivera"), d).returncode, 0)
            rep = [f for f in os.listdir(d) if f.endswith("_CV_review_report.docx")]
            self.assertEqual(len(rep), 1)
            with zipfile.ZipFile(os.path.join(d, rep[0])) as z:
                body = z.read("word/document.xml").decode("utf-8")
            self.assertIsNotNone(xml.dom.minidom.parseString(body))
            self.assertIn("Must fix before submission", body)

    def test_cli_messages_not_tracebacks(self):
        with tempfile.TemporaryDirectory() as d:
            bad = os.path.join(d, "bad.json")
            with open(bad, "w") as f:
                f.write("{not json")
            r = subprocess.run([sys.executable, BUILD, bad, "--out", d], capture_output=True, text=True)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("not valid JSON", r.stderr)
            self.assertNotIn("Traceback", r.stderr)
            r = subprocess.run([sys.executable, BUILD, os.path.join(d, "nope.json"), "--out", d],
                               capture_output=True, text=True)
            self.assertIn("File not found", r.stderr)

    def test_unicode_name_file(self):
        cv = load("rivera")
        cv["candidate"]["full_name"] = "Ana Müller-Ñúñez, MD"
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(run_build(cv, d).returncode, 0)
            self.assertIn("Muller-Nunez_COM-Tucson_CV_Clinical.docx", os.listdir(d))


class Packaging(unittest.TestCase):
    def test_skill_zip_layout(self):
        path = os.path.join(ROOT, "dist", "uofacom-promotion-cv.zip")
        with zipfile.ZipFile(path) as z:
            names = z.namelist()
            self.assertTrue(all(n.startswith("uofacom-promotion-cv/") for n in names))
            self.assertIn("uofacom-promotion-cv/SKILL.md", names)
            for n in names:
                with open(os.path.join(SKILL, n.split("/", 1)[1]), "rb") as f:
                    self.assertEqual(z.read(n), f.read(), f"{n} is stale; run tools/package_skill.py")


if __name__ == "__main__":
    unittest.main()
