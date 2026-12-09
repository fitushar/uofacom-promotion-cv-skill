"""Tests for the citation check (matching rules and the checklist section). No network.

    python -m unittest discover -s tests -v
All records below are fictional (PMIDs 99xxxxxx, DOIs 10.0000/...).
"""
import copy
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "skill", "uofacom-promotion-cv", "scripts")
sys.path.insert(0, SCRIPTS)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_citations as cc  # noqa: E402
from test_build_cv import load, run_build, docx_text, read  # noqa: E402

VARIANTS = ["Rivera JA", "Rivera J", "Jordan A. Rivera, MD"]
TITLE = "Automated triage of non-contrast head CT for intracranial hemorrhage: a prospective multicenter evaluation"


def item(**kw):
    base = {"category": "journal_article", "status": "published", "authors": ["Rivera JA", "Okafor N"],
            "title": TITLE, "journal": "Radiology", "year": 2025, "volume": "314", "issue": "2", "pages": "e241122"}
    base.update(kw)
    return base


def rec(**kw):
    base = {"source": "PubMed", "url": "https://pubmed.ncbi.nlm.nih.gov/99100001/", "type": "Journal Article",
            "title": TITLE + ".", "authors": ["Rivera JA", "Okafor N"], "journal": "Radiology", "year": 2025,
            "volume": "314", "issue": "2", "pages": "e241122", "doi": "10.0000/ex.radiol.2025.1", "pmid": "99100001"}
    base.update(kw)
    return base


def clean(name):
    """An example CV with every check block removed, so a test controls them."""
    cv = load(name)
    for sec in ("publications", "presentations"):
        for x in cv.get(sec, []):
            x.pop("check", None)
    return cv


def decide(it, r, searched=("PubMed",), kind=None):
    it = dict(it, check={"searched": list(searched), "record": r} if r is not None else {"searched": list(searched)})
    return cc.decide(it, kind or it.get("category", "journal_article"), VARIANTS)


class Matching(unittest.TestCase):
    def test_exact_match_adds_ids_only(self):
        r = decide(item(), rec())
        self.assertEqual(r["status"], "corrected")
        self.assertEqual({c[0] for c in r["changes"]}, {"doi", "pmid"})

    def test_nothing_to_change(self):
        r = decide(item(doi="https://doi.org/10.0000/EX.RADIOL.2025.1", pmid="PMID: 99100001"), rec())
        self.assertEqual(r["status"], "matched", r)
        self.assertEqual(r["changes"], [])

    def test_wrong_volume_pages_corrected(self):
        r = decide(item(volume="341", pages="e24112"), rec())
        self.assertEqual(r["status"], "corrected")
        self.assertEqual(r["new"]["volume"], "314")
        self.assertEqual(r["new"]["pages"], "e241122")

    def test_online_year_matches_and_print_year_is_cited(self):
        # online first in 2025, print issue in 2027: the CV's 2025 matches, the citation uses 2027
        r = decide(item(year=2025), rec(year=2027, other_year=2025))
        self.assertEqual(r["status"], "corrected", r)
        self.assertEqual(r["new"]["year"], 2027)
        self.assertTrue(any("online date" in n for n in r["notes"]))

    def test_later_online_year_kept(self):
        # December issue put online in January: PubMed cites the later date, so the CV's year stays
        r = decide(item(year=2024), rec(year=2024, other_year=2023))
        self.assertNotIn("year", {c[0] for c in r["changes"]})

    def test_found_by_author_journal_year_is_only_to_confirm(self):
        other = "A completely different published title about ablation outcomes"
        plain = decide(item(), rec(title=other))
        self.assertEqual(plain["status"], "not_found")
        r = decide(item(), rec(title=other, matched_by="first author, journal, year"))
        self.assertEqual(r["status"], "possible")
        self.assertEqual(r["changes"], [])
        self.assertTrue(any("earlier title" in n for n in r["notes"]))
        r2 = decide(item(), rec(title=other, matched_by="first author, journal, year", year=2019))
        self.assertEqual(r2["status"], "not_found", "any problem besides the title keeps it out")

    def test_similar_title_by_other_authors_in_another_year_is_not_offered(self):
        near = TITLE.replace("a", "e", 1)
        r = decide(item(), rec(title=near, authors=["Smith AB", "Jones C"], year=1980))
        self.assertEqual(r["status"], "not_found")
        r2 = decide(item(), rec(title=near, authors=["Smith AB", "Jones C"]))
        self.assertEqual(r2["status"], "not_found", "first author differs and candidate missing")
        r3 = decide(item(), rec(title=near, authors=["Rivera JA", "Okafor N"], year=1980))
        self.assertEqual(r3["status"], "possible", "candidate named: a person decides")

    def test_journal_abstract_number_is_not_part_of_the_title(self):
        self.assertTrue(cc.same_title("Sequelae of Splenic Embolization by Age",
                                      "Abstract No. 124 Sequelae of Splenic Embolization by Age"))
        self.assertTrue(cc.same_title("Thermal ablation", "Poster No. 12 Thermal ablation"))
        self.assertFalse(cc.same_title("Abstract reasoning in radiology", "Reasoning in radiology"))

    def test_two_years(self):
        self.assertEqual(cc.two_years("2023 Dec", "2024 Jan 24"), (2024, 2023))
        self.assertEqual(cc.two_years("2023 Feb 26", "2023 Feb 26"), (2023, None))
        self.assertEqual(cc.two_years(None, ""), (None, None))

    def test_trademark_sign_removed_from_journal(self):
        self.assertEqual(cc.nice_journal("American Journal of Hospice and Palliative Medicine®"),
                         "American Journal of Hospice and Palliative Medicine")

    def test_abbreviated_page_range_is_not_a_change(self):
        r = decide(item(pages="780-787", doi="10.0000/ex.radiol.2025.1", pmid="99100001"), rec(pages="780-7"))
        self.assertEqual(r["status"], "matched", r["changes"])

    def test_et_al_expanded_and_candidate_variant_added(self):
        authors = ["Rivera J", "Okafor N", "Lindqvist E", "Patel R"]
        r = decide(item(authors=["Rivera J", "Okafor N"]), rec(authors=["Rivera JA"] + authors[1:]))
        self.assertEqual(r["status"], "corrected")
        self.assertEqual(r["new"]["authors"], ["Rivera JA", "Okafor N", "Lindqvist E", "Patel R"])
        self.assertIn("Rivera JA", r["extra_variants"])

    def test_crossref_names_become_nlm(self):
        r = decide(item(), rec(source="Crossref", url="https://doi.org/10.0000/ex.radiol.2025.1",
                               authors=[{"given": "Jordan A.", "family": "Rivera"}, {"given": "Ngozi", "family": "Okafor"}]))
        self.assertNotIn("authors", r["new"])  # same people, same NLM form: no change

    def test_record_with_fewer_authors_keeps_cv_list(self):
        r = decide(item(authors=["Rivera JA", "Okafor N", "Lindqvist E"]), rec(authors=["Rivera JA", "Okafor N"]))
        self.assertNotIn("authors", r["new"])
        self.assertTrue(any("authors" in n for n in r["notes"]))

    def test_online_first_year_corrected(self):
        r = decide(item(year=2024), rec(year=2025))
        self.assertEqual(r["status"], "corrected")
        self.assertEqual(r["new"]["year"], 2025)

    def test_year_far_off_is_only_possible(self):
        r = decide(item(year=2021), rec(year=2025))
        self.assertEqual(r["status"], "possible")
        self.assertEqual(r["new"], {})

    def test_preprint_never_replaces_article(self):
        r = decide(item(), rec(source="Crossref", type="preprint", journal="medRxiv", doi="10.1101/2024.01.01.24300001",
                               url="https://doi.org/10.1101/2024.01.01.24300001", pmid=""))
        self.assertEqual(r["status"], "possible")
        self.assertEqual(r["new"], {})

    def test_meeting_abstract_is_not_the_paper(self):
        r = decide(item(), rec(type="Meeting Abstract", journal="Radiology", pages="S112"))
        self.assertEqual(r["status"], "possible")

    def test_erratum_is_ignored(self):
        r = decide(item(), rec(title="Erratum: " + TITLE, type="Published Erratum"))
        self.assertEqual(r["status"], "not_found")
        self.assertEqual(r["new"], {})

    def test_near_miss_title_is_possible_and_different_title_not_found(self):
        r = decide(item(), rec(title=TITLE.replace("prospective", "retrospective")))
        self.assertEqual(r["status"], "possible")
        r = decide(item(), rec(title="Deep learning detection of large vessel occlusion on CTA"))
        self.assertEqual(r["status"], "not_found")

    def test_candidate_missing_from_record(self):
        r = decide(item(), rec(authors=["Rivers JA", "Okafor N"]))
        self.assertEqual(r["status"], "possible")

    def test_first_author_mismatch(self):
        r = decide(item(), rec(authors=["Okafor N", "Rivera JA"]))
        self.assertEqual(r["status"], "possible")

    def test_finder_source_is_unconfirmed(self):
        r = decide(item(volume="341"), rec(source="Google Scholar", url="https://scholar.google.com/x"))
        self.assertEqual(r["status"], "unconfirmed")
        self.assertEqual(r["new"], {})

    def test_record_without_link_is_unconfirmed(self):
        r = decide(item(volume="341"), rec(url="", doi="", pmid=""))
        self.assertEqual(r["status"], "unconfirmed")

    def test_journal_full_name_from_pubmed(self):
        r = decide(item(journal="AJNR Am J Neuroradiol"), rec(journal="AJNR. American journal of neuroradiology"))
        self.assertEqual(r["new"]["journal"], "American Journal of Neuroradiology")

    def test_not_found_and_not_checked(self):
        self.assertEqual(decide(item(), None)["status"], "not_found")
        self.assertEqual(cc.decide(item(), "journal_article", VARIANTS)["status"], "not_checked")

    def test_presentation_abstract(self):
        p = {"type": "abstract", "scope": "national", "date": "2023-11", "title": "Low-dose CT protocol audit",
             "meeting": "RSNA", "location": "Chicago, Illinois"}
        r = cc.decide(dict(p, check={"searched": ["web search"], "record": {
            "source": "meeting website", "url": "https://example.org/abstracts/123", "type": "meeting abstract",
            "title": "Low-dose CT protocol audit", "meeting": "Radiological Society of North America Annual Meeting",
            "date": "2023-11", "doi": "10.0000/rsna.2023.123"}}), "presentation", VARIANTS)
        self.assertEqual(r["status"], "corrected")
        self.assertEqual(r["new"]["meeting"], "Radiological Society of North America Annual Meeting")
        self.assertEqual(r["new"]["doi"], "10.0000/rsna.2023.123")

    def test_lookup_includes_published_talks_whatever_their_type(self):
        cv = {"publications": [{"title": "Paper", "category": "journal_article"},
                               {"title": "Under review", "status": "submitted"}],
              "presentations": [
                  {"type": "submitted", "title": "Oral abstract", "authors": ["Rivera JA"]},
                  {"type": "submitted", "title": "Talk in a supplement", "published_in": "Radiology 2023;309(S1)"},
                  {"title": "Poster with a DOI", "doi": "10.0000/x"},
                  {"type": "abstract", "title": "Abstract without authors"},
                  {"type": "submitted", "title": "Plain talk"},
                  {"type": "invited", "title": "Invited talk", "authors": ["Rivera JA"]}]}
        titles = [(it["title"], kind) for it, kind in cc.lookup_targets(cv)]
        self.assertEqual(titles, [("Paper", "journal_article"), ("Oral abstract", "presentation"),
                                  ("Talk in a supplement", "presentation"), ("Poster with a DOI", "presentation"),
                                  ("Abstract without authors", "presentation")])

    def test_names(self):
        self.assertEqual(cc.to_nlm("Jordan A. Rivera"), "Rivera JA")
        self.assertEqual(cc.to_nlm("Rivera, Jordan A."), "Rivera JA")
        self.assertEqual(cc.to_nlm("JA Rivera"), "Rivera JA")
        self.assertEqual(cc.to_nlm("Ludwig van Beethoven"), "van Beethoven L")
        self.assertEqual(cc.to_nlm({"family": "García-López", "given": "María José"}), "García-López MJ")
        self.assertEqual(cc.surname("Jordan A. Rivera, MD"), "rivera")


class Build(unittest.TestCase):
    def test_corrections_reach_cv_and_checklist(self):
        cv = clean("rivera")
        pubs = cv["publications"]
        target = next(p for p in pubs if p.get("category") == "journal_article" and p.get("pmid"))
        right = copy.deepcopy(target)
        target["pages"] = "1-2"
        target["authors"] = target["authors"][:1]
        r = {"source": "PubMed", "url": f"https://pubmed.ncbi.nlm.nih.gov/{right['pmid']}/", "type": "Journal Article",
             "title": right["title"], "authors": right["authors"], "journal": right["journal"], "year": right["year"],
             "volume": right.get("volume", ""), "issue": right.get("issue", ""), "pages": right["pages"],
             "pmid": right["pmid"], "doi": right.get("doi", "")}
        target["check"] = {"searched": ["PubMed"], "record": r}
        other = next(p for p in pubs if p is not target and p.get("category") == "journal_article")
        other["check"] = {"searched": ["PubMed", "Crossref"]}
        with tempfile.TemporaryDirectory() as d:
            res = run_build(cv, d)
            self.assertEqual(res.returncode, 0, res.stderr)
            text, _ = docx_text(os.path.join(d, "Rivera_COM-Tucson_CV_Clinical.docx"))
            self.assertIn(right["pages"], text)
            rep = read(os.path.join(d, "Rivera_CV_review_report.md"))
            self.assertIn("## Citation check", rep)
            self.assertIn("pages 1-2 → " + right["pages"], rep)
            self.assertIn("Not found in the sources searched (1)", rep)
            self.assertRegex(rep, r"citations: 2 of \d+ checked online \(1 changed, 0 filled in, 0 to confirm, 1 not found\)")

    def test_no_checks_says_so(self):
        with tempfile.TemporaryDirectory() as d:
            res = run_build(clean("rivera"), d)
            self.assertEqual(res.returncode, 0, res.stderr)
            rep = read(os.path.join(d, "Rivera_CV_review_report.md"))
            self.assertIn("No citation was checked online", rep)

    def test_example_checks_reach_checklist(self):
        with tempfile.TemporaryDirectory() as d:
            res = run_build(load("rivera"), d)
            self.assertEqual(res.returncode, 0, res.stderr)
            rep = read(os.path.join(d, "Rivera_CV_review_report.md"))
            self.assertIn("Filled in: details the CV did not have, such as a PMID or DOI (1)", rep)
            self.assertIn("Matched with no change needed: 1", rep)

    def test_accepted_paper_not_found_says_why(self):
        cv = clean("rivera")
        acc = next(p for p in cv["publications"] if p.get("status") == "accepted")
        acc["check"] = {"searched": ["PubMed"]}
        with tempfile.TemporaryDirectory() as d:
            res = run_build(cv, d)
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertIn("accepted, so it may not be indexed yet", read(os.path.join(d, "Rivera_CV_review_report.md")))

    def test_bad_check_block_is_ignored(self):
        cv = load("natarajan")
        cv["publications"][0]["check"] = "PubMed"
        with tempfile.TemporaryDirectory() as d:
            res = run_build(cv, d)
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertIn("must be an object", res.stdout)


class Resume(unittest.TestCase):
    def test_rerun_skips_what_the_script_already_looked_up(self):
        cv = {"candidate": {"full_name": "Jordan A. Rivera"}, "publications": [item(), item(title="Another paper")]}
        calls = []
        orig = cc.online, cc.look_up
        cc.online = lambda: True
        cc.look_up = lambda it, kind, v: (calls.append(it["title"]) or (["PubMed"], None))
        try:
            with tempfile.TemporaryDirectory() as d:
                path = os.path.join(d, "cv.json")
                with open(path, "w") as f:
                    json.dump(cv, f)
                cc.main([path])
                self.assertEqual(len(calls), 2)
                cc.main([path])
                self.assertEqual(len(calls), 2, "not-found items are not searched again")
                cc.main([path, "--redo"])
                self.assertEqual(len(calls), 4)
        finally:
            cc.online, cc.look_up = orig


    def test_second_run_waits_while_first_is_running(self):
        cv = {"candidate": {"full_name": "Jordan A. Rivera"}, "publications": [item()]}
        orig = cc.online, cc.look_up
        cc.online = lambda: True
        cc.look_up = lambda it, kind, v: (["PubMed"], None)
        try:
            with tempfile.TemporaryDirectory() as d:
                path = os.path.join(d, "cv.json")
                with open(path, "w") as f:
                    json.dump(cv, f)
                with open(path + ".lock", "w") as f:
                    f.write(str(os.getppid()))  # a live process
                self.assertEqual(cc.main([path]), 4)
                old = time.time() - 3600
                os.utime(path + ".lock", (old, old))  # stale lock: run goes ahead
                self.assertEqual(cc.main([path]), 0)
                self.assertFalse(os.path.exists(path + ".lock"))
                self.assertEqual(json.loads(read(path))["publications"][0]["check"]["by"], "check_citations")
        finally:
            cc.online, cc.look_up = orig


class Cli(unittest.TestCase):
    def test_offline_changes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "cv.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump(load("rivera"), f)
            before = read(path)
            orig = cc.online
            cc.online = lambda: False
            try:
                self.assertEqual(cc.main([path]), 3)
            finally:
                cc.online = orig
            self.assertEqual(read(path), before)


if __name__ == "__main__":
    unittest.main()
