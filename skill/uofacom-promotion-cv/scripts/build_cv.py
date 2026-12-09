#!/usr/bin/env python3
"""Build a UA College of Medicine – Tucson promotion dossier CV (.docx).

Input is the structured CV data (JSON) that the AI extracts from a faculty
member's own CV; see references/cv_schema.md. The script does everything that
must be exact and repeatable: section order, oldest-to-newest sorting, the
time-in-rank limit, bolding the candidate's name, grant fields, the
collaborator table, and a review report listing everything a person must check.

Standard library only; runs anywhere Python 3.8+ runs.
Set SOURCE_DATE_EPOCH to get byte-identical output across runs.

Usage
  python build_cv.py cv.json                         # format from cv.json -> dossier.format
  python build_cv.py cv.json --format clinical --out out/
  python build_cv.py --template non_clinical --out out/   # blank fill-in template
"""
import argparse
import datetime
import json
import os
import re
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from docx_writer import Document  # noqa: E402
import check_citations as cc  # noqa: E402

__version__ = "1.5.0"
FORMATS_DIR = os.path.join(os.path.dirname(HERE), "formats")
LIST_SECTIONS = ("education", "certifications", "employment", "honors", "service", "publications",
                 "work_in_progress", "media", "presentations", "grants", "advisors", "collaborators",
                 "not_on_cv", "flags", "other_scholarship")
MISSING = {"hl": "yellow"}
ONGOING = {"present", "current", "ongoing", "now", "to date", "-", ""}
# The department's former name. build_cv writes the current name and lists each change.
DEPT_OLD = re.compile(r"\b(?:Department|Dept\.?)\s+of\s+Medical\s+Imaging\b")
DEPT_NEW = "Department of Radiology and Imaging Sciences"
# "Assistant Professor, Medical Imaging, Interventional Radiology": the bare name between commas
DEPT_BARE = re.compile(r"(^|,\s*)Medical Imaging(?=\s*(?:,|$))")
DEPT_BARE_IN = {"candidate"}
# Employment at UA: the bare name is also renamed inside the job title and department fields.
# a heading that holds only the candidate's own details; its entries have no item to count
PERSONAL_HEADING = re.compile(r"^biographical( (information|data|details))?$|^personal (information|data|details)$|^contact( (information|details))?$|^demographics?$")
UA_INST = re.compile(r"\bUniversity of Arizona\b|\bU of A\b|\bUArizona\b")
DEPT_NEAR = re.compile(r"\bDepartment\s+of\s+Radiology\s+and\s+(?!Imaging\s+Sciences\b)(?:[A-Z][A-Za-z]*\s+){1,3}Sciences\b")
DEPT_KEEP = {"title", "title_english", "journal", "book", "publisher", "meeting", "field", "check"}
# "et al." in an author list: the CV needs every author, so it is flagged and never becomes a collaborator
ETAL = re.compile(r"^\s*(?:and\s+)?et\.?\s*al\.?\s*$", re.I)
ETAL_TAIL = re.compile(r",?\s+et\.?\s*al\.?\s*$", re.I)
# Status and type words the AI may copy from a CV, mapped to the values the CV is built from.
# Anything else is still shown (never dropped) and goes in the checklist.
PUB_STATUS = {"published": "published", "epub": "published", "epub ahead of print": "published",
              "online": "published", "online first": "published", "in print": "published",
              "accepted": "accepted", "in press": "accepted", "inpress": "accepted", "forthcoming": "accepted",
              "accepted for publication": "accepted", "submitted": "submitted", "under review": "submitted",
              "in review": "submitted", "revise and resubmit": "submitted", "in revision": "submitted",
              "in preparation": "submitted"}
PRES_TYPE = {"invited": "invited", "invited talk": "invited", "invited lecture": "invited",
             "invited speaker": "invited", "invited presentation": "invited", "keynote": "invited",
             "keynote address": "invited", "keynote lecture": "invited", "plenary": "invited",
             "plenary lecture": "invited", "visiting professor": "invited", "visiting professorship": "invited",
             "submitted": "submitted", "oral": "submitted", "oral presentation": "submitted",
             "podium": "submitted", "podium presentation": "submitted", "contributed": "submitted",
             "contributed talk": "submitted", "selected oral": "submitted",
             "abstract": "abstract", "meeting abstract": "abstract", "published abstract": "abstract",
             "abstract presentation": "abstract", "scientific abstract": "abstract", "poster": "abstract",
             "poster presentation": "abstract", "e poster": "abstract", "eposter": "abstract",
             "electronic poster": "abstract"}
GRANT_STATUS = {"awarded": "awarded", "active": "awarded", "funded": "awarded", "current": "awarded",
                "ongoing": "awarded", "completed": "awarded", "complete": "awarded", "closed": "awarded",
                "ended": "awarded", "finished": "awarded", "past": "awarded",
                "pending": "pending", "under review": "pending", "in review": "pending", "scored": "pending",
                "submitted": "submitted", "unawarded": "unawarded", "not funded": "unawarded",
                "unfunded": "unawarded", "declined": "unawarded", "not awarded": "unawarded",
                "rejected": "unawarded", "not selected": "unawarded"}


def word_key(v):
    """'In Press', 'in_press' and ' IN-PRESS ' all become 'in press'."""
    return re.sub(r"\s+", " ", re.sub(r"[_\-]", " ", str(v))).strip().lower()


MONTHS = {m: i + 1 for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"])}


# --------------------------------------------------------------------------
# dates
# --------------------------------------------------------------------------
class D:
    """A partial date: year with optional month."""

    def __init__(self, y, m=None):
        self.y, self.m = int(y), (int(m) if m else None)

    def idx(self, default_month=1):
        return self.y * 12 + ((self.m or default_month) - 1)

    def my(self):
        return f"{self.m:02d}/{self.y}" if self.m else f"{self.y}"


def parse_date(v):
    """Return D, None (ongoing/blank) or raise ValueError."""
    if v is None:
        return None
    if isinstance(v, int):
        return D(v)
    s = str(v).strip().lower().rstrip(".")
    if s in ONGOING:
        return None
    m = re.fullmatch(r"(\d{4})(?:[-/.](\d{1,2}))?(?:[-/.]\d{1,2})?", s)
    if m:
        return D(m.group(1), m.group(2))
    m = re.fullmatch(r"(\d{1,2})[-/.](\d{4})", s)
    if m:
        return D(m.group(2), m.group(1))
    m = re.fullmatch(r"([a-z]{3})[a-z]*\.?,?\s+(\d{4})", s)
    if m and m.group(1) in MONTHS:
        return D(m.group(2), MONTHS[m.group(1)])
    raise ValueError(f"unrecognised date: {v!r}")


YEAR_RANGE = re.compile(r"\s*(\d{4})\s*(?:-|–|—|to)\s*(\d{4}|present|current)\s*", re.I)


def split_range(v):
    """'2020-2021' written in a single date field -> ('2020', '2021'); otherwise (v, None)."""
    m = YEAR_RANGE.fullmatch(str(v)) if isinstance(v, str) else None
    if not m:
        return v, None
    return m.group(1), ("present" if not m.group(2).isdigit() else m.group(2))


def today():
    """Today's date, or SOURCE_DATE_EPOCH when set (reproducible builds)."""
    epoch = os.environ.get("SOURCE_DATE_EPOCH")
    if epoch:
        return datetime.datetime.fromtimestamp(int(epoch), datetime.timezone.utc).date()
    return datetime.date.today()


def month_range(start, end, ongoing_label="present", end_missing=False):
    """Date-column runs; a missing start date is shown as a yellow [?], an unknown end as [MISSING]."""
    if start and end and start.my() == end.my():
        return [start.my()]
    if end_missing and not end:
        return [(start.my() if start else "[?]") + " – ", ("[MISSING: end]", MISSING)]
    tail = f" – {end.my() if end else ongoing_label}"
    if start:
        return [start.my() + tail]
    return [("[?]", MISSING), tail]


def year_range(start, end):
    if start and end and start.y == end.y:
        return f"{start.y}"
    if start and end:
        return f"{start.y}-{end.y}"
    if start:
        return f"{start.y} –"
    return ""


def money(v):
    """Currency as $1,250,000 (standard currency style in a CV)."""
    if v in (None, ""):
        return None
    if isinstance(v, (int, float)):
        return f"${v:,.0f}"
    s = str(v).strip()
    return s if s.startswith("$") else f"${s}"


def effort(v):
    if v in (None, ""):
        return None
    if isinstance(v, (int, float)):
        return f"{v:g}%"
    s = str(v).strip()
    return s if s.endswith("%") or not re.fullmatch(r"[\d.]+", s) else s + "%"


def has(d, k):
    return d.get(k) not in (None, "", [])


def _int(v, default):
    try:
        return int(v)
    except (TypeError, ValueError):
        return default


# --------------------------------------------------------------------------
# review report
# --------------------------------------------------------------------------
class Report:
    def __init__(self):
        self.must, self.check, self.excluded, self.info = [], [], [], []

    def must_fix(self, section, msg):
        self.must.append((section, msg))

    def please_check(self, section, msg):
        self.check.append((section, msg))


def norm_name(s):
    return re.sub(r"[^a-z]", "", s.lower())


def short(text, n=90):
    text = re.sub(r"\s+", " ", str(text)).strip()
    return text if len(text) <= n else text[: n - 1] + "…"


def is_none_marker(v):
    """co_pis: "none" (or ["None"]) means the source says there were none."""
    if isinstance(v, str):
        return v.strip().lower() in ("none", "n/a", "na")
    return isinstance(v, list) and len(v) == 1 and is_none_marker(v[0])


def co_pi_names(v):
    if isinstance(v, list) and not is_none_marker(v):
        return [str(x) for x in v if str(x).strip()]
    return []


def plain_number(text):
    """Remove thousands separators in report prose: $1,100,000 -> $1100000."""
    return re.sub(r"(?<=\d),(?=\d{3}\b)", "", str(text))


# --------------------------------------------------------------------------
# builder
# --------------------------------------------------------------------------
class Builder:
    def __init__(self, cv, fmt):
        self.cv, self.fmt = cv, fmt
        self.rep = Report()
        self.warnings = []  # notes for the AI only, printed to the console
        self.window_seen = {}
        self.accounted = set()  # id() of every item shown on the CV or reported as left off
        self.validate()
        self.normalize()
        cand = cv.get("candidate") if isinstance(cv.get("candidate"), dict) else {}
        self.cand = cand
        name = cand.get("full_name") or "Candidate"
        p = fmt["page"]
        self.dc = p.get("date_column_in", 1.6)
        self.doc = Document(font=p["font"], size_pt=p["size_pt"], margins_in=p["margins_in"],
                            footer_text=f"{name} – Promotion Dossier CV", title=f"{name} CV")
        variants = cand.get("name_variants") if isinstance(cand.get("name_variants"), list) else []
        self.variants = {norm_name(v) for v in variants + [name] if v and norm_name(v)}
        self.variant_strings = sorted({v for v in variants if isinstance(v, str) and v.strip()}, key=len, reverse=True)
        self.sections = {s["key"]: s for s in fmt["sections"]}
        self.seen_candidate_in_pubs = 0
        self.cite = []  # (section key, title, decision) for the citation check
        self.rename_department()
        if isinstance(cv.get("candidate"), dict):
            self.cand = cand = cv["candidate"]
        self.apply_citation_checks()

        dossier = cv.get("dossier") if isinstance(cv.get("dossier"), dict) else {}
        now = today()
        self.today = D(now.year, now.month)
        self.submission = self._date(dossier.get("submission_date"), "Dossier")
        if not self.submission:
            self.submission = self.today
            self.rep.must_fix("Dossier", f"Planned submission month not given, so {self.today.my()} was used. It sets "
                              "which service, talks and grants count and which collaborators are listed. Give the "
                              "month and the CV will be rebuilt.")
        elif self.submission.idx() > self.today.idx() + 24:
            self.rep.please_check("Dossier", f"Submission month {self.submission.my()} is more than two years away; check it.")
        self.rank_start = self._date(cand.get("current_rank_start"), "Candidate")
        tl = fmt["time_limit"]
        self.limited = set(tl.get("applies_to", []))
        sub_idx = self.submission.idx()
        if self.rank_start:
            if self.rank_start.idx() > sub_idx:
                self.rep.must_fix("Candidate", f"Current rank start ({self.rank_start.my()}) is after the submission month.")
            floor = sub_idx - 12 * tl["max_years"] if tl.get("max_years") else None
            self.window_start = max(self.rank_start.idx(), floor) if floor is not None else self.rank_start.idx()
        else:
            self.window_start = None
            names = ", ".join(self.sections[k]["title"] for k in self.sections if k in self.limited)
            self.rep.must_fix("Candidate", "Start date of current rank is missing, so the time-in-rank limit "
                              f"could not be applied ({names}). Give the month and year the current rank started.")
        self.collab_floor = sub_idx - fmt["collaborators"]["window_months"]

    window_seen = None

    def rename_department(self):
        """Write the department's current name in place of the former one and list where."""
        where, near = [], {}

        def elsewhere(d):
            """An entry at another named university or hospital keeps its own department names. Banner and
            anything in Tucson count as home: the department's former name was used at Banner-UMC Tucson."""
            place = " ".join(str(d.get(f) or "") for f in ("institution", "organization", "location"))
            return bool(place.strip()) and not UA_INST.search(place) and \
                not re.search(r"\bTucson\b|\bBanner\b", place, re.I) and \
                bool(re.search(r"universit|college|hospital|institut|clinic|school", place, re.I))

        def fix(v, section, key):
            if isinstance(v, dict):
                if elsewhere(v):
                    return v
                return {k: (x if k in DEPT_KEEP else fix(x, section, k)) for k, x in v.items()}
            if isinstance(v, list):
                return [fix(x, section, key) for x in v]
            if isinstance(v, str):
                new = DEPT_OLD.sub(DEPT_NEW, v)
                if section in DEPT_BARE_IN:
                    new = DEPT_BARE.sub(lambda m: m.group(1) + "Radiology and Imaging Sciences", new)
                if key == "department" and new.strip() == "Medical Imaging":
                    new = "Radiology and Imaging Sciences"
                if new != v:
                    where.append(section)
                for m in DEPT_NEAR.finditer(new):
                    near.setdefault(m.group(0), section)
                return new
            return v

        for e in self.cv.get("employment", []):
            if not isinstance(e, dict) or not UA_INST.search(" ".join(str(e.get(f) or "") for f in
                                                                       ("institution", "department", "title"))):
                continue
            for f in ("title", "department"):
                v = e.get(f)
                if isinstance(v, str):
                    new = DEPT_BARE.sub(lambda m: m.group(1) + "Radiology and Imaging Sciences", DEPT_OLD.sub(DEPT_NEW, v))
                    if new != v:
                        e[f] = new
                        where.append("employment")
        for k in list(self.cv):
            if k not in ("flags", "not_on_cv"):
                self.cv[k] = fix(self.cv[k], k, k)
        if where:
            secs = ", ".join(dict.fromkeys(where))
            self.rep.please_check("Department name", f"'Department of Medical Imaging' is now written as the "
                                  f"department's current name, '{DEPT_NEW}', in {len(where)} "
                                  f"place{'s' if len(where) > 1 else ''} ({secs}). Change it back in the Word "
                                  "file if an entry should keep the old name.")
        for name, section in near.items():
            self.rep.please_check("Department name", f"'{name}' ({section}) is not the department's current name, "
                                  f"'{DEPT_NEW}'. Correct it if it means this department.")

    def apply_citation_checks(self):
        """Compare each item with the record the AI found online; apply certain corrections."""
        vs = list(self.variant_strings) + [self.cand.get("full_name") or ""]
        for key in ("publications", "presentations"):
            for it in self.cv.get(key, []):
                if "check" in it and not isinstance(it["check"], dict):
                    self.warnings.append(f"'check' in {key} must be an object with 'searched' and 'record'; ignored.")
                    it.pop("check")
                if key == "presentations" and "check" not in it:
                    continue
                kind = "presentation" if key == "presentations" else (it.get("category") or "journal_article")
                res = cc.decide(it, kind, vs)
                if res["status"] == "not_found" and str(it.get("status", "")).lower() in ("accepted", "in press", "in_press"):
                    res["notes"] = res["notes"] + ["accepted, so it may not be indexed yet"]
                if res["status"] == "corrected":
                    if "authors" in res["new"]:
                        it.pop("_etal", None)  # the official record gave the full list
                    for f, v in res["new"].items():
                        it[f] = v
                    if res["mentees"] is not None:
                        it["mentee_authors"] = res["mentees"]
                    for v in res["extra_variants"]:
                        if norm_name(v):
                            self.variants.add(norm_name(v))
                self.cite.append((key, it.get("title") or it.get("text") or "", res))

    def citation_summary(self):
        """(At-a-glance clause, report lines) for the citation check."""
        pubs = [(t, r) for k, t, r in self.cite if k == "publications"]
        pres = [(t, r) for k, t, r in self.cite if k == "presentations"]
        n_pres_total = len(self.cv.get("presentations", []))
        if not pubs and not pres:
            return "", []

        def count(rows, *sts):
            return sum(1 for _, r in rows if r["status"] in sts)

        def blank(old):
            return old in ("", None, "(none)")

        def changed(r):  # the CV said something different; otherwise the record only filled in blanks
            return r["status"] == "corrected" and any(not blank(old) for _, old, _ in r["changes"])

        def filled(r):
            return r["status"] == "corrected" and not changed(r)

        def tally(rows):
            n_ch, n_fi = sum(1 for _, r in rows if changed(r)), sum(1 for _, r in rows if filled(r))
            return (f"{n_ch} changed, {n_fi} filled in, {count(rows, 'possible', 'unconfirmed')} to confirm, "
                    f"{count(rows, 'not_found')} not found")

        checked = count(pubs, "matched", "corrected", "possible", "unconfirmed", "not_found")
        glance = f"; citations: {checked} of {len(pubs)} checked online ({tally(pubs)})"
        pres_checked = count(pres, "matched", "corrected", "possible", "unconfirmed", "not_found")
        if pres_checked:
            glance += f"; abstracts: {pres_checked} checked online ({tally(pres)})"
        if checked or pres:
            intro = ("Citations were compared with the official record of the same work (PubMed, Europe PMC, "
                     "Crossref, or the journal's or meeting's own page). A citation was changed only when the title, "
                     "first author, year and the candidate's name all matched. Every change is listed here, old "
                     "value then new, so it can be undone in the Word file.")
        else:
            intro = ("No citation was checked online this time (the app had no web access, or the check was not "
                     "run). Compare each citation with PubMed or the journal's page, or ask the app to check them.")
        L = ["## Citation check", "", intro, ""]

        def src(r):
            return f" ({r['source']}: {r['link']})" if r["link"] else (f" ({r['source']})" if r["source"] else "")

        def fmt_change(c):
            f, old, new = c
            f = {"doi": "DOI", "pmid": "PMID", "pmcid": "PMCID", "published_in": "published in"}.get(f, f)
            if old in ("", None):
                return f"{f} added: {new}"
            return f"{f} {old} → {new}"

        rows = pubs + pres
        ch_rows = [(t, r) for t, r in rows if changed(r)]
        fi_rows = [(t, r) for t, r in rows if filled(r)]
        possible = [(t, r) for t, r in rows if r["status"] in ("possible", "unconfirmed")]
        nf = [(t, r) for t, r in pubs if r["status"] == "not_found"]
        nc = [(t, r) for t, r in pubs if r["status"] == "not_checked"]
        blocks = [  # empty blocks are left out
            (f"**Changed: the CV differed from the official record ({len(ch_rows)})**",
             [f"- {short(t, 80)}{src(r)}: " + "; ".join(fmt_change(c) for c in r["changes"]) for t, r in ch_rows]),
            (f"**Filled in: details the CV did not have, such as a PMID or DOI ({len(fi_rows)})**",
             [f"- {short(t, 80)}{src(r)}: " + "; ".join(fmt_change(c) for c in r["changes"]) for t, r in fi_rows]),
            (f"**To confirm: a likely match was found but nothing was changed ({len(possible)})**",
             [f"- {short(t, 80)}{src(r)}: " + "; ".join(r["notes"]) + ". If it is the same work, correct the "
              "citation by hand." for t, r in possible]),
            (f"**Not found in the sources searched ({len(nf)})**",
             [f"- {short(t, 80)}" + (f" ({'; '.join(r['notes'])})" if r["notes"] else "") for t, r in nf]
             + (["", "Not every paper is indexed, especially older, non-English or non-medical ones. Check these "
                 "against the journal's page or the PDF."] if nf else [])),
            (f"**Not checked online ({len(nc)})**", [f"- {short(t, 80)}" for t, r in nc]),
        ]
        first = True
        for head, body in blocks:
            if body:
                L += ([] if first else [""]) + [head, ""] + body
                first = False
        L += ["", f"Matched with no change needed: {count(pubs, 'matched')} publication(s)."]
        if pres or n_pres_total:
            tail = ("Most talks and posters are not indexed anywhere, so not finding them is normal; check their "
                    "titles, meetings, places and dates yourself.")
            if not pres:
                L += ["", f"Presentations and abstracts: none looked up online ({n_pres_total} on the CV). " + tail]
            else:
                L += ["", f"Presentations and abstracts: {count(pres, 'matched', 'corrected')} confirmed online "
                      f"({count(pres, 'corrected')} changed or filled in, listed above), {count(pres, 'not_found')} not found "
                      f"online, {n_pres_total - len(pres)} not looked up. " + tail]
        if any(r["status"] == "corrected" and "authors" in r["new"] for _, r in pubs):
            self.rep.info.append("Some author lists were corrected from the official record; the collaborator table "
                                 "is built from these lists, so it reflects the corrections.")
        return glance, L + [""]

    def validate(self):
        """Wrong types become report items instead of crashes."""
        for k in LIST_SECTIONS:
            v = self.cv.get(k)
            if v is None:
                if k in self.cv:
                    self.cv[k] = []
                continue
            if not isinstance(v, list):
                self.rep.must_fix("Data", f"'{k}' should be a list of entries but is {type(v).__name__}; it was ignored.")
                self.cv[k] = []
                continue
            bad = [x for x in v if not isinstance(x, dict)]
            if bad:
                self.rep.must_fix("Data", f"{len(bad)} entr{'y' if len(bad) == 1 else 'ies'} in '{k}' "
                                  "are not objects and were ignored: " + short(bad[0], 60))
                self.cv[k] = [x for x in v if isinstance(x, dict)]
        for k in ("candidate", "dossier"):
            if k in self.cv and not isinstance(self.cv[k], dict):
                self.rep.must_fix("Data", f"'{k}' should be an object; it was ignored.")
                self.cv[k] = {}

    def normalize(self):
        """Make the AI's file safe to build: no nulls where text is expected, known status and type words,
        author lists without "et al.". Nothing here guesses a fact; anything unclear goes in the checklist."""
        for k in LIST_SECTIONS + ("candidate", "dossier"):
            items = self.cv.get(k)
            for it in (items if isinstance(items, list) else [items] if isinstance(items, dict) else []):
                if not isinstance(it, dict):
                    continue
                for f in [f for f, v in it.items() if v is None and f != "end"]:
                    del it[f]  # null means "not given", exactly like leaving the field out
                for f in ("identifier", "volume", "issue", "pages", "number", "title", "name", "body", "journal",
                          "meeting", "location", "agency", "role", "text", "institution", "first", "last"):
                    if isinstance(it.get(f), (int, float)) and not isinstance(it.get(f), bool):
                        it[f] = str(it[f])
                if isinstance(it.get("pi"), list):
                    it["pi"] = ", ".join(str(x) for x in it["pi"] if str(x).strip())
        odd_status, untyped_words = [], []
        for p in self.cv.get("publications", []):
            if "status" in p:
                k = word_key(p["status"])
                if k in PUB_STATUS:
                    p["status"] = PUB_STATUS[k]
                else:
                    odd_status.append(f"'{p['status']}' ({short(p.get('title', ''), 60)})")
                    p["status"] = "published"
        if odd_status:
            self.rep.must_fix("Publications", f"Status not recognised, so listed under Published; correct any that "
                              "are accepted or submitted: " + "; ".join(odd_status))
        for t in self.cv.get("presentations", []):
            if "type" in t:
                k = word_key(t["type"])
                if k in PRES_TYPE:
                    t["type"] = PRES_TYPE[k]
                else:
                    untyped_words.append(str(t["type"]))
                    del t["type"]  # listed under Submitted with the other untyped talks (see presentations())
        if untyped_words:
            self.rep.info.append("Talk types not recognised, treated as not stated: " + ", ".join(sorted(set(untyped_words))))
        odd_grants = []
        for g in self.cv.get("grants", []):
            if "status" in g:
                k = word_key(g["status"])
                if k in GRANT_STATUS:
                    g["status"] = GRANT_STATUS[k]
                else:
                    odd_grants.append(f"'{g['status']}' ({short(g.get('title', ''), 60)})")
                    g["status"] = "pending"
        if odd_grants:
            self.rep.must_fix("Grants", "Status not recognised, so listed with the pending grants; say whether each "
                              "was awarded, is pending or was not funded: " + "; ".join(odd_grants))
        for key in ("publications", "presentations"):
            for it in self.cv.get(key, []):
                au = it.get("authors")
                if isinstance(au, str) and au.strip():
                    parts = [a.strip() for a in re.split(r";" if ";" in au else r",", au) if a.strip()]
                    it["authors"] = parts
                    self.rep.please_check("Publications" if key == "publications" else "Presentations",
                                          f"Author list was one piece of text and was split at the "
                                          f"{'semicolons' if ';' in au else 'commas'}; check it: {short(it.get('title', ''))}")
                    au = parts
                if not isinstance(au, list):
                    continue
                clean, etal = [], False
                for a in au:
                    if isinstance(a, str) and ETAL.match(a):
                        etal = True
                        continue
                    if isinstance(a, str) and ETAL_TAIL.search(a):
                        etal, a = True, ETAL_TAIL.sub("", a)
                    clean.append(a)
                if etal:
                    it["authors"] = clean
                    it["_etal"] = True

    def end_of(self, e, section, current_ok):
        """(end date, missing?) for education, employment and grants. "present" means ongoing; a blank or
        null end means ongoing only for an entry that is plausibly current (current_ok), otherwise unknown."""
        raw = e.get("end")
        if isinstance(raw, str) and raw.strip().lower().rstrip(".") in ONGOING - {"", "-"}:
            return None, False
        if raw is None or (isinstance(raw, str) and raw.strip() in ("", "-")):
            return None, not current_ok
        return self._date(raw, section), False

    # ---- helpers ---------------------------------------------------------
    def _date(self, v, section, what=""):
        try:
            return parse_date(v)
        except ValueError as e:
            self.rep.must_fix(section, f"{e} {what}".strip())
            return None

    def in_window(self, start, end, section, label, key):
        """Time-in-rank filter: keep items that overlap the window."""
        if key not in self.limited or self.window_start is None:
            return True
        self.window_seen[section] = self.window_seen.get(section, 0) + 1
        end_idx = end.idx(12) if end else self.submission.idx()
        if start is None and end is None:
            self.rep.please_check(section, f"No date, so time-in-rank could not be checked: {short(label)}")
            return True
        if end_idx < self.window_start:
            self.rep.excluded.append((section, label))
            return False
        if end and not end.m and end.y * 12 < self.window_start:
            self.rep.please_check(section, f"Ended in {end.y}, the year the time window starts; confirm it "
                                  f"overlaps the current rank, otherwise delete: {short(label)}")
        return True

    def missing(self, what):
        return (f"[MISSING: {what}]", MISSING)

    def check_range(self, s, en, section, label, future_ok=False):
        """End before start is a must-fix; dates after the submission month are checked."""
        if s and en and en.idx(12) < s.idx():
            self.rep.must_fix(section, f"End date {en.my()} is before start date {s.my()}: {short(label)}")
        if not future_ok and s and s.idx() > self.submission.idx():
            self.rep.please_check(section, f"Date {s.my()} is after the submission month: {short(label)}")

    def dated(self, date, runs):
        """Dated entry; an empty date becomes a yellow [MISSING: date]."""
        if not date or date == [""]:
            date = [self.missing("date")]
        self.doc.dated_entry(date, runs, self.dc)

    def bold_name(self, text):
        """Bold the candidate's name variants inside free text (Work in Progress, Media)."""
        text = str(text or "")
        if not self.variant_strings:
            return [text]
        pat = re.compile("(" + "|".join(re.escape(v) for v in self.variant_strings) + ")")
        return [(part, {"b": True}) if i % 2 else part for i, part in enumerate(pat.split(text)) if part]

    def heading(self, key, level=1, title=None):
        self.doc.heading(title or self.sections[key]["title"], level)

    def na(self):
        if self.fmt.get("empty_section", "na") == "na":
            self.doc.paragraph(["N/A"])

    def acronym_check(self, section, text, label):
        if not text:
            return
        allow = {"USA", "US", "UK", "II", "III", "IV", "MD", "PhD", "DO", "MS", "BS", "MPH", "MBA", "LLC", "INC"}
        hits = sorted({a for a in re.findall(r"\b[A-Z]{2,6}\b", str(text)) if a not in allow})
        if hits:
            self.rep.please_check(section, f"Acronym(s) {', '.join(hits)} should be spelled out: {short(label)}")

    # ---- sections ----------------------------------------------------------
    def contact(self):
        c = self.cand
        self.doc.paragraph([("CURRICULUM VITAE", {"b": True})], align="center", space_after=2)
        self.doc.paragraph([(c.get("full_name") or "", {"b": True, "size": self.fmt["page"]["size_pt"] + 3})],
                           align="center", space_after=2)
        if c.get("current_rank"):
            self.doc.paragraph([c["current_rank"]], align="center", space_after=2)
        for line in c.get("contact", []):
            if norm_name(str(line)) and norm_name(str(line)) == norm_name(c.get("full_name") or ""):
                continue  # the name is already the title line
            self.doc.paragraph([line], align="center", space_after=0)
        if not c.get("full_name"):
            self.rep.must_fix("Name & Contact", "Candidate name is missing.")

    def education(self):
        self.heading("education")
        items = self.cv.get("education", [])
        rows = []
        for e in items:
            s = self._date(e.get("start"), "Education")
            # training still under way is rare at promotion time: a blank end counts as ongoing only if recent
            recent = bool(s) and s.idx() >= self.submission.idx() - 36
            en, end_missing = self.end_of(e, "Education", recent)
            e["_end_missing"] = end_missing
            if end_missing:
                self.rep.must_fix("Education", f"End date missing (write \"present\" only if still in progress): "
                                  f"{short(e.get('degree') or e.get('institution') or '')}")
            if not s:
                self.rep.must_fix("Education", f"Start date missing: {short(e.get('degree') or e.get('institution') or '')}")
            self.check_range(s, en, "Education", e.get("degree") or e.get("institution") or "")
            end_key = en.idx(12) if en else 10 ** 6
            rows.append(((end_key, s.idx() if s else 0), s, en, e))
        rows.sort(key=lambda r: r[0])  # by completion date: handles missing start dates
        if not rows:
            self.na()
        for _, s, en, e in rows:
            label = ", ".join(x for x in [e.get("degree"), e.get("institution")] if x)
            if (s and not s.m) or (en and not en.m):
                self.rep.please_check("Education", f"Month missing (Month/Year required): {short(label)}")
            runs = []
            head = ", ".join(x for x in [e.get("degree"), e.get("field")] if x)
            runs.append((head or e.get("description", ""), {"b": True}))
            place = ", ".join(x for x in [e.get("institution"), e.get("location")] if x)
            if place:
                runs.append(f", {place}")
            if has(e, "date_awarded"):
                awarded = self._date(e["date_awarded"], "Education")
                runs.append(f"\nDegree awarded: {awarded.my() if awarded else e['date_awarded']}")
            if has(e, "thesis_title"):
                kind = e.get("thesis_type", "Dissertation")
                runs.append(f"\n{kind}: {e['thesis_title']}")
                runs.append(f" (Advisor: {e['advisor']})" if has(e, "advisor") else "")
            elif has(e, "advisor"):
                runs.append(f"\nAdvisor/Director: {e['advisor']}")
            self.dated(month_range(s, en, end_missing=e.get("_end_missing", False)), runs)
        self.check_gaps()

        self.heading("certifications", 2)
        certs = self.cv.get("certifications", [])
        dated = []
        for c in certs:
            s, en = self._date(c.get("start") or c.get("date"), "Certifications"), self._date(c.get("end"), "Certifications")
            dated.append((s.idx() if s else 0, s, en, c))
        dated.sort(key=lambda r: r[0])
        if not dated:
            self.na()
        for _, s, en, c in dated:
            date_txt = (month_range(s, en) if c.get("end") or c.get("ongoing") else (s.my() if s else ""))
            if s and not s.m:
                self.rep.please_check("Certifications", f"Month missing (guidelines ask for month/year): {short(c.get('name', ''))}")
            runs = [c.get("name", "")]
            if has(c, "number"):
                runs.append(f", #{str(c['number']).lstrip('#').strip()}")
            if has(c, "issuer"):
                runs.append(f", {c['issuer']}")
            if has(c, "status"):
                runs.append(f" ({c['status']})")
            self.dated(date_txt, runs)

    def check_gaps(self):
        spans = []
        for sec in ("education", "employment"):
            for e in self.cv.get(sec, []):
                try:
                    s, en = parse_date(e.get("start")), parse_date(e.get("end"))
                except ValueError:
                    continue
                if s:
                    spans.append((s.idx(), en.idx(12) if en else self.submission.idx(),
                                  e.get("institution") or e.get("title") or ""))
                elif en:  # no start date: assume it filled the time before its end (a must-fix asks for it)
                    spans.append((None, en.idx(12), e.get("institution") or e.get("title") or ""))
        spans.sort(key=lambda x: x[0] if x[0] is not None else x[1])
        reach = None
        for a, b, label in spans:
            if a is None:
                reach = b if reach is None else max(reach, b)
                continue
            if reach is not None and a - reach > 3:  # a summer between degrees is not a gap
                self.rep.please_check("Education/Employment",
                                      f"Gap of about {a - reach} months before {short(label, 60)} "
                                      f"(guidelines ask for no gaps; add leave, training, etc.).")
            reach = b if reach is None else max(reach, b)

    INVENTORY_KEYS = ("education", "certifications", "employment", "honors", "service", "publications",
                      "work_in_progress", "media", "presentations", "grants", "advisors", "collaborators", "not_on_cv")

    def check_inventory(self):
        """Compare the entry counts the AI wrote for each heading of the original (before sorting) with
        the items that name that heading. A shortfall goes to the checklist in plain words for a person."""
        inv = self.cv.get("source_inventory")
        if not isinstance(inv, list) or not inv:
            self.warnings.append("No source_inventory in cv.json, so the completeness check did not run. Count the "
                                 "entries under each heading of the original CV and add them (see cv_schema.md).")
            return
        key = lambda h: re.sub(r"[^a-z0-9]", "", str(h).lower())
        listed, label = {}, {}
        for row in inv:
            if isinstance(row, dict) and row.get("heading") and isinstance(row.get("entries"), int):
                k = key(row["heading"])
                listed[k] = listed.get(k, 0) + row["entries"]
                label.setdefault(k, str(row["heading"]).strip())
        items = [it for sec in self.INVENTORY_KEYS for it in (self.cv.get(sec) or []) if isinstance(it, dict)]
        items += [f for f in self.cv.get("flags") or [] if isinstance(f, dict) and f.get("not_placed")]
        placed = {}
        for it in items:
            if it.get("source_heading"):
                k = key(it["source_heading"])
                placed[k] = placed.get(k, 0) + 1
        if not placed:  # headings not recorded on items: compare totals only
            total, got = sum(listed.values()), len(items)
            if got < total:
                self.rep.must_fix("Completeness", f"The original CV has {total} entries, but only {got} were placed on "
                                  f"the CV, left off, moved off the CV or flagged. Look for {total - got} missed items.")
            return
        for k, n in listed.items():
            got = placed.get(k, 0)
            if PERSONAL_HEADING.match(re.sub(r"[^a-z ]", "", label[k].lower()).strip()):
                continue  # name and contact go to the header, date of birth and citizenship are left off by rule
            if got < n:
                self.rep.must_fix("Completeness", f"The original's {label[k]} section has {n} entries; {got} were placed. "
                                  f"Look for {n - got} missed item{'s' if n - got > 1 else ''}.")

    def check_before_ua(self):
        """UA honors and UA committees dated before the first UA job are often typos."""
        starts = []  # first UA affiliation: a job or training at UA
        for e in self.cv.get("employment", []) + self.cv.get("education", []):
            if "university of arizona" in str(e.get("institution", "")).lower():
                try:
                    d = parse_date(e.get("start"))
                except ValueError:
                    d = None
                if d:
                    starts.append(d)
        if not starts:
            return
        first = min(starts, key=lambda d: d.idx())

        def before(v):
            try:
                d = parse_date(v)
            except ValueError:
                return False
            return bool(d) and d.idx(12) < first.idx()

        for h in self.cv.get("honors", []):
            text = f"{h.get('organization', '')} {h.get('title', '')}".lower()
            if "arizona" in text and "visiting" not in text and before(h.get("date")):  # visitors come from outside
                self.rep.please_check("Honors", f"Dated before any University of Arizona job or training "
                                      f"({first.my()}); confirm the date: {short(h.get('title', ''))}")
        for sv in self.cv.get("service", []):
            if "arizona" in str(sv.get("body", "")).lower() and before(sv.get("start")):  # earlier jobs had committees too
                self.rep.please_check("Service/Outreach", f"Starts before any University of Arizona job or training "
                                      f"({first.my()}); confirm the date: {short(sv.get('body', ''))}")

    def employment(self):
        self.heading("employment")
        rows, pay_unknown = [], []
        train_end = None  # end of the last degree, residency or fellowship
        for ed in self.cv.get("education", []):
            try:
                d = parse_date(ed.get("end"))
            except ValueError:
                d = None
            if d and (train_end is None or d.idx(12) > train_end.idx(12)):
                train_end = d
        starts = []
        for e in self.cv.get("employment", []):
            try:
                d = parse_date(e.get("start"))
            except ValueError:
                d = None
            starts.append(d.idx(12) if d else -1)  # a year-only start counts as late as it could be
        latest = max(starts) if starts else -1
        for e, st in zip(self.cv.get("employment", []), starts):
            s = self._date(e.get("start"), "Employment")
            current = st == latest or (self.rank_start is not None and st >= self.rank_start.idx())
            en, end_missing = self.end_of(e, "Employment", current)
            e["_end_missing"] = end_missing
            if end_missing:
                self.rep.must_fix("Employment", f"End date missing (write \"present\" only if the job is current): "
                                  f"{short(e.get('title', ''))}")
            # Office rule (2026-12-09): paid jobs stay; an unpaid one that ended before the current rank may go.
            if e.get("paid") is False and en and self.rank_start and en.idx(12) < self.rank_start.idx():
                self.rep.excluded.append(("Employment", f"{e.get('title', '')}, {e.get('institution', '')} "
                                                        "(unpaid; ended before the current rank started)"))
                self.accounted.add(id(e))
                continue
            if e.get("paid") is None and en and train_end and self.rank_start and \
                    en.idx(12) <= train_end.idx(12) and en.idx(12) < self.rank_start.idx():
                pay_unknown.append(short(f"{e.get('title', '')} ({en.y})", 60))
            if not s:
                self.rep.must_fix("Employment", f"Start date missing: {short(e.get('title', ''))}")
            self.check_range(s, en, "Employment", e.get("title", ""))
            rows.append((s.idx() if s else 0, s, en, e))
        if pay_unknown:
            n = len(pay_unknown)
            self.rep.please_check("Employment", f"{n} job{'s' if n > 1 else ''} held during training "
                                  f"{'do' if n > 1 else 'does'} not say whether {'they were' if n > 1 else 'it was'} paid. "
                                  "Unpaid jobs from before the current rank come off the CV (promotions office); "
                                  "say which were unpaid: " + "; ".join(pay_unknown))
        rows.sort(key=lambda r: r[0])
        if not rows:
            self.na()
        for _, s, en, e in rows:
            if (s and not s.m) or (en and not en.m):
                self.rep.please_check("Employment", f"Month missing (Month/Year required): {short(e.get('title', ''))}")
            runs = [(e.get("title", ""), {"b": True})]
            place = ", ".join(x for x in [e.get("department"), e.get("institution"), e.get("location")] if x)
            if place:
                runs.append(f", {place}")
            if has(e, "note"):
                runs.append(f" ({e['note']})")
            self.accounted.add(id(e))
            self.dated(month_range(s, en, end_missing=e.get("_end_missing", False)), runs)

    def honors(self):
        self.heading("honors")
        rows = []
        for h in self.cv.get("honors", []):
            d, end = split_range(h.get("date"))
            s = self._date(d, "Honors")
            self.check_range(s, None, "Honors", h.get("title", ""))
            label = (f"{s.y} – {end if end != 'present' else ''}".rstrip() if s and end else (str(s.y) if s else ""))
            rows.append((s.idx() if s else 0, s, h, label))
            if re.search(r"\bgrant\b", h.get("title", ""), re.I):
                self.rep.please_check("Honors", f"Looks like a grant; grants must not be listed under Honors: {short(h['title'])}")
        rows.sort(key=lambda r: r[0])
        if not rows:
            self.na()
        for _, s, h, label in rows:
            runs = [h.get("title", "")]
            if has(h, "organization"):
                runs.append(f", {h['organization']}")
            if has(h, "description"):
                runs.append(f". {h['description']}")
            self.dated(label, runs)

    def service(self):
        sec = self.sections["service"]
        self.heading("service")
        keys = [s["key"] for s in sec["subsections"]]
        groups = {k: [] for k in keys}
        for it in self.cv.get("service", []):
            k = it.get("category")
            if k not in groups:
                self.rep.please_check("Service", f"Unknown or missing category '{k}', placed under Other: {short(it.get('body', ''))}")
                k = "other"
            s, en = self._date(it.get("start"), "Service"), self._date(it.get("end"), "Service")
            label = f"{it.get('role', '')}, {it.get('body', '')}".strip(", ")
            self.check_range(s, en, "Service", label)
            if not self.in_window(s, en, "Service", label, "service"):
                continue
            self.acronym_check("Service", it.get("body"), label)
            groups[k].append((s.idx() if s else 0, s, en, it))
        for sub in sec["subsections"]:
            self.doc.heading(sub["title"], 2)
            rows = sorted(groups[sub["key"]], key=lambda r: r[0])
            if not rows:
                self.na()
            for _, s, en, it in rows:
                runs = []
                if has(it, "role"):
                    runs += [(it["role"], {"b": True}), ", "]
                runs.append(it.get("body", ""))
                if has(it, "organization"):
                    runs.append(f", {it['organization']}")
                self.dated(year_range(s, en), runs)

    # ---- publications ------------------------------------------------------
    def author_runs(self, authors, mentees):
        runs, found = [], False
        mentee_set = {norm_name(m) for m in mentees or []}
        for i, a in enumerate(authors):
            if i:
                runs.append(", ")
            if norm_name(a) in self.variants:
                runs.append((a, {"b": True}))
                found = True
            else:
                runs.append(a)
            if norm_name(a) in mentee_set:
                runs.append(("o", {"sup": True}))
        return runs, found

    def citation(self, p, cat):
        runs = []
        if p.get("open_access") and self.fmt.get("mark_open_access"):
            runs.append(("# ", {"b": True}))
        if p.get("grad_student_work"):
            runs.append(("* ", {"b": True}))
        authors = p.get("authors") or []
        label = short(p.get("title", ""))
        if authors:
            a_runs, found = self.author_runs(authors, p.get("mentee_authors"))
            if p.get("_etal"):
                a_runs += [", ", self.missing("all authors (the source says et al.)")]
                self.rep.must_fix("Publications", f"Author list ends with 'et al.'; the CV needs every author in "
                                  f"order: {label}")
            runs += a_runs + [". "]
            if found:
                self.seen_candidate_in_pubs += 1
            else:
                self.rep.must_fix("Publications", f"Candidate's name not found in the author list (needed for bolding): {label}")
        else:
            runs += [self.missing("authors"), ". "]
            self.rep.must_fix("Publications", f"Author list missing: {label}")
        title = (p.get("title") or "").rstrip(".")
        runs.append(f"{title}.")
        if has(p, "title_english"):
            runs.append(f" [{p['title_english']}].")
        accepted = p.get("status") == "accepted"
        y = p.get("year")
        if cat == "journal_article":
            journal = p.get("journal")
            if not journal:
                runs.append(" ")
                runs.append(self.missing("journal"))
                self.rep.must_fix("Publications", f"Journal missing: {label}")
            else:
                runs.append(f" {journal}.")
                if re.search(r"\.|\b(J|Am|Coll|Radiol|Med|Clin|Int|Res|Eur|Nucl|Assoc)\b", journal):
                    self.rep.please_check("Publications", f"Journal name looks abbreviated ('{journal}'); this CV writes "
                                         f"journal names in full, so spell it out: {label}")
            if accepted:
                runs.append(" Accepted for publication" + (f" {y}" if y else "") + ".")
            else:
                vol = f";{p['volume']}" if has(p, "volume") else ""
                iss = f"({p['issue']})" if has(p, "issue") else ""
                runs.append(f" {y or ''}{vol}{iss}")
                if has(p, "pages"):
                    runs.append(f":{p['pages']}.")
                else:
                    runs += [":", self.missing("pages"), "."]
                    self.rep.must_fix("Publications", f"Page numbers (or article number) missing: {label}")
        elif cat == "chapter":
            eds = (f"{', '.join(p['editors'])}, {'eds' if len(p['editors']) > 1 else 'ed'}. "
                   if has(p, "editors") else "")
            runs.append(f" In: {eds}{p.get('book_title', '')}.")
            if has(p, "edition"):
                runs.append(f" {p['edition']} ed.")
            pub = ": ".join(x for x in [p.get("publisher_location"), p.get("publisher")] if x)
            runs.append(f" {pub}; {y or ''}" + (f":{p['pages']}." if has(p, "pages") else "."))
            if not has(p, "pages") and not accepted:
                self.rep.please_check("Publications", f"Chapter page range missing: {label}")
        elif cat == "book":
            if has(p, "edition"):
                runs.append(f" {p['edition']} ed.")
            pub = ": ".join(x for x in [p.get("publisher_location"), p.get("publisher")] if x)
            runs.append(f" {pub}; {y or ''}.")
            if has(p, "isbn"):
                runs.append(f" ISBN {p['isbn']}.")
            if has(p, "book_type"):
                runs.append(f" ({p['book_type']})")
        else:
            venue = p.get("venue") or p.get("journal") or ""
            runs.append(f" {venue}. {y or ''}" + (f";{p['details']}" if has(p, "details") else "") + ".")
            if has(p, "url"):
                runs.append(f" {p['url']}")
        if accepted and cat != "journal_article":
            runs.append(" (Accepted)")
        if has(p, "doi"):
            runs.append(f" doi:{p['doi']}.")
        if has(p, "pmid"):
            runs.append(f" PMID: {p['pmid']}.")
        # No PMID: print nothing and raise no check (owner decision 2026-12-09). The citation
        # check adds PMIDs it finds; a paper without one is usually not indexed in PubMed.
        if not y and not accepted:
            self.rep.must_fix("Publications", f"Year missing: {label}")
        return runs

    def publications(self):
        sec = self.sections["publications"]
        self.heading("publications")
        orcid = self.cand.get("orcid")
        if orcid:
            self.doc.paragraph([f"ORCID: {orcid}"])
        pubs = self.cv.get("publications", [])
        keys = [s["key"] for s in sec["subsections"]]
        n = 0
        for p in pubs:
            if p.get("status") == "submitted":  # submitted work belongs under Work in Progress
                self.rep.must_fix("Publications", "Submitted or under review, so not listed under Publications; add it "
                                  f"to Work in Progress: {short(p.get('title', ''))}")
                self.accounted.add(id(p))
            if p.get("category") not in keys:
                self.rep.please_check("Publications", f"Unknown category '{p.get('category')}', placed under Other: {short(p.get('title', ''))}")
                p["category"] = "other_peer_reviewed"
        marks = []
        if any(p.get("open_access") for p in pubs) and self.fmt.get("mark_open_access"):
            marks.append("# open access")
        if any(p.get("grad_student_work") for p in pubs):
            marks.append("* substantially based on work done as a graduate student")
        if any(p.get("mentee_authors") for p in pubs):
            marks.append("superscript o after a mentee co-author")
        if marks:
            self.doc.note("Key: " + "; ".join(marks) + ".")
        if any(p.get("open_access") for p in pubs) and not self.fmt.get("mark_open_access"):
            self.rep.info.append("Open access flags were read but this format does not ask for the # mark, so it is not shown.")
        subs = list(sec["subsections"])
        split_cases = bool(self.fmt.get("case_reports_subsection"))
        if split_cases:
            at = next((i for i, x in enumerate(subs) if x["key"] == "journal_article"), len(subs) - 1) + 1
            subs.insert(at, {"key": "case_report", "title": "Case Reports", "optional": True})

        def group_of(p):
            if split_cases and p["category"] == "journal_article" and p.get("case_report"):
                return "case_report"
            return p["category"]

        for sub in subs:
            items = [p for p in pubs if group_of(p) == sub["key"]]
            if not items and sub.get("optional"):
                continue
            self.doc.heading(sub["title"], 2)
            if not items:
                self.na()
                continue
            for status, label in (("published", "Published"), ("accepted", "Accepted")):
                group = [p for p in items if (p.get("status") or "published") == status]
                if not group:
                    continue
                self.doc.heading(label, 3)
                group.sort(key=lambda p: (_int(p.get("year"), 9999), _int(p.get("month"), 0)))
                for p in group:
                    n += 1
                    self.accounted.add(id(p))
                    runs = self.citation(p, "journal_article" if sub["key"] == "case_report" else sub["key"])
                    if self.fmt.get("number_publications", True):
                        self.doc.numbered_entry(n, runs)
                    else:
                        self.doc.paragraph(runs, space_after=6)
        used = {p["category"] for p in pubs}
        if self.fmt.get("number_publications", True) and len(used) > 1:
            self.rep.info.append("Publications are numbered once through all subsections, in the order the official "
                                 "headings list them, oldest to newest within each subsection. This is intended; "
                                 "do not renumber by hand.")

    def simple_dated(self, key, section_name):
        self.heading(key)
        rows = []
        for it in self.cv.get(key, []):
            d, end = split_range(it.get("date"))
            s = self._date(d, section_name)
            label = (f"{s.my()} – {end if end != 'present' else ''}".rstrip() if s and end else (s.my() if s else ""))
            rows.append((s.idx() if s else 0, s, it, label))
        rows.sort(key=lambda r: r[0])
        if not rows:
            self.na()
        for _, s, it, label in rows:
            self.dated(label, self.bold_name(it.get("text", "")))

    def presentations(self):
        sec = self.sections["presentations"]
        self.heading("presentations")
        scopes = sec.get("scope_order", ["international", "national", "regional"])
        kept, untyped, no_scope = [], [], {}
        for it in self.cv.get("presentations", []):
            s = self._date(it.get("date"), "Presentations")
            label = f"{it.get('title', '')} – {it.get('meeting', '')}"
            if not self.in_window(s, s, "Presentations", label, "presentations"):
                self.accounted.add(id(it))
                continue
            for f in ("title", "meeting", "location"):
                if not has(it, f):
                    self.rep.must_fix("Presentations", f"{f.capitalize()} missing: {short(label)}")
            self.acronym_check("Presentations", it.get("meeting"), label)
            if it.get("type") not in [x["key"] for x in sec["subsections"]]:
                untyped.append(short(label, 60))
            kept.append((s.idx() if s else 0, s, it))
        if untyped:
            self.rep.please_check("Presentations", f"{len(untyped)} talk{'s do' if len(untyped) > 1 else ' does'} not "
                                  "say invited or submitted, so they are listed under Submitted; move any that were "
                                  "invited: " + "; ".join(untyped))
        for sub in sec["subsections"]:
            group = [r for r in kept if (r[2].get("type") or "submitted") == sub["key"]]
            if sub.get("optional") and not group:
                continue
            self.doc.heading(sub["title"], 2)
            if not group:
                self.na()
                continue
            for scope in scopes + [None]:
                sg = sorted([r for r in group if (r[2].get("scope") if r[2].get("scope") in scopes else None) == scope],
                            key=lambda r: r[0])
                if not sg:
                    continue
                self.doc.heading(scope.capitalize() if scope else "Scope not specified", 3)
                if scope is None:
                    for _, _, it in sg:
                        m = str(it.get("meeting") or "meeting not named").strip()
                        no_scope[m] = no_scope.get(m, 0) + 1
                for _, s, it in sg:
                    self.accounted.add(id(it))
                    runs = []
                    if has(it, "authors") and isinstance(it["authors"], list):
                        a_runs, _found = self.author_runs(it["authors"], it.get("mentee_authors"))
                        if it.get("_etal"):
                            a_runs += [", ", self.missing("all authors")]
                            self.rep.please_check("Presentations", "Author list ends with 'et al.'; give all authors: "
                                                  + short(it.get("title", "")))
                        runs += a_runs + [". "]
                    t = str(it.get("title", "")).strip().rstrip(".").strip()
                    if t:
                        t += "" if t.endswith(("?", "!")) else "."
                        runs.append((f"“{t}”", {"b": False}))
                    else:
                        runs.append(self.missing("title"))
                    runs.append(" ")
                    runs.append(it["meeting"] if has(it, "meeting") else self.missing("meeting"))
                    runs.append(", ")
                    runs.append(it["location"] if has(it, "location") else self.missing("location"))
                    runs.append(".")
                    if has(it, "role"):
                        runs.append(f" {it['role']}.")
                    if has(it, "published_in"):
                        runs.append(f" {str(it['published_in']).rstrip('.')}.")
                    if has(it, "doi"):
                        runs.append(f" doi:{cc.doi_norm(it['doi'])}.")
                    self.dated(s.my() if s else "", runs)
        if no_scope:
            n = sum(no_scope.values())
            parts = [f"{m} ({c})" for m, c in sorted(no_scope.items(), key=lambda x: (-x[1], x[0]))]
            more = f"; and {len(parts) - 10} more meetings" if len(parts) > 10 else ""
            self.rep.please_check("Presentations", f"{n} talk{'s have' if n > 1 else ' has'} no regional, national or "
                                  f"international scope, so {'they are' if n > 1 else 'it is'} under \"Scope not specified\". Give the scope once "
                                  "per meeting: " + "; ".join(parts[:10]) + more)

    # ---- grants -------------------------------------------------------------
    def grant_entry(self, g, section):
        s = self._date(g.get("start"), section)
        en, end_missing = self.end_of(g, section, False)
        if section == "Submitted Grants":
            end_missing = False
        label = f"{g.get('identifier', '')} {g.get('title', '')}".strip()
        required = self.fmt["grant_required_fields"]
        runs = []
        if has(g, "identifier"):
            runs.append((g["identifier"] + "   ", {"b": True}))
        runs.append((g.get("title") or "", {"b": True}) if has(g, "title") else self.missing("title"))
        if has(g, "description"):
            runs.append(f"\nDescription: {g['description']}")
        runs.append("\nSource/Agency: ")
        runs.append(g["agency"] if has(g, "agency") else self.missing("funding source"))
        self.acronym_check(section, g.get("agency"), label)
        if has(g, "pi"):
            runs.append(f"\nPrincipal Investigator: {g['pi']}")
        runs.append("\nRole: ")
        runs.append(g["role"] if has(g, "role") else self.missing("role"))
        role = str(g.get("role") or "").lower()
        if role and not re.search(r"\b(pi|principal investigator|contact pi|mpi)\b", role) and not has(g, "pi"):
            self.rep.please_check(section, f"Role is {g['role']}; add the principal investigator's name: {short(label)}")
        if has(g, "percent_credit"):
            runs.append(f"   Credit: {effort(g['percent_credit'])}")
        has_effort = has(g, "percent_effort") or has(g, "person_months")
        if has_effort or not g.get("clinical_trial"):
            runs.append("   Effort: ")
        if has(g, "percent_effort"):
            runs.append(effort(g["percent_effort"]))
        elif has(g, "person_months"):
            runs.append(f"{g['person_months']} person months")
        elif g.get("clinical_trial"):  # trials often carry no salary effort
            self.rep.please_check(section, f"Clinical trial with no effort stated; add it if the trial pays salary: {short(label)}")
        else:
            runs.append(self.missing("% effort or person months"))
        runs.append("\nCo-PIs: ")
        co = co_pi_names(g.get("co_pis"))
        if co:
            runs.append(", ".join(co))
        elif is_none_marker(g.get("co_pis")):
            runs.append("None")
        else:  # left out, null or [] all mean the source did not say
            runs.append(self.missing("co-PIs, or 'None'"))
            self.rep.must_fix(section, f"Co-PIs not stated (list them, or write None): {short(label)}")
        money_fields = ("total_amount", "direct_amount", "indirect_amount")
        unfunded_trial = g.get("clinical_trial") and not any(has(g, f) for f in money_fields)
        if unfunded_trial:  # a trial without a budget in the source: no amount line, a check instead
            self.rep.please_check(section, f"Clinical trial with no budget stated; add the amount if there is one: {short(label)}")
        else:
            runs.append("\nTotal award: ")
            runs.append(money(g.get("total_amount")) or self.missing("total amount"))
            # the split is printed when the format requires it or the source gives it (clinical only recommends it)
            if "direct_amount" in required or has(g, "direct_amount") or has(g, "indirect_amount"):
                runs.append(" (Direct: ")
                runs.append(money(g.get("direct_amount")) or self.missing("direct"))
                runs.append("; Indirect: ")
                runs.append(money(g.get("indirect_amount")) or self.missing("indirect"))
                runs.append(")")
        if has(g, "ua_amount") or has(g, "department_amount"):
            runs.append("\nTo University of Arizona: ")
            runs.append(money(g.get("ua_amount")) or self.missing("UA amount"))
            runs.append("   To department: ")
            runs.append(money(g.get("department_amount")) or self.missing("department amount"))
        if section == "Submitted Grants":
            st = {"unawarded": "Not funded"}.get(g.get("status") or "pending", (g.get("status") or "pending").capitalize())
            runs.append(f"\nStatus: {st}")
            if has(g, "submitted_date"):
                sd = self._date(g["submitted_date"], section)
                runs.append(f"   Submitted: {sd.my() if sd else g['submitted_date']}")
        self.check_range(s, en, section, label, future_ok=True)
        skip = {"category"} | ({"start", "end"} if section == "Submitted Grants" else set()) | \
            (set(money_fields) if unfunded_trial else set()) | ({"effort"} if g.get("clinical_trial") else set())
        present = lambda f: has(g, "percent_effort") or has(g, "person_months") if f == "effort" else has(g, f)
        miss = [{"total_amount": "total amount", "direct_amount": "direct amount",
                 "indirect_amount": "indirect amount"}.get(f, f.replace("_", " "))
                for f in required if f not in skip and not present(f)]
        if end_missing and "end" not in miss:
            miss.append("end date")
        if section != "Submitted Grants" and ((s and not s.m) or (en and not en.m)):
            self.rep.please_check(section, f"Month missing (Month/Year – Month/Year required): {short(label)}")
        nice = {"ua_amount": "amount to the University of Arizona", "department_amount": "amount to the department",
                "direct_amount": "direct amount", "indirect_amount": "indirect amount",
                "percent_credit": "% credit", "total_amount": "total amount"}
        rec = [nice.get(f, f.replace("_", " ")) for f in self.fmt.get("grant_recommended_fields", [])
               if not has(g, f) and not (unfunded_trial and f in money_fields)]
        if rec:
            self.rep.please_check(section, f"Add if known: {', '.join(rec)}: {short(label)}")
        if section == "Submitted Grants" and not (has(g, "start") and has(g, "end")):
            self.rep.please_check(section, f"Proposed project period not stated: {short(label)}")
        if miss:
            self.rep.must_fix(section, f"Missing {', '.join(miss)}: {short(label)}")
        if section == "Submitted Grants" and not (s and en):
            sd = self._date(g.get("submitted_date"), section)
            date_txt = f"Submitted {sd.my()}" if sd else "Submitted"
        else:
            date_txt = month_range(s, en, "present", end_missing=end_missing)
        self.accounted.add(id(g))
        self.dated(date_txt, runs)

    def grants(self, key, statuses, section):
        self.heading(key)
        cats = self.fmt["grant_categories"]
        cat_keys = [c["key"] for c in cats]
        kept = []
        for g in self.cv.get("grants", []):
            if (g.get("status") or "awarded") not in statuses:
                continue
            s, en = self._date(g.get("start"), section), self._date(g.get("end"), section)
            ref = s
            if section == "Submitted Grants" and has(g, "submitted_date"):
                ref = self._date(g["submitted_date"], section) or s
                en = ref
            label = f"{g.get('identifier', '')} {g.get('title', '')}".strip()
            if not self.in_window(ref, en, section, label, key):
                self.accounted.add(id(g))
                continue
            if g.get("category") not in cat_keys and not g.get("clinical_trial"):
                self.rep.must_fix(section, "Category (Federal/State/Industry/Private Foundation) missing; internal UA "
                                  f"funding has no official category, so ask Faculty Affairs: {short(label)}")
            kept.append((ref.idx() if ref else 0, g))
        if section == "Awarded Grants":
            unstated = [short(g.get("title", ""), 60) for _, g in kept if not g.get("status")]
            if unstated:
                self.rep.please_check(section, f"{len(unstated)} grant{'s do' if len(unstated) > 1 else ' does'} not say "
                                      "awarded or pending, so listed as awarded; correct any that were not: "
                                      + "; ".join(unstated))
        if section == "Submitted Grants" and "direct_amount" not in self.fmt["grant_required_fields"]:
            nf = [short(g.get("title", ""), 60) for _, g in kept if g.get("status") == "unawarded"]
            if nf:
                self.rep.please_check(section, "The clinical heading is Pending Grants and Contracts; confirm the office "
                                      "wants proposals that were not funded listed here: " + "; ".join(nf))
        if not kept:
            self.na()
            return
        def group_of(g):  # trials get their own sub-heading whatever the funding (office rule 2026-12-09)
            if g.get("clinical_trial"):
                return "clinical_trial"
            return g.get("category") if g.get("category") in cat_keys else None

        for c in cats + [{"key": "clinical_trial", "title": "Clinical Trials"}, {"key": None, "title": "Category not specified"}]:
            group = sorted([r for r in kept if group_of(r[1]) == c["key"]], key=lambda r: r[0])
            if not group:
                continue
            self.doc.heading(c["title"], 2)
            for _, g in group:
                self.grant_entry(g, section)

    # ---- collaborators ------------------------------------------------------
    @staticmethod
    def split_name(raw):
        raw = str(raw or "").strip()
        if "," in raw:
            last, first = [x.strip() for x in raw.split(",", 1)]
            return last, first
        parts = raw.split()
        if len(parts) >= 2 and re.fullmatch(r"[A-Z]{1,3}", parts[-1]):
            return " ".join(parts[:-1]), parts[-1]          # NLM: "Rivera JA"
        if len(parts) >= 2:
            return parts[-1], " ".join(parts[:-1])          # "Jordan A. Rivera"
        return raw, ""

    def collaborators(self):
        self.heading("collaborators")
        people = {}

        def add(last, first, inst, kind):
            k = (norm_name(last), (norm_name(first) or "?")[0])
            p = people.setdefault(k, {"last": last, "first": first, "inst": inst or "", "types": []})
            if len(first) > len(p["first"]):
                p["first"] = first
            if inst and not p["inst"]:
                p["inst"] = inst
            if any(t.startswith(kind) for t in p["types"]):
                return
            p["types"] = [t for t in p["types"] if not kind.startswith(t)] + [kind]

        for c in self.cv.get("collaborators", []):           # explicit, richest data
            add(str(c.get("last") or ""), str(c.get("first") or ""), c.get("institution"), c.get("type") or "Collaborator")
        for a in self.cv.get("advisors", []):
            add(str(a.get("last") or ""), str(a.get("first") or ""), a.get("institution"),
                a.get("relationship") or "Advisor/Mentor")
        for p in self.cv.get("publications", []):
            y = _int(p.get("year"), None)
            if y is None or D(y, _int(p.get("month"), 12) or 12).idx() < self.collab_floor:
                continue
            for a in p.get("authors") or []:
                if not isinstance(a, str) or not norm_name(a) or norm_name(a) in self.variants:
                    continue
                last, first = self.split_name(a)
                add(last, first, None, "Co-author")
            eds = [e for e in (p.get("editors") or []) if isinstance(e, str)]
            if any(norm_name(e) in self.variants for e in eds):  # a book the candidate edited
                for e in eds:
                    if norm_name(e) and norm_name(e) not in self.variants:
                        last, first = self.split_name(e)
                        add(last, first, None, "Co-editor")
        for t in self.cv.get("presentations", []):  # abstracts and talks with authors count too
            try:
                d = parse_date(t.get("date"))
            except ValueError:
                continue
            if not d or d.idx(12) < self.collab_floor:
                continue
            for a in t.get("authors") or []:
                if not isinstance(a, str) or not norm_name(a) or norm_name(a) in self.variants:
                    continue
                last, first = self.split_name(a)
                add(last, first, None, "Co-author")
        for g in self.cv.get("grants", []):
            try:
                en = parse_date(g.get("end")) or self.submission
            except ValueError:
                continue
            if en.idx(12) < self.collab_floor:
                continue
            for name in co_pi_names(g.get("co_pis")) + ([str(g["pi"])] if g.get("pi") else []):
                if norm_name(name) in self.variants:
                    continue
                last, first = self.split_name(name)
                add(last, first, None, "Grant collaborator")

        explicit = {(norm_name(c.get("last", "")), (norm_name(c.get("first", "")) or "?")[0])
                    for c in self.cv.get("collaborators", [])}
        rows = sorted(people.values(), key=lambda p: (p["last"].lower(), p["first"].lower()))
        if not rows:
            dossier = self.cv.get("dossier") or {}
            if dossier.get("collaborators_confirmed_none") is True:
                self.doc.paragraph([self.fmt["collaborators"].get("empty_statement", "N/A")])
                self.rep.info.append("The CV states there were no collaborators, because the user confirmed it.")
            else:  # never print a statement of fact above the signature without confirmation
                self.doc.paragraph([self.missing("collaborators from the last 60 months, or confirm there were none")])
                self.rep.must_fix("Collaborators", "No collaborators were found. List co-authors and grant collaborators "
                                  "from the last 60 months, or confirm there were none.")
            return
        self.doc.note(f"Co-authors (papers, abstracts and talks), co-editors and grant collaborators from the "
                      f"{self.fmt['collaborators']['window_months']} months before submission, plus lifetime advisors, "
                      "mentors and sponsors. Alphabetical by last name.")
        self.doc.table(["Last Name", "First Name", "Institution/Organization", "Type of Collaboration"],
                       [[p["last"], p["first"], p["inst"] or "—", "; ".join(p["types"])] for p in rows],
                       [1.3, 1.1, 2.2, 1.9])
        no_first = [p["last"] for p in rows if re.fullmatch(r"[A-Z.\s]{1,5}", p["first"] or "")]
        no_inst = [f"{p['last']} {p['first']}".strip() for p in rows if not p["inst"]]
        need = [p for p in rows if re.fullmatch(r"[A-Z.\s]{1,5}", p["first"] or "") or not p["inst"]]
        if need:
            names = ", ".join(f"{p['last']} {p['first']}".strip() for p in need[:30])
            more = f" and {len(need) - 30} more" if len(need) > 30 else ""
            self.rep.must_fix("Collaborators", f"{len(need)} collaborators need a first name or an institution "
                              f"({len(no_first)} have initials only, {len(no_inst)} have no institution): {names}{more}")
        self.rep.info.append(f"Collaborator table: {len(rows)} people ({len(rows) - len(explicit & set(people))} derived automatically from publications/grants).")

    def signature(self):
        self.heading("signature")
        ss = self.fmt["signed_statement"]
        track = self.cand.get("track") or next(iter(ss["text_by_track"]))
        text = ss["text_by_track"].get(track) or next(iter(ss["text_by_track"].values()))
        self.doc.paragraph([(ss["location_note"], {"i": True, "color": "595959", "hl": "yellow"})], keep_next=True)
        self.doc.paragraph([text], space_after=24, keep_next=True)
        self.doc.paragraph(["Signature: ________________________________        Date: ________________"], keep_next=True)
        self.doc.paragraph([self.cand.get("full_name", "")])
        if ss.get("confirm_note"):
            self.rep.info.append(f"Signed statement: {ss['confirm_note']}")
        if track not in ss["text_by_track"]:
            self.rep.please_check("Signed Statement", f"Track '{track}' has no statement in this format; the first available one was used.")

    # ---- run ----------------------------------------------------------------
    def build(self):
        self.contact()
        self.education()
        self.employment()
        self.honors()
        self.service()
        self.publications()
        for it in self.cv.get("other_scholarship", []):
            self.rep.must_fix("Other Scholarship", "'Other Scholarship' is not an official heading, so this item is not on "
                              "the CV. Say where it belongs (for example Work in Progress or Media): " + short(it.get("text", "")))
        self.simple_dated("work_in_progress", "Work in Progress")
        self.simple_dated("media", "Media")
        self.presentations()
        self.grants("grants_awarded", {"awarded"}, "Awarded Grants")
        self.grants("grants_submitted", {"pending", "unawarded", "submitted"}, "Submitted Grants")
        self.collaborators()
        self.signature()
        self.check_before_ua()
        self.check_inventory()
        for section, n in self.window_seen.items():
            gone = sum(1 for sec, _ in self.rep.excluded if sec == section)
            if n and gone == n:
                ws = D(self.window_start // 12, self.window_start % 12 + 1)
                self.rep.must_fix(section, f"All {n} items are dated before the time limit starts ({ws.my()}), so this "
                                  "section is empty. Check the current rank start date.")
        # Nothing leaves the CV silently: every item is shown or listed in the checklist.
        for key, section in (("publications", "Publications"), ("presentations", "Presentations"),
                             ("grants", "Grants"), ("employment", "Employment")):
            lost = [short(it.get("title") or it.get("meeting") or "", 70) for it in self.cv.get(key, [])
                    if id(it) not in self.accounted]
            if lost:
                self.rep.must_fix(section, f"{len(lost)} item{'s are' if len(lost) > 1 else ' is'} not on the CV and "
                                  "could not be placed; say where each belongs: " + "; ".join(lost))
        self.rep.info.append("Before you submit: move the signed statement to the end of the Candidate Statement "
                             "section of the dossier, delete the grey instruction line above it, and sign and date it.")
        tl = self.fmt["time_limit"]
        if not tl.get("max_years") and self.rank_start and self.submission.idx() - self.rank_start.idx() > 60:
            self.rep.please_check("Time limit", "The current rank started more than five years before submission, "
                                  "so this CV keeps every year in rank. Older guides capped it at five years and the 2026-27 "
                                  "career-track guide at 10; the clinical dossier gives no number. Confirm with Faculty Affairs.")
        if self.cv.get("publications") and not self.seen_candidate_in_pubs:
            self.rep.must_fix("Publications", "The candidate's name was not found in any author list, so it is not bolded. Say how the name "
                              "appears in author lists (for example 'Rivera JA').")
        return self.doc, self.rep


# --------------------------------------------------------------------------
# outputs
# --------------------------------------------------------------------------
def write_report(path, cv, fmt, b, rep):
    cand = b.cand
    lines = [f"# Review report: {cand.get('full_name') or 'Candidate'}", "",
             f"- **Format:** {fmt['label']}",
             f"- **Generated:** {today().isoformat()} by build_cv.py {__version__} (rules checked {fmt.get('rules_last_checked', '?')})",
             f"- **Submission month used:** {b.submission.my()}",
             f"- **Current rank:** {cand.get('current_rank') or '?'} since {b.rank_start.my() if b.rank_start else '?'}"]
    if b.window_start is not None:
        ws = D(b.window_start // 12, b.window_start % 12 + 1)
        names = ", ".join(fmt_s["title"] for fmt_s in fmt["sections"] if fmt_s["key"] in b.limited)
        lines.append(f"- **Time limit:** {names} include items from {ws.my()} onward. {fmt['time_limit']['description']}")
    n_check = len(cv.get("flags", [])) + len(rep.check)
    cite_glance, cite_lines = b.citation_summary()
    lines.append(f"- **At a glance:** {len(rep.must)} must fix; {n_check} to check (flagged plus please check); "
                 f"{len(rep.excluded)} left off for the time limit; {len(cv.get('not_on_cv', []))} moved off the CV"
                 + cite_glance)
    lines += ["", "A person must review the CV before it is submitted. Yellow highlights in the Word file mark gaps to fill.", ""]

    def block(title, items, fmt_item):
        out = [f"## {title} ({len(items)})", ""]
        out += [fmt_item(i) for i in items] or ["None."]
        return out + [""]

    lines += block("Must fix before submission", rep.must, lambda x: f"- **{x[0]}:** {x[1]}")
    model_flags = cv.get("flags", [])
    lines += block("Flagged while reading the original CV", model_flags,
                   lambda f: f"- **{f.get('section', '?')}:** {f.get('issue', '')}" + (f" ({short(f['item'])})" if f.get("item") else ""))
    lines += block("Please check", rep.check, lambda x: f"- **{x[0]}:** {x[1]}")
    lines += cite_lines
    lines += block("Left off the CV: outside the time limit", rep.excluded,
                   lambda x: f"- **{x[0]}:** {short(x[1], 120)}")
    lines += block("Not CV content: belongs in another dossier section", cv.get("not_on_cv", []),
                   lambda x: f"- **{x.get('category', 'Other')}** → {x.get('destination', 'Teaching Portfolio')}: {short(x.get('text', ''), 140)}")
    counts = {k: len(cv.get(k) or []) for k in ("education", "certifications", "employment", "honors", "service",
                                                "publications", "work_in_progress", "media", "presentations", "grants")}
    lines += ["## Item counts read from the original CV", "",
              "| Section | Items |", "|---|---|"] + [f"| {k.replace('_', ' ').title()} | {v} |" for k, v in counts.items()]
    lines += ["", "## Notes", ""] + [f"- {i}" for i in rep.info]
    lines += ["", "Rule sources: " + "; ".join(f"[{x['name']}]({x['url']})" for x in fmt.get("sources", []))]
    text = plain_number("\n".join(lines)) + "\n"
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return text


def _md_runs(text):
    """**bold** and [name](url) from the report, as docx runs."""
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1 (\2)", text)
    runs = []
    for i, part in enumerate(re.split(r"\*\*", text)):
        if part:
            runs.append((part, {"b": True}) if i % 2 else part)
    return runs or [""]


def write_report_docx(text, path, title):
    """The same report as a Word file, for people who cannot open .md files."""
    doc = Document(font="Arial", size_pt=11, footer_text=title, title=title)
    rows = []

    def flush():
        if rows:
            doc.table(rows[0], rows[1:], [3.5, 1.2])
            rows.clear()

    for line in text.splitlines():
        if line.startswith("|"):
            cells = [c.strip() for c in line.strip("|").split("|")]
            if not all(set(c) <= set("-: ") for c in cells):
                rows.append(cells)
            continue
        flush()
        if line.startswith("# "):
            doc.heading(line[2:], 1)
        elif line.startswith("## "):
            doc.heading(line[3:], 2)
        elif line.startswith("### "):
            doc.heading(line[4:], 3)
        elif line.startswith("- "):
            doc.paragraph(["\u2022", "\t"] + _md_runs(line[2:]), left_in=0.3, hanging_in=0.3, tab_in=0.3)
        elif line.strip():
            doc.paragraph(_md_runs(line))
    flush()
    doc.save(path)


def safe(s):
    """File-name-safe ASCII: Müller-Ñúñez -> Muller-Nunez."""
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^A-Za-z0-9 ._-]", "", s).strip().replace(" ", "_") or "Candidate"


def load_format(name):
    """Find formats/<name>.json next to the skill, or in a flat upload folder (ChatGPT, Gemini)."""
    for d in (FORMATS_DIR, os.path.join(HERE, "formats"), HERE, os.getcwd(), "/mnt/data", "/mnt/user-data/uploads"):
        path = os.path.join(d, f"{name}.json")
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                return json.load(f)
    sys.exit(f"Format file '{name}.json' not found. Put clinical.json / non_clinical.json in a formats/ "
             "folder next to scripts/, or in the same folder as build_cv.py.")


def build_template(fmt, out_dir):
    """Blank fill-in template: every heading, the rules, and a sample line."""
    p = fmt["page"]
    doc = Document(font=p["font"], size_pt=p["size_pt"], margins_in=p["margins_in"],
                   footer_text="Promotion Dossier CV Template", title=fmt["label"])
    dc = p.get("date_column_in", 1.6)
    ph = {"color": "808080"}
    doc.paragraph([("CURRICULUM VITAE", {"b": True})], align="center", space_after=2)
    doc.paragraph([("[Full Name, Degrees]", {"b": True, "size": p["size_pt"] + 3})], align="center", space_after=2)
    doc.paragraph([("[Current rank and track] · [Department] · [College of Medicine – Tucson] · [email] · [ORCID]", ph)], align="center")
    doc.note(f"Template for: {fmt['label']}. Rules transcribed from the official COM–Tucson documents "
             f"(checked {fmt.get('rules_last_checked')}); always confirm against the current version. "
             "All sections except Name & Contact are oldest to newest with dates at the left margin. "
             "If a section has nothing to list, write N/A or delete the heading.")
    samples = {
        "education": ("08/2000 – 05/2004", "[Degree], [Major field], [Institution, City, State]\nDegree awarded: [MM/YYYY]\nDissertation/Thesis: [Title] (Advisor: [Name])"),
        "certifications": ("[MM/YYYY]", "[Board certification or license], [Issuing board/state] ([status])"),
        "employment": ("07/2012 – present", "[Title], [Department], [Institution, City, State] ([shared/joint appointment, if any])"),
        "honors": ("[YYYY]", "[Award, visiting professorship, patent or Fellow designation], [Organization]"),
        "work_in_progress": ("[MM/YYYY]", "[Manuscript or creative work in progress]"),
        "media": ("[MM/YYYY]", "[Interview, exhibit, recording, web or patient-education material]"),
    }
    pub_samples = {
        "book": ". [Book title]. [Edition] ed. [City]: [Publisher]; [YYYY]. ISBN [ISBN]. (Scholarly work, not a textbook)",
        "chapter": ". [Chapter title]. In: [Editors], eds. [Book title]. [City]: [Publisher]; [YYYY]:[pages].",
        "journal_article": ". [Title]. [Journal name spelled out]. [YYYY];[Vol]([Issue]):[pages]. doi:[DOI]. PMID: [PMID].",
        "other_peer_reviewed": ". [Title]. [Venue or electronic source]. [YYYY]. [URL or DOI].",
        "non_peer_reviewed": ". [Title]. [Newsletter, magazine or other venue]. [YYYY].",
    }
    for s in fmt["sections"]:
        k = s["key"]
        if k in ("contact",):
            continue
        doc.heading(s["title"], 2 if s.get("parent") else 1)
        doc.note(s.get("guidance", ""))
        if k == "publications":
            marks = ["* substantially based on graduate-student work", "superscript o after a mentee co-author"]
            if fmt.get("mark_open_access"):
                marks.insert(0, "# open access")
            doc.note("Key: " + "; ".join(marks) + ".")
        if k in samples:
            doc.dated_entry(samples[k][0], [(samples[k][1], ph)], dc)
        elif k == "service":
            for sub in s["subsections"]:
                doc.heading(sub["title"], 2)
                doc.dated_entry("[2019 –]", [("[Role], [Committee or organization]", ph)], dc)
        elif k == "publications":
            doc.paragraph([("ORCID: [0000-0000-0000-0000]", ph)])
            for sub in s["subsections"]:
                doc.heading(sub["title"], 2)
                doc.heading("Published", 3)
                oa = [("# ", {"b": True})] if fmt.get("mark_open_access") else []
                doc.numbered_entry(1, oa + [("Author AB, ", ph), ("Candidate CD", {"b": True}), (", Mentee EF", ph), ("o", {"sup": True}),
                                            (pub_samples[sub["key"]], ph)])
                doc.heading("Accepted", 3)
                doc.numbered_entry(2, [("[All authors, candidate in bold]. [Title]. [Journal/Publisher]. Accepted for publication [YYYY].", ph)])
        elif k == "presentations":
            for sub in s["subsections"]:
                doc.heading(sub["title"] + (" (optional)" if sub["key"] == "abstract" else ""), 2)
                for scope in s.get("scope_order", []):
                    doc.heading(scope.capitalize(), 3)
                    doc.dated_entry("[MM/YYYY]", [("“[Presentation title].” [Group/meeting], [City, State/Country].", ph)], dc)
        elif k in ("grants_awarded", "grants_submitted"):
            for c in fmt["grant_categories"]:
                doc.heading(c["title"], 2)
                extra = "\nStatus: [Pending/Unawarded]   Submitted: [MM/YYYY]" if k == "grants_submitted" else ""
                share = "\nTo University of Arizona: [$]   To department: [$]" if "ua_amount" in fmt.get("grant_recommended_fields", []) else ""
                doc.dated_entry("[MM/YYYY – MM/YYYY]", [("[Grant number]   [Title]\nDescription: [1-2 lines if title is not descriptive]\n"
                                                         "Source/Agency: [Agency, spelled out]\nRole: [PI/Co-PI/Co-I]   Effort: [% or person months]\n"
                                                         "Co-PIs: [Names, or None]\nTotal award: [$] (Direct: [$]; Indirect: [$])" + share + extra, ph)], dc)
        elif k == "collaborators":
            doc.table(["Last Name", "First Name", "Institution/Organization", "Type of Collaboration"],
                      [["[Last]", "[First]", "[Institution]", "[Co-author / Grant collaborator / Advisor]"]], [1.5, 1.3, 2.4, 1.3])
        elif k == "signature":
            ss = fmt["signed_statement"]
            for text in dict.fromkeys(ss["text_by_track"].values()):
                doc.paragraph([text])
            doc.note(f"Wording from: {ss.get('source', 'official template')}. {ss.get('confirm_note', '')}")
            doc.paragraph(["Signature: ________________________________        Date: ________________"], space_before=12)
    fname = os.path.join(out_dir, f"COM-Tucson_CV_Template_{'Clinical' if fmt['id'] == 'clinical' else 'NonClinical'}.docx")
    doc.save(fname)
    return fname


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cv_json", nargs="?", help="extracted CV data (JSON)")
    ap.add_argument("--format", choices=["clinical", "non_clinical"], help="override dossier.format")
    ap.add_argument("--out", default=".", help="output folder")
    ap.add_argument("--template", choices=["clinical", "non_clinical"], help="write a blank template and exit")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)

    if a.template:
        print("Template written:", build_template(load_format(a.template), a.out))
        return
    if not a.cv_json:
        ap.error("give a CV JSON file, or --template")
    try:
        with open(a.cv_json, encoding="utf-8") as f:
            cv = json.load(f)
    except FileNotFoundError:
        sys.exit(f"File not found: {a.cv_json}")
    except json.JSONDecodeError as e:
        sys.exit(f"{a.cv_json} is not valid JSON (line {e.lineno}, column {e.colno}: {e.msg}). Fix it and run again.")
    if not isinstance(cv, dict):
        sys.exit("The JSON file must contain one object, as shown in references/cv_schema.md.")
    dossier = cv.get("dossier") if isinstance(cv.get("dossier"), dict) else {}
    fmt_name = a.format or dossier.get("format")
    if fmt_name not in ("clinical", "non_clinical"):
        sys.exit("Set dossier.format to 'clinical' or 'non_clinical' in the JSON, or pass --format.")
    fmt = load_format(fmt_name)
    b = Builder(cv, fmt)
    doc, rep = b.build()
    last = safe(b.split_name(re.sub(r",.*$", "", b.cand.get("full_name") or "Candidate"))[0])
    docx_path = os.path.join(a.out, f"{last}_COM-Tucson_CV_{'Clinical' if fmt_name == 'clinical' else 'NonClinical'}.docx")
    report_path = os.path.join(a.out, f"{last}_CV_review_report.md")
    doc.save(docx_path)
    text = write_report(report_path, cv, fmt, b, rep)
    report_docx = report_path[:-3] + ".docx"
    write_report_docx(text, report_docx, f"Review report: {b.cand.get('full_name') or 'Candidate'}")
    print(f"CV:     {docx_path}")
    print(f"Report: {report_docx} (for people)  and  {report_path} (for you to read)")
    for w in b.warnings:
        print("Note for you (not for the user):", w)
    print(f"Must fix: {len(rep.must)} | To check: {len(cv.get('flags', [])) + len(rep.check)} | "
          f"Excluded by time limit: {len(rep.excluded)} | Moved off CV: {len(cv.get('not_on_cv', []))}")


if __name__ == "__main__":
    main()
