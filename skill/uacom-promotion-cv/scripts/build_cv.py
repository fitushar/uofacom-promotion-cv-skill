#!/usr/bin/env python3
"""Build a UA College of Medicine - Tucson promotion-dossier CV (.docx).

Input is the structured CV data (JSON) that the AI extracts from a faculty
member's own CV; see references/cv_schema.md. The script does everything that
must be exact and repeatable: section order, oldest-to-newest sorting, the
time-in-rank limit, bolding the candidate's name, grant fields, the
collaborator table, and a review report listing everything a person must check.

Standard library only; runs anywhere Python 3.8+ runs.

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

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from docx_writer import Document  # noqa: E402

FORMATS_DIR = os.path.join(os.path.dirname(HERE), "formats")
MISSING = {"hl": "yellow"}
ONGOING = {"present", "current", "ongoing", "now", "to date", "-", ""}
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


def month_range(start, end, ongoing_label="present"):
    a = start.my() if start else "?"
    return f"{a} – {end.my() if end else ongoing_label}"


def year_range(start, end):
    if start and end and start.y == end.y:
        return f"{start.y}"
    if start and end:
        return f"{start.y}-{end.y}"
    if start:
        return f"{start.y} –"
    return ""


def money(v):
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


# --------------------------------------------------------------------------
# builder
# --------------------------------------------------------------------------
class Builder:
    def __init__(self, cv, fmt):
        self.cv, self.fmt = cv, fmt
        self.rep = Report()
        cand = cv.get("candidate", {})
        self.cand = cand
        name = cand.get("full_name", "Candidate")
        p = fmt["page"]
        self.dc = p.get("date_column_in", 1.6)
        self.doc = Document(font=p["font"], size_pt=p["size_pt"], margins_in=p["margins_in"],
                            footer_text=f"{name} – Promotion Dossier CV", title=f"{name} CV")
        self.variants = {norm_name(v) for v in cand.get("name_variants", []) + [name] if v}
        self.sections = {s["key"]: s for s in fmt["sections"]}
        self.seen_candidate_in_pubs = 0

        dossier = cv.get("dossier", {})
        today = datetime.date.today()
        self.submission = self._date(dossier.get("submission_date"), "dossier") or D(today.year, today.month)
        self.rank_start = self._date(cand.get("current_rank_start"), "candidate")
        tl = fmt["time_limit"]
        sub_idx = self.submission.idx()
        floor = sub_idx - 12 * tl["max_years"]
        if self.rank_start:
            self.window_start = max(self.rank_start.idx(), floor)
        else:
            self.window_start = None
            self.rep.must_fix("Candidate", "Start date of current rank is missing, so the time-in-rank limit "
                              "could not be applied to Service, Presentations and Grants. Add "
                              "candidate.current_rank_start (YYYY-MM) and rebuild.")
        self.collab_floor = sub_idx - fmt["collaborators"]["window_months"]

    # ---- helpers ---------------------------------------------------------
    def _date(self, v, section, what=""):
        try:
            return parse_date(v)
        except ValueError as e:
            self.rep.must_fix(section, f"{e} {what}".strip())
            return None

    def in_window(self, start, end, section, label):
        """Time-in-rank filter: keep items that overlap the window."""
        if self.window_start is None:
            return True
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
            self.doc.paragraph([line], align="center", space_after=0)
        if not c.get("full_name"):
            self.rep.must_fix("Name & Contact", "Candidate name is missing.")

    def education(self):
        self.heading("education")
        items = self.cv.get("education", [])
        rows = []
        for e in items:
            s, en = self._date(e.get("start"), "Education"), self._date(e.get("end"), "Education")
            if not s:
                self.rep.must_fix("Education", f"Start date missing: {short(e.get('degree') or e.get('institution') or '')}")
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
            self.doc.dated_entry(month_range(s, en), runs, self.dc)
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
            runs = [c.get("name", "")]
            if has(c, "issuer"):
                runs.append(f", {c['issuer']}")
            if has(c, "status"):
                runs.append(f" ({c['status']})")
            self.doc.dated_entry(date_txt, runs, self.dc)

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
        spans.sort()
        reach = None
        for a, b, label in spans:
            if reach is not None and a - reach > 2:
                self.rep.please_check("Education/Employment",
                                      f"Gap of about {a - reach} months before {short(label, 60)} "
                                      f"(guidelines ask for no gaps; add leave, training, etc.).")
            reach = b if reach is None else max(reach, b)

    def employment(self):
        self.heading("employment")
        rows = []
        for e in self.cv.get("employment", []):
            s, en = self._date(e.get("start"), "Employment"), self._date(e.get("end"), "Employment")
            rows.append((s.idx() if s else 0, s, en, e))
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
            self.doc.dated_entry(month_range(s, en), runs, self.dc)

    def honors(self):
        self.heading("honors")
        rows = []
        for h in self.cv.get("honors", []):
            s = self._date(h.get("date"), "Honors")
            rows.append((s.idx() if s else 0, s, h))
            if re.search(r"\bgrant\b", h.get("title", ""), re.I):
                self.rep.please_check("Honors", f"Looks like a grant; grants must not be listed under Honors: {short(h['title'])}")
        rows.sort(key=lambda r: r[0])
        if not rows:
            self.na()
        for _, s, h in rows:
            runs = [h.get("title", "")]
            if has(h, "organization"):
                runs.append(f", {h['organization']}")
            if has(h, "description"):
                runs.append(f". {h['description']}")
            self.doc.dated_entry(str(s.y) if s else "", runs, self.dc)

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
            if not self.in_window(s, en, "Service", label):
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
                self.doc.dated_entry(year_range(s, en), runs, self.dc)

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
        if p.get("grad_student_work"):
            runs.append(("* ", {"b": True}))
        authors = p.get("authors") or []
        label = short(p.get("title", ""))
        if authors:
            a_runs, found = self.author_runs(authors, p.get("mentee_authors"))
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
                    self.rep.please_check("Publications", f"Journal name looks abbreviated ('{journal}'); spell it out: {label}")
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
        elif cat == "journal_article" and not accepted:
            runs += [" ", ("[PMID not provided – add, or delete this note if not indexed in PubMed]", MISSING)]
            self.rep.please_check("Publications", f"PMID missing (required if indexed in PubMed): {label}")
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
            if p.get("category") not in keys:
                self.rep.please_check("Publications", f"Unknown category '{p.get('category')}', placed under Other: {short(p.get('title', ''))}")
                p["category"] = "other_peer_reviewed"
        for sub in sec["subsections"]:
            self.doc.heading(sub["title"], 2)
            items = [p for p in pubs if p["category"] == sub["key"]]
            if not items:
                self.na()
                continue
            for status, label in (("published", "Published"), ("accepted", "Accepted")):
                group = [p for p in items if (p.get("status") or "published") == status]
                if not group:
                    continue
                self.doc.heading(label, 3)
                group.sort(key=lambda p: (int(p.get("year") or 9999), int(p.get("month") or 0)))
                for p in group:
                    n += 1
                    runs = self.citation(p, sub["key"])
                    if self.fmt.get("number_publications", True):
                        self.doc.numbered_entry(n, runs)
                    else:
                        self.doc.paragraph(runs, space_after=6)

    def simple_dated(self, key, section_name):
        self.heading(key)
        rows = []
        for it in self.cv.get(key, []):
            s = self._date(it.get("date"), section_name)
            rows.append((s.idx() if s else 0, s, it))
        rows.sort(key=lambda r: r[0])
        if not rows:
            self.na()
        for _, s, it in rows:
            self.doc.dated_entry(s.my() if s else "", [it.get("text", "")], self.dc)

    def presentations(self):
        sec = self.sections["presentations"]
        self.heading("presentations")
        scopes = sec.get("scope_order", ["international", "national", "regional"])
        kept = []
        for it in self.cv.get("presentations", []):
            s = self._date(it.get("date"), "Presentations")
            label = f"{it.get('title', '')} – {it.get('meeting', '')}"
            if not self.in_window(s, s, "Presentations", label):
                continue
            for f in ("title", "meeting", "location"):
                if not has(it, f):
                    self.rep.must_fix("Presentations", f"{f.capitalize()} missing: {short(label)}")
            self.acronym_check("Presentations", it.get("meeting"), label)
            kept.append((s.idx() if s else 0, s, it))
        for sub in sec["subsections"]:
            group = [r for r in kept if (r[2].get("type") or "submitted") == sub["key"]]
            if sub["key"] == "abstract" and not group:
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
                    self.rep.please_check("Presentations", f"{len(sg)} presentation(s) have no regional/national/international scope.")
                for _, s, it in sg:
                    runs = [(f"“{it.get('title', '').strip()}”", {"b": False})]
                    runs.append(f". {it.get('meeting', '')}")
                    if has(it, "location"):
                        runs.append(f", {it['location']}")
                    runs.append(".")
                    if has(it, "role"):
                        runs.append(f" {it['role']}.")
                    self.doc.dated_entry(s.my() if s else "", runs, self.dc)

    # ---- grants -------------------------------------------------------------
    def grant_entry(self, g, section):
        s, en = self._date(g.get("start"), section), self._date(g.get("end"), section)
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
        runs.append("   Effort: ")
        runs.append(effort(g.get("percent_effort")) or self.missing("% effort"))
        runs.append("\nCo-PIs: ")
        if "co_pis" in g and g["co_pis"] is not None:
            runs.append(", ".join(g["co_pis"]) if g["co_pis"] else "None")
        else:
            runs.append(self.missing("co-PIs, or 'None'"))
            self.rep.must_fix(section, f"Co-PIs not stated (list them, or write None): {short(label)}")
        runs.append("\nTotal award: ")
        runs.append(money(g.get("total_amount")) or self.missing("total amount"))
        runs.append(" (Direct: ")
        runs.append(money(g.get("direct_amount")) or self.missing("direct"))
        runs.append("; Indirect: ")
        runs.append(money(g.get("indirect_amount")) or self.missing("indirect"))
        runs.append(")")
        if section == "Submitted Grants":
            st = (g.get("status") or "pending").capitalize()
            runs.append(f"\nStatus: {st}")
            if has(g, "submitted_date"):
                sd = self._date(g["submitted_date"], section)
                runs.append(f"   Submitted: {sd.my() if sd else g['submitted_date']}")
        skip = {"category"} | ({"start", "end"} if section == "Submitted Grants" else set())
        miss = [f for f in required if f not in skip and not has(g, f)]
        if section == "Submitted Grants" and not (has(g, "start") and has(g, "end")):
            self.rep.please_check(section, f"Proposed project period not stated: {short(label)}")
        if miss:
            self.rep.must_fix(section, f"Missing {', '.join(miss)}: {short(label)}")
        if section == "Submitted Grants" and not (s and en):
            sd = self._date(g.get("submitted_date"), section)
            date_txt = f"Submitted {sd.my()}" if sd else "Submitted"
        else:
            date_txt = month_range(s, en, "present")
        self.doc.dated_entry(date_txt, runs, self.dc)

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
            if not self.in_window(ref, en, section, label):
                continue
            if g.get("category") not in cat_keys:
                self.rep.must_fix(section, f"Category (Federal/State/Industry/Private Foundation) missing: {short(label)}")
            kept.append((ref.idx() if ref else 0, g))
        if not kept:
            self.na()
            return
        for c in cats + [{"key": None, "title": "Category not specified"}]:
            group = sorted([r for r in kept if (r[1].get("category") if r[1].get("category") in cat_keys else None) == c["key"]],
                           key=lambda r: r[0])
            if not group:
                continue
            self.doc.heading(c["title"], 2)
            for _, g in group:
                self.grant_entry(g, section)

    # ---- collaborators ------------------------------------------------------
    @staticmethod
    def split_name(raw):
        raw = raw.strip()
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
            add(c.get("last", ""), c.get("first", ""), c.get("institution"), c.get("type") or "Collaborator")
        for a in self.cv.get("advisors", []):
            add(a.get("last", ""), a.get("first", ""), a.get("institution"), a.get("relationship") or "Advisor/Mentor")
        for p in self.cv.get("publications", []):
            if not p.get("year"):
                continue
            if D(p["year"], p.get("month") or 12).idx() < self.collab_floor:
                continue
            for a in p.get("authors") or []:
                if norm_name(a) in self.variants:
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
            for name in (g.get("co_pis") or []) + ([g["pi"]] if g.get("pi") else []):
                if norm_name(name) in self.variants:
                    continue
                last, first = self.split_name(name)
                add(last, first, None, "Grant collaborator")

        explicit = {(norm_name(c.get("last", "")), (norm_name(c.get("first", "")) or "?")[0])
                    for c in self.cv.get("collaborators", [])}
        rows = sorted(people.values(), key=lambda p: (p["last"].lower(), p["first"].lower()))
        if not rows:
            self.na()
            return
        self.doc.note(f"Co-authors and grant collaborators from the {self.fmt['collaborators']['window_months']} months "
                      "before submission, plus lifetime advisors, mentors and sponsors. Alphabetical by last name.")
        self.doc.table(["Last Name", "First Name", "Institution/Organization", "Type of Collaboration"],
                       [[p["last"], p["first"], p["inst"] or "—", "; ".join(p["types"])] for p in rows],
                       [1.3, 1.1, 2.2, 1.9])
        no_first = [p["last"] for p in rows if re.fullmatch(r"[A-Z.\s]{1,5}", p["first"] or "")]
        no_inst = [f"{p['last']} {p['first']}".strip() for p in rows if not p["inst"]]
        if no_first:
            self.rep.please_check("Collaborators", f"{len(no_first)} people have initials only; add first names: {', '.join(no_first[:25])}")
        if no_inst:
            self.rep.please_check("Collaborators", f"{len(no_inst)} people have no institution: {', '.join(no_inst[:25])}")
        self.rep.info.append(f"Collaborator table: {len(rows)} people ({len(rows) - len(explicit & set(people))} derived automatically from publications/grants).")

    def signature(self):
        self.heading("signature")
        ss = self.fmt["signed_statement"]
        track = self.cand.get("track") or next(iter(ss["text_by_track"]))
        text = ss["text_by_track"].get(track) or next(iter(ss["text_by_track"].values()))
        self.doc.paragraph([(ss["location_note"], {"i": True, "color": "595959"})], keep_next=True)
        self.doc.paragraph([text], space_after=24, keep_next=True)
        self.doc.paragraph(["Signature: ________________________________        Date: ________________"], keep_next=True)
        self.doc.paragraph([self.cand.get("full_name", "")])
        if ss.get("replace_with_official_text"):
            self.rep.please_check("Signed Statement", "Replace the statement wording with the exact text from the current official dossier template for this track.")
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
        self.simple_dated("other_scholarship", "Other Scholarship")
        self.simple_dated("work_in_progress", "Work in Progress")
        self.simple_dated("media", "Media")
        self.presentations()
        self.grants("grants_awarded", {"awarded"}, "Awarded Grants")
        self.grants("grants_submitted", {"pending", "unawarded", "submitted"}, "Submitted Grants")
        self.collaborators()
        self.signature()
        if self.cv.get("publications") and not self.seen_candidate_in_pubs:
            self.rep.must_fix("Publications", "Candidate's name matched no author anywhere; add candidate.name_variants (e.g. 'Rivera JA').")
        return self.doc, self.rep


# --------------------------------------------------------------------------
# outputs
# --------------------------------------------------------------------------
def write_report(path, cv, fmt, b, rep):
    cand = cv.get("candidate", {})
    lines = [f"# Review report: {cand.get('full_name', 'Candidate')}", "",
             f"- **Format:** {fmt['label']}",
             f"- **Generated:** {datetime.date.today().isoformat()} (rules checked {fmt.get('rules_last_checked', '?')})",
             f"- **Submission date used:** {b.submission.my()}",
             f"- **Current rank:** {cand.get('current_rank', '?')} since {b.rank_start.my() if b.rank_start else '?'}"]
    if b.window_start is not None:
        ws = D(b.window_start // 12, b.window_start % 12 + 1)
        lines.append(f"- **Time-limited sections include items from:** {ws.my()} onward ({fmt['time_limit']['description']})")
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
    lines += block("Left off the CV: outside the time-in-rank window", rep.excluded,
                   lambda x: f"- **{x[0]}:** {short(x[1], 120)}")
    lines += block("Not CV content: belongs in another dossier section", cv.get("not_on_cv", []),
                   lambda x: f"- **{x.get('category', 'Other')}** → {x.get('destination', 'Teaching Portfolio')}: {short(x.get('text', ''), 140)}")
    counts = {k: len(cv.get(k, [])) for k in ("education", "certifications", "employment", "honors", "service",
                                              "publications", "other_scholarship", "work_in_progress", "media",
                                              "presentations", "grants")}
    lines += ["## Item counts read from the original CV", "",
              "| Section | Items |", "|---|---|"] + [f"| {k.replace('_', ' ').title()} | {v} |" for k, v in counts.items()]
    lines += [""] + [f"- {i}" for i in rep.info]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def safe(s):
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
    doc.note(f"Template for: {fmt['label']}. Rules transcribed from the official COM-Tucson guidelines "
             f"(checked {fmt.get('rules_last_checked')}); always confirm against the current version. "
             "All sections except Name & Contact are oldest to newest with dates at the left margin. "
             "If a section has nothing to list, write N/A or delete the heading.")
    samples = {
        "education": ("08/2000 – 05/2004", "[Degree], [Major field], [Institution, City, State]\nDegree awarded: [MM/YYYY]\nDissertation/Thesis: [Title] (Advisor: [Name])"),
        "certifications": ("[MM/YYYY]", "[Board certification or license], [Issuing board/state] ([status])"),
        "employment": ("07/2012 – present", "[Title], [Department], [Institution, City, State] ([shared/joint appointment, if any])"),
        "honors": ("[YYYY]", "[Award, visiting professorship, patent or Fellow designation], [Organization]"),
        "other_scholarship": ("[MM/YYYY]", "[Abstract, software, proceedings, curriculum, patent, pamphlet, research project]"),
        "work_in_progress": ("[MM/YYYY]", "[Manuscript or creative work in progress]"),
        "media": ("[MM/YYYY]", "[Interview, exhibit, recording, web or patient-education material]"),
    }
    pub_samples = {
        "book": ". [Book title]. [Edition] ed. [City]: [Publisher]; [YYYY]. ISBN [ISBN]. (Scholarly work, not a textbook)",
        "chapter": ". [Chapter title]. In: [Editors], eds. [Book title]. [City]: [Publisher]; [YYYY]:[pages].",
        "journal_article": ". [Title]. [Journal name spelled out]. [YYYY];[Vol]([Issue]):[pages]. doi:[DOI]. PMID: [PMID].",
        "other_peer_reviewed": ". [Title]. [Venue or electronic source]. [YYYY]. [URL or DOI].",
    }
    for s in fmt["sections"]:
        k = s["key"]
        if k in ("contact",):
            continue
        doc.heading(s["title"], 2 if s.get("parent") else 1)
        doc.note(s.get("guidance", ""))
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
                doc.numbered_entry(1, [("Author AB, ", ph), ("Candidate CD", {"b": True}), (", Mentee EF", ph), ("o", {"sup": True}),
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
                doc.dated_entry("MM/YYYY–MM/YYYY", [("[Grant number]   [Title]\nDescription: [1-2 lines if title is not descriptive]\n"
                                                         "Source/Agency: [Agency, spelled out]\nRole: [PI/Co-PI/Co-I]   Effort: [%]\n"
                                                         "Co-PIs: [Names, or None]\nTotal award: [$] (Direct: [$]; Indirect: [$])" + extra, ph)], dc)
        elif k == "collaborators":
            doc.table(["Last Name", "First Name", "Institution/Organization", "Type of Collaboration"],
                      [["[Last]", "[First]", "[Institution]", "[Co-author / Grant collaborator / Advisor]"]], [1.5, 1.3, 2.4, 1.3])
        elif k == "signature":
            for track, text in fmt["signed_statement"]["text_by_track"].items():
                doc.paragraph([(f"[{track.capitalize()} track wording, replace with the official text] ", {"b": True}), (text, ph)])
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
    with open(a.cv_json, encoding="utf-8") as f:
        cv = json.load(f)
    fmt_name = a.format or cv.get("dossier", {}).get("format")
    if fmt_name not in ("clinical", "non_clinical"):
        sys.exit("Set dossier.format to 'clinical' or 'non_clinical' in the JSON, or pass --format.")
    fmt = load_format(fmt_name)
    b = Builder(cv, fmt)
    doc, rep = b.build()
    last = safe(b.split_name(re.sub(r",.*$", "", cv.get("candidate", {}).get("full_name", "Candidate")))[0])
    docx_path = os.path.join(a.out, f"{last}_COM-Tucson_CV_{'Clinical' if fmt_name == 'clinical' else 'NonClinical'}.docx")
    report_path = os.path.join(a.out, f"{last}_CV_review_report.md")
    doc.save(docx_path)
    write_report(report_path, cv, fmt, b, rep)
    print(f"CV:     {docx_path}")
    print(f"Report: {report_path}")
    print(f"Must fix: {len(rep.must)} | Flagged while reading: {len(cv.get('flags', []))} | "
          f"Please check: {len(rep.check)} | Excluded by time limit: {len(rep.excluded)} | "
          f"Moved off CV: {len(cv.get('not_on_cv', []))}")


if __name__ == "__main__":
    main()
