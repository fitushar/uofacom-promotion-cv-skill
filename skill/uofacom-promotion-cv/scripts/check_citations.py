#!/usr/bin/env python3
"""Citation check for the UA COM–Tucson promotion CV skill. Standard library only.

Two jobs.

1. Matching (used by build_cv.py, no network). Each publication or presentation in cv.json
   may carry a "check" block: where the AI searched and the record it found for that work
   (copied from PubMed, Europe PMC, Crossref, the publisher's or meeting's page, or a finder
   such as Google Scholar or OpenAlex). decide() compares the CV item with that record and
   returns a status and the field corrections to apply. Corrections are applied only when
   the match is certain and the record comes from an authoritative source; everything else
   is reported for a person to check.

2. Lookup (command line). Where this computer can reach the internet:
       python check_citations.py cv.json
   searches PubMed, Europe PMC and Crossref (and OpenAlex to find a DOI) for every
   publication and published abstract that has no record yet, and writes what it found into
   each item's "check" block. Only the title, DOI, PMID, first author's surname, journal
   name and year are sent.
   If the internet cannot be reached it says so and changes nothing: then use the chat app's
   own web search, as SKILL.md describes.
"""
import difflib
import json
import os
import re
import signal
import sys
import time
import unicodedata
import urllib.parse
import urllib.request

__version__ = "1.5.0"

# Records from these may correct a citation (the "source" label the AI copies into the check block).
AUTHORITATIVE = {"pubmed", "europe pmc", "europepmc", "crossref", "doi", "publisher", "journal website",
                 "meeting website", "meeting program", "abstract archive"}
# Finders only help locate the work: a record from one is "unconfirmed" at most.
FINDERS = {"openalex", "semantic scholar", "google scholar", "researchgate", "web search", "other"}
# Web hosts that belong to finders. A record labelled with an authoritative source but linked to one of
# these hosts is treated as a finder record.
FINDER_HOSTS = ("scholar.google", "semanticscholar.org", "openalex.org", "researchgate.net", "academia.edu",
                "bing.com", "google.com", "duckduckgo.com", "scite.ai", "connectedpapers.com")
# Hosts each authoritative label may link to; labels not listed (publisher, journal or meeting pages)
# may link anywhere except a finder host.
SOURCE_HOSTS = {"pubmed": ("ncbi.nlm.nih.gov",), "europe pmc": ("europepmc.org", "ebi.ac.uk"),
                "europepmc": ("europepmc.org", "ebi.ac.uk"), "crossref": ("crossref.org", "doi.org"),
                "doi": ("doi.org",)}
# Surname particles that stay with the family name ("van der Berg H").
PARTICLES = {"van", "von", "de", "da", "del", "della", "der", "di", "du", "le", "la", "dos", "das", "ten", "ter", "st"}
PREPRINT_VENUES = ("medrxiv", "biorxiv", "arxiv", "research square", "ssrn", "preprints.org", "techrxiv", "chemrxiv")
# A journal or meeting name that looks abbreviated (a full name from the record is preferred).
ABBREV_RE = re.compile(r"\.|\b(J|Am|Coll|Radiol|Med|Clin|Int|Res|Eur|Nucl|Assoc)\b")
# Words kept lower case inside a title-cased journal name.
SMALL = {"a", "an", "and", "as", "at", "by", "for", "from", "in", "of", "on", "or", "the", "to", "with", "und", "et"}
# Group authors ("NLST Research Team", "ACRIN 6698 Investigators") are kept exactly as written.
GROUP_RE = re.compile(r"\b(group|team|consortium|investigators|collaborat\w*|committee|network|society|trial|"
                      r"study|working|association|alliance|initiative|council|panel|members|registry)\b", re.I)
ETAL_RE = re.compile(r"^\s*(et\.?\s*al\.?|and others|others)\s*$", re.I)
# A leading all-capitals short title ("AJNR. American journal of ...") is dropped; "Radiology. Artificial
# intelligence" keeps its first word because that is the journal's full name.
LEAD_ABBR = re.compile(r"^[A-Z]{2,8}\.\s+(?=[A-Z])")


# --------------------------------------------------------------------------
# normalising
# --------------------------------------------------------------------------
def norm_text(s):
    s = unicodedata.normalize("NFKD", str(s or ""))
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"<[^>]+>", " ", s).lower().replace("&amp;", " and ").replace("&", " and ")
    return " ".join(re.sub(r"[^a-z0-9]+", " ", s).split())


ABSTRACT_NO = re.compile(r"^(?:abstract|poster|e?poster|oral)\s*(?:no|number)?\s*[a-z]?\d+[a-z]?\s+")


def title_text(s):
    """norm_text without a journal's abstract label, e.g. 'Abstract No. 124 Title' (JVIR meeting abstracts)."""
    return ABSTRACT_NO.sub("", norm_text(s))


def same_title(a, b):
    return bool(title_text(a)) and title_text(a) == title_text(b)


def title_similarity(a, b):
    a, b = title_text(a), title_text(b)
    return difflib.SequenceMatcher(None, a, b).ratio() if a and b else 0.0


def doi_norm(v):
    v = str(v or "").strip().lower()
    v = re.sub(r"^(https?://)?(dx\.)?doi\.org/", "", v)
    return re.sub(r"^doi:\s*", "", v).rstrip(".")


def pmid_norm(v):
    m = re.search(r"\d+", str(v or ""))
    return m.group(0) if m else ""


def year_of(v):
    m = re.search(r"(19|20)\d\d", str(v or ""))
    return int(m.group(0)) if m else None


def expand_pages(p):
    """'780-7' -> '780-787' (PubMed shortens page ranges); article numbers are kept."""
    p = str(p or "").strip().replace("–", "-").replace("—", "-")
    m = re.fullmatch(r"([A-Za-z]?)(\d+)\s*-\s*([A-Za-z]?)(\d+)", p)
    if not m:
        return p
    pre, a, pre2, b = m.groups()
    if len(b) < len(a):
        b = a[:len(a) - len(b)] + b
    return f"{pre}{a}-{pre2 or pre}{b}"


DEGREES = {"md", "do", "phd", "ms", "msc", "mph", "mba", "mbbs", "rn", "facr", "frcpc", "fasnr", "bs", "ba", "ma",
           "drph", "scd", "jd", "pharmd", "dds", "dmd", "facs", "facp", "mhs", "mpp", "mscr", "jr", "sr", "ii", "iii"}


def _initials(given):
    parts = [x for x in re.split(r"[\s.\-]+", given or "") if x]
    return "".join(x if (x.isupper() and len(x) <= 3) else x[0].upper() for x in parts if x[0].isalpha())


def _strip_degrees(s):
    while "," in s:
        head, tail = s.rsplit(",", 1)
        if tail.strip() and all(t.lower().strip(".") in DEGREES for t in tail.replace(".", " ").split()):
            s = head
        else:
            break
    return s.strip()


def to_nlm(a):
    """Any author form -> NLM 'Family GI'. Dicts may be {'family','given'} or {'name'}."""
    if isinstance(a, dict):
        fam, giv = a.get("family") or a.get("last") or "", a.get("given") or a.get("first") or ""
        if not fam and a.get("name"):
            return to_nlm(a["name"])
        return f"{fam.strip()} {_initials(giv)}".strip()
    s = _strip_degrees(" ".join(str(a or "").replace("*", "").split()).strip(" ,;."))
    if not s or ETAL_RE.match(s):
        return ""
    if GROUP_RE.search(s) and len(s.split()) >= 2:
        return s
    m = re.fullmatch(r"(.+?),?\s+(Jr|Sr|2nd|3rd|4th|II|III|IV)\.?", s)
    if m:  # "Armato SG 3rd", "Samuel G. Armato III" -> keep the suffix after the initials
        return f"{to_nlm(m.group(1))} {m.group(2)}"
    if re.fullmatch(r"[^\s,]+(?:[ '\-][^\s,]+)*\s[A-Z]{1,4}", s) and not re.search(r"[a-z]\.\s", s):
        return s  # already NLM, e.g. "Rivera JA", "van der Berg H"
    if "," in s:  # "Rivera, Jordan A."
        fam, giv = s.split(",", 1)
        return f"{fam.strip()} {_initials(giv)}".strip()
    toks = s.split()
    i = len(toks) - 1
    while i > 0 and toks[i - 1].lower() in PARTICLES:
        i -= 1
    fam, giv = " ".join(toks[i:]), " ".join(toks[:i])
    return f"{fam} {_initials(giv)}".strip()


def is_group(a):
    s = a if isinstance(a, str) else (a.get("name") or "" if isinstance(a, dict) else "")
    return bool(GROUP_RE.search(s or "")) and len(str(s).split()) >= 2


def initials(a):
    """Initials of an NLM name ("Rivera JA" -> "JA"), or ""."""
    if is_group(a):
        return ""
    n = re.sub(r"\s+(Jr|Sr|2nd|3rd|4th|II|III|IV)$", "", to_nlm(a))
    parts = n.split()
    return parts[-1] if len(parts) > 1 and re.fullmatch(r"[A-Z]{1,4}", parts[-1]) else ""


def initials_fit(a, b):
    """Same first initial, or one of them has none."""
    x, y = initials(a), initials(b)
    return not x or not y or x[0] == y[0]


def journal_match(a, b):
    """Same journal: equal keys, or one name is an abbreviation of the other ("AJR Am J Roentgenol" and
    "AJR. American journal of roentgenology")."""
    # PubMed adds the place to some names: "Abdominal radiology (New York)", "Life (Basel, Switzerland)".
    a, b = (re.sub(r"\s*\([^)]*\)\s*$", "", str(x or "")).strip() for x in (a, b))
    ka, kb = journal_key(a), journal_key(b)
    if not ka or not kb:
        return True
    if ka == kb:
        return True
    lead = re.compile(r"^\s*(?:the\s+)?([A-Z]{2,8})\.?\s+", re.I)
    la, lb = lead.match(str(a or "")), lead.match(str(b or ""))
    same_lead = bool(la and lb and la.group(1) == lb.group(1) and la.group(1).isupper())

    def words(j):
        j = re.sub(r"^\s*the\s+", "", str(j or ""), flags=re.I)
        if same_lead:   # "AJNR Am J Neuroradiol" and "AJNR. American journal of neuroradiology"
            j = re.sub(r"^[A-Z]{2,8}\.?\s+", "", j)
        j = re.sub(r"\s+:\s+.*$", "", j)   # "... : JACR"
        keep_a = bool(re.search(r"\bU\.?\s?S\.?\s?A\b", j))   # "U S A" keeps its A
        return [t for t in norm_text(j).split() if t not in SMALL or (t == "a" and keep_a)]

    def abbr(short, full):  # "natl" in "national": same first letter, letters in order
        it = iter(full)
        return short[0] == full[0] and all(ch in it for ch in short)

    ta, tb = words(a), words(b)
    # Word for word, each abbreviated word taken from its full word ("N Engl J Med", "Proc Natl Acad Sci U S A").
    if ta and len(ta) == len(tb) and all(abbr(x, y) or abbr(y, x) for x, y in zip(ta, tb)):
        return True
    return difflib.SequenceMatcher(None, ka, kb).ratio() >= 0.9


def meeting_match(a, b):
    """Same meeting: similar names, or one is the acronym of the other ("RSNA 2023")."""
    if journal_match(a, b) or title_similarity(a, b) >= 0.6:
        return True
    for x, y in ((a, b), (b, a)):
        m = re.fullmatch(r"\s*([A-Z]{2,8})(?:\s*'?\d{2,4})?\s*", str(x or ""))
        if m:
            caps = "".join(w[0] for w in norm_text(y).split() if w not in SMALL)
            if caps.startswith(m.group(1).lower()):
                return True
    return False


def host_of(url):
    try:
        return urllib.parse.urlparse(str(url)).netloc.lower()
    except ValueError:
        return ""


def surname(a):
    if is_group(a):
        return norm_text(a if isinstance(a, str) else a.get("name"))
    n = re.sub(r"\s+(Jr|Sr|2nd|3rd|4th|II|III|IV)$", "", to_nlm(a))
    parts = n.split()
    if len(parts) > 1 and re.fullmatch(r"[A-Z]{1,4}", parts[-1]):
        parts = parts[:-1]
    return norm_text(" ".join(parts))


def journal_key(j):
    j = re.sub(r"^\s*the\s+", "", str(j or ""), flags=re.I)
    j = LEAD_ABBR.sub("", j)   # "AJNR. American journal of ..." -> "American journal of ..."
    return norm_text(j.split(":")[0] if len(j.split(":")[0]) > 12 else j)


def two_years(*dates):
    """Year to cite and the other year: PubMed cites the later of the print and online dates."""
    ys = sorted({y for y in (year_of(d) for d in dates) if y})
    if not ys:
        return None, None
    return ys[-1], (ys[0] if len(ys) > 1 else None)


def nice_journal(j):
    """PubMed's full names come in sentence case ('American journal of neuroradiology')."""
    j = re.sub(r"[\u00ae\u2122]", "", str(j or ""))
    j = LEAD_ABBR.sub("", j.strip()).strip().rstrip(".")
    j = re.sub(r"\s+:\s+[A-Z][A-Za-z.&\- ]{0,20}$", "", j)   # "... : JACR"
    words = j.split()
    lower = [w for w in words[1:] if w.isalpha() and w.islower()]
    if words and len(lower) >= max(1, (len(words) - 1) // 2):
        j = " ".join(w if (i and w.lower() in SMALL) or not w.isalpha() or not w.islower()
                     else w[0].upper() + w[1:] for i, w in enumerate(words))
    return j


def looks_abbreviated(j):
    return bool(ABBREV_RE.search(str(j or "")))


def record_kind(rec):
    t = norm_text(rec.get("type"))
    title = norm_text(rec.get("title"))
    venue = norm_text(rec.get("journal") or rec.get("venue"))
    if re.match(r"(erratum|correction|corrigendum|retraction|notice of retraction|expression of concern)\b", title) \
            or any(w in t for w in ("erratum", "correction", "corrigendum", "retraction")):
        return "erratum"
    if "preprint" in t or "posted content" in t or doi_norm(rec.get("doi")).startswith("10.1101/") \
            or any(v in venue for v in PREPRINT_VENUES):
        return "preprint"
    if "abstract" in t or "meeting" in t or "congress" in t or "supplement" in t:
        return "abstract"
    if "chapter" in t:
        return "chapter"
    if t in ("book", "monograph", "edited book"):
        return "book"
    if "proceedings" in t or "conference paper" in t:
        return "proceedings"
    if "article" in t or "review" in t or "letter" in t or "editorial" in t:
        return "article"
    return "unknown"


def source_key(rec):
    return norm_text(rec.get("source"))


def link_of(rec):
    if rec.get("url"):
        return str(rec["url"])
    if pmid_norm(rec.get("pmid")):
        return f"https://pubmed.ncbi.nlm.nih.gov/{pmid_norm(rec['pmid'])}/"
    if doi_norm(rec.get("doi")):
        return f"https://doi.org/{doi_norm(rec['doi'])}"
    return ""


# --------------------------------------------------------------------------
# deciding
# --------------------------------------------------------------------------
TYPE_OK = {
    "journal_article": {"article", "unknown"},
    "chapter": {"chapter", "unknown"},
    "book": {"book", "unknown"},
    "other_peer_reviewed": {"article", "proceedings", "unknown", "chapter", "abstract"},
    "non_peer_reviewed": {"article", "proceedings", "unknown"},
    "presentation": {"abstract", "unknown", "proceedings", "article"},
}


def author_change(old, new):
    """Short old and new text for an author-list change that names the positions that differ."""
    if not old:
        return "", ", ".join(new[:3]) + (f" … ({len(new)} names)" if len(new) > 3 else "")
    diffs = [i for i in range(max(len(old), len(new)))
             if i >= len(old) or i >= len(new) or norm_text(old[i]) != norm_text(new[i])]
    shown = diffs[:4]
    o = "; ".join(f"#{i + 1} {old[i] if i < len(old) else '(none)'}" for i in shown)
    n = "; ".join(f"#{i + 1} {new[i] if i < len(new) else '(none)'}" for i in shown)
    more = f" (+{len(diffs) - 4} more)" if len(diffs) > 4 else ""
    if len(old) != len(new):
        o += f" [{len(old)} names]"
        n += f" [{len(new)} names]"
    return o + more, n + more


def decide(item, kind, variants=()):
    """Compare one CV item with the record in its check block.

    kind: the publication category, or "presentation". variants: the candidate's author strings.
    Returns {"status", "changes": [(field, old, new)], "new": {field: value}, "notes": [...],
             "source", "link", "extra_variants": [...], "mentees": [...] or None}.
    Status: corrected, matched (certain, authoritative), unconfirmed (certain but from a finder,
    or no link), possible (not certain: nothing applied), not_found, not_checked.
    """
    chk = item.get("check") if isinstance(item.get("check"), dict) else None
    out = {"status": "not_checked", "changes": [], "new": {}, "notes": [], "source": "", "link": "",
           "extra_variants": [], "mentees": None}
    if chk is None:
        return out
    rec = chk.get("record") if isinstance(chk.get("record"), dict) else None
    searched = chk.get("searched") or []
    if not rec:
        out["status"] = "not_found" if searched else "not_checked"
        return out
    out["source"], out["link"] = str(rec.get("source") or "unnamed source"), link_of(rec)
    rkind = record_kind(rec)
    if rkind == "erratum":
        out["status"] = "not_found"
        out["notes"].append("the record found is an erratum or correction notice, not the work itself")
        return out

    sim = title_similarity(item.get("title"), rec.get("title"))
    t_same = same_title(item.get("title"), rec.get("title"))
    iy = year_of(item.get("year") or item.get("date"))
    ry = year_of(rec.get("year") or rec.get("date"))
    oy = year_of(rec.get("other_year"))
    y_ok = iy is None or ry is None or abs(iy - ry) <= 1 or (oy is not None and abs(iy - oy) <= 1)
    rec_authors = [to_nlm(a) for a in (rec.get("authors") or []) if to_nlm(a)]
    item_authors = [a for a in (item.get("authors") or []) if isinstance(a, str) and not ETAL_RE.match(a)]
    fa_ok = True
    if item_authors and rec_authors:
        fa_ok = surname(item_authors[0]) == surname(rec_authors[0])
    variants = [v for v in variants if surname(v)]
    # A co-author who only shares the candidate's surname (other first initial) is not the candidate.
    cand_hits = [a for a in rec_authors if any(surname(a) == surname(v) and initials_fit(a, v) for v in variants)]
    cand_ok = bool(cand_hits) if rec_authors else (kind == "presentation")
    type_ok = rkind in TYPE_OK.get(kind, {"unknown"})
    id_match = bool((doi_norm(rec.get("doi")) and doi_norm(rec.get("doi")) == doi_norm(item.get("doi"))) or
                    (pmid_norm(rec.get("pmid")) and pmid_norm(rec.get("pmid")) == pmid_norm(item.get("pmid"))))
    rec_journal = rec.get("journal") or rec.get("venue")

    problems = []
    if not t_same:
        problems.append("title differs")
    if not y_ok:
        problems.append(f"year {ry} vs {iy}")
    if not fa_ok:
        problems.append("first author differs")
    if not cand_ok:
        problems.append("candidate not in the record's author list" if rec_authors else "record has no author list")
    if not type_ok:
        problems.append({"preprint": "the record is a preprint, not the published version",
                         "abstract": "the record is a meeting abstract, not the full paper"}.get(
            rkind, f"the record is a {rkind}, but the CV lists a {kind.replace('_', ' ')}"))
    ij = str(item.get("journal") or item.get("venue") or "").strip()
    # An all-capitals short name ("CVIR") cannot be compared letter by letter, so it does not count against.
    if kind != "presentation" and not id_match and rec_journal and not re.fullmatch(r"[A-Z]{2,8}", ij) and \
            not journal_match(ij, rec_journal):
        problems.append("journal differs")
    if kind == "presentation":
        if not rec_authors and not id_match:
            # No author list to show it is the candidate's: the meeting must agree as well as the title and year.
            rm = rec.get("meeting") or rec_journal
            if not item.get("meeting") or not rm or not meeting_match(item.get("meeting"), rm):
                problems.append("record has no author list and the meeting does not agree")
        if rkind == "article" and not id_match:
            # A full paper with the talk's title is usually the later article, not the abstract.
            pub = item.get("published_in")
            supp = re.search(r"suppl|supplement|abstract", " ".join(str(rec.get(f) or "") for f in
                                                                    ("volume", "issue", "pages", "journal", "venue")), re.I) \
                or re.match(r"\s*S\d", str(rec.get("pages") or ""))   # supplement pages ("S58")
            # A society's meeting abstracts often appear in its own journal ("Society of Interventional Radiology"
            # in the "Journal of Vascular and Interventional Radiology"): two specific shared words count.
            generic = SMALL | {"journal", "research", "society", "annual", "meeting", "american", "international",
                               "association", "college", "congress", "medical", "medicine", "scientific", "national",
                               "current", "sessions", "conference", "symposium", "assembly", "world", "academy"}
            shared = (set(norm_text(item.get("meeting")).split()) & set(norm_text(rec_journal).split())) - generic
            if not supp and len(shared) < 2 and not (pub and rec_journal and journal_match(pub, rec_journal)):
                problems.append("the record is a full article, not the meeting abstract")
    if problems:
        by_ajy = rec.get("matched_by") == "first author, journal, year" and problems == ["title differs"]
        # A different title without the candidate's name, plus another year or first author: another work.
        other_work = bool(rec_authors) and not cand_ok and not t_same and (not y_ok or not fa_ok)
        out["status"] = "possible" if (sim >= 0.8 or t_same or by_ajy) and not other_work else "not_found"
        out["notes"] += problems
        if by_ajy:
            out["notes"].append("found by first author, journal and year; the CV title may be an earlier title")
        out["problems"] = problems
        return out

    authoritative = source_key(rec) in AUTHORITATIVE and bool(out["link"] or doi_norm(rec.get("doi")) or pmid_norm(rec.get("pmid")))
    host = host_of(rec.get("url")) if rec.get("url") else ""
    host_ok = not host or (not any(h in host for h in FINDER_HOSTS) and
                           (source_key(rec) not in SOURCE_HOSTS or any(h in host for h in SOURCE_HOSTS[source_key(rec)])))
    if not authoritative or not host_ok:
        out["status"] = "unconfirmed"
        out["notes"].append("found only in a finder (confirm it in PubMed, Crossref or on the journal's page)"
                            if source_key(rec) not in AUTHORITATIVE else
                            f"the link ({host}) is not on the {rec.get('source')} site" if not host_ok else
                            "no link or identifier was recorded")
        return out

    ch, new = out["changes"], out["new"]

    def put(field, old, value, label=None):
        new[field] = value
        ch.append((label or field, old, value))

    if kind == "presentation":
        for f in ("location", "doi", "published_in"):
            rv = rec.get(f)
            if rv and str(rv).strip() and norm_text(rv) != norm_text(item.get(f)):
                put(f, item.get(f) or "", doi_norm(rv) if f == "doi" else str(rv).strip())
        if rec.get("meeting") and (not item.get("meeting") or looks_abbreviated(item.get("meeting"))
                                    or re.fullmatch(r"[A-Z]{2,8}( \d{4})?", str(item.get("meeting")).strip())):
            if norm_text(rec["meeting"]) != norm_text(item.get("meeting")):
                put("meeting", item.get("meeting") or "", str(rec["meeting"]).strip())
        rd = str(rec.get("date") or "").strip()
        if re.fullmatch(r"\d{4}(-\d\d)?", rd) and rd != str(item.get("date") or "") and \
                (not item.get("date") or len(rd) >= len(str(item.get("date")))):
            put("date", item.get("date") or "", rd)
    else:
        if rec.get("journal") and kind in ("journal_article", "other_peer_reviewed", "non_peer_reviewed"):
            nj = nice_journal(rec["journal"])
            field = "journal" if kind == "journal_article" or item.get("journal") else "venue"
            if journal_key(nj) != journal_key(item.get(field)) and not looks_abbreviated(nj):
                put(field, item.get(field) or "", nj, "journal")
            elif looks_abbreviated(nj) and not item.get(field):
                out["notes"].append(f"the record gives only an abbreviated journal name ({nj})")
        if ry and ry != iy:
            put("year", iy or "", ry)
            if oy and iy == oy:
                out["notes"].append(f"{iy} is the online date; the citation uses {ry}, the later of the print and online dates")
        for f in ("volume", "issue"):
            rv = str(rec.get(f) or "").strip()
            if rv and rv != str(item.get(f) or "").strip():
                put(f, item.get(f) or "", rv)
        rp = expand_pages(rec.get("pages"))
        if rp and rp != expand_pages(item.get("pages")):
            put("pages", item.get("pages") or "", rp)
    if doi_norm(rec.get("doi")) and doi_norm(rec.get("doi")) != doi_norm(item.get("doi")) and "doi" not in new:
        put("doi", item.get("doi") or "", doi_norm(rec["doi"]))
    if kind != "presentation" and pmid_norm(rec.get("pmid")) and pmid_norm(rec["pmid"]) != pmid_norm(item.get("pmid")):
        put("pmid", item.get("pmid") or "", pmid_norm(rec["pmid"]))

    if rec_authors and len(rec_authors) < len(item_authors):
        out["notes"].append(f"the record lists {len(rec_authors)} authors but the CV lists {len(item_authors)}; "
                            "the CV's author list was kept")
    elif rec_authors and [norm_text(a) for a in rec_authors] != [norm_text(a) for a in item_authors]:
        old, newtxt = author_change(item_authors, rec_authors)
        put("authors", old or "(none)", newtxt, "authors")
        new["authors"] = rec_authors
        out["extra_variants"] = cand_hits
        mentees = item.get("mentee_authors") or []
        if mentees:
            by_s = {}
            for a in rec_authors:
                by_s.setdefault(surname(a), a)
            out["mentees"] = [by_s.get(surname(m), m) for m in mentees]
    out["status"] = "corrected" if ch else "matched"
    return out


# --------------------------------------------------------------------------
# lookup (command line)
# --------------------------------------------------------------------------
UA = f"uofacom-promotion-cv-skill/{__version__} (citation check; https://github.com/fitushar/uofacom-promotion-cv-skill)"
EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
EUROPEPMC = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
CROSSREF = "https://api.crossref.org/works"
OPENALEX = "https://api.openalex.org/works"


def get_json(url, params=None, timeout=12):
    if params:
        url += ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    for attempt in (1, 2, 3):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception:
            if attempt == 3:
                raise
            time.sleep(2 * attempt)


def online():
    for url in (EUTILS + "einfo.fcgi?retmode=json", CROSSREF + "?rows=0"):
        try:
            get_json(url, timeout=8)
            return True
        except Exception:
            continue
    return False


def _clean_q(t):
    return " ".join(re.sub(r"[^\w\s\-]", " ", str(t or "")).split())[:250]


def pubmed(title, doi=None, pmid=None, term=None):
    """Search by PMID, DOI or title; or, with term, run that PubMed query as given."""
    ids = [pmid_norm(pmid)] if pmid_norm(pmid) else []
    if term and not ids:
        r = get_json(EUTILS + "esearch.fcgi", {"db": "pubmed", "term": term, "retmode": "json", "retmax": 5})
        ids = r.get("esearchresult", {}).get("idlist", [])
        time.sleep(0.4)
    elif not ids:
        stop = {"from", "with", "that", "this", "into", "using", "their", "between", "after", "over", "under", "than",
                "among", "within", "without", "versus", "when", "were", "which", "there", "these", "those", "about"}
        words = [w for w in _clean_q(title).split() if len(w) > 3 and w.lower() not in stop][:10]
        terms = [f"{doi_norm(doi)}[doi]"] if doi else []
        terms += [f'"{_clean_q(title)}"[Title]', " AND ".join(f"{w}[Title]" for w in words)] if title else []
        for term in terms:
            r = get_json(EUTILS + "esearch.fcgi", {"db": "pubmed", "term": term, "retmode": "json", "retmax": 5})
            ids = r.get("esearchresult", {}).get("idlist", [])
            time.sleep(0.4)
            if ids:
                break
    if not ids:
        return []
    r = get_json(EUTILS + "esummary.fcgi", {"db": "pubmed", "id": ",".join(ids), "retmode": "json"})
    time.sleep(0.4)
    out = []
    for i in r.get("result", {}).get("uids", []):
        d = r["result"][i]
        aids = {x.get("idtype"): x.get("value") for x in d.get("articleids", [])}
        out.append({"source": "PubMed", "url": f"https://pubmed.ncbi.nlm.nih.gov/{i}/",
                    "type": "; ".join(d.get("pubtype", [])) or "journal article",
                    "title": d.get("title", ""), "authors": [a["name"] for a in d.get("authors", []) if a.get("authtype") == "Author"],
                    "journal": d.get("fulljournalname") or d.get("source", ""),
                    "year": two_years(d.get("pubdate"), d.get("epubdate"))[0],
                    "other_year": two_years(d.get("pubdate"), d.get("epubdate"))[1],
                    "volume": d.get("volume", ""), "issue": d.get("issue", ""), "pages": d.get("pages", ""),
                    "doi": aids.get("doi", ""), "pmid": i})
    return out


def europepmc(title, doi=None):
    q = f'DOI:"{doi_norm(doi)}"' if doi else f'TITLE:"{_clean_q(title)}"'
    r = get_json(EUROPEPMC, {"query": q, "format": "json", "resultType": "core", "pageSize": 5})
    out = []
    for d in r.get("resultList", {}).get("result", []):
        ji = d.get("journalInfo") or {}
        kinds = "; ".join((d.get("pubTypeList") or {}).get("pubType", []) or [])
        if d.get("source") == "PPR":
            kinds = "preprint; " + kinds
        out.append({"source": "Europe PMC", "url": f"https://europepmc.org/article/{d.get('source')}/{d.get('id')}",
                    "type": kinds or "journal article", "title": d.get("title", ""),
                    "authors": [a.get("fullName", "") for a in (d.get("authorList") or {}).get("author", [])]
                    or [x.strip() for x in str(d.get("authorString", "")).rstrip(".").split(",") if x.strip()],
                    "journal": (ji.get("journal") or {}).get("title", ""),
                    "year": two_years(d.get("pubYear"), ji.get("printPublicationDate"), d.get("electronicPublicationDate"))[0],
                    "other_year": two_years(d.get("pubYear"), ji.get("printPublicationDate"),
                                            d.get("electronicPublicationDate"))[1],
                    "volume": ji.get("volume", ""), "issue": ji.get("issue", ""), "pages": d.get("pageInfo", ""),
                    "doi": d.get("doi", ""), "pmid": d.get("pmid", "")})
    return out


def _crossref_rec(d):
    def first(k):
        dp = ((d.get(k) or {}).get("date-parts") or [[None]])[0]
        return dp[0] if dp else None
    year, other = two_years(first("issued"), first("published-print"), first("published-online"))
    ctype = d.get("type", "")
    return {"source": "Crossref", "url": f"https://doi.org/{d.get('DOI', '')}",
            "type": {"journal-article": "journal article", "posted-content": "preprint", "book-chapter": "book chapter",
                     "proceedings-article": "conference paper", "book": "book"}.get(ctype, ctype),
            "title": (d.get("title") or [""])[0], "authors": [{"family": a.get("family", ""), "given": a.get("given", "")}
                                                             for a in d.get("author", []) if a.get("family")],
            "journal": (d.get("container-title") or [""])[0], "year": year, "other_year": other,
            "volume": d.get("volume", ""), "issue": d.get("issue", ""), "pages": d.get("page", "") or d.get("article-number", ""),
            "doi": d.get("DOI", "")}


def crossref(title, first_author=None, doi=None):
    if doi:
        try:
            return [_crossref_rec(get_json(f"{CROSSREF}/{urllib.parse.quote(doi_norm(doi))}")["message"])]
        except Exception:
            return []
    q = _clean_q(title) + (f" {surname(first_author)}" if first_author else "")
    r = get_json(CROSSREF, {"query.bibliographic": q, "rows": 5})
    return [_crossref_rec(d) for d in r.get("message", {}).get("items", [])]


def openalex_doi(title):
    r = get_json(OPENALEX, {"search": _clean_q(title), "per-page": 3})
    for d in r.get("results", []):
        if same_title(d.get("title"), title) and d.get("doi"):
            return doi_norm(d["doi"])
    return None


def fill_pages(rec):
    """PubMed leaves pages blank for article-number journals; take the number from Crossref for the same DOI."""
    if rec and rec.get("doi") and not rec.get("pages") and rec.get("source") != "Crossref":
        try:
            cr = crossref(None, None, rec["doi"])
        except Exception:
            cr = []
        if cr and doi_norm(cr[0].get("doi")) == doi_norm(rec["doi"]) and cr[0].get("pages"):
            rec["pages"] = cr[0]["pages"]
            rec["pages_source"] = cr[0]["url"]
    return rec


def look_up(item, kind, variants):
    """Search the sources in order; return (searched, best record or None)."""
    searched, cands = [], []
    title, doi, pmid = item.get("title"), item.get("doi"), item.get("pmid")
    first = (item.get("authors") or [None])[0]
    steps = [("PubMed", lambda: pubmed(title, doi, pmid)), ("Europe PMC", lambda: europepmc(title, doi)),
             ("Crossref", lambda: crossref(title, first, doi))]
    for name, fn in steps:
        try:
            recs = fn()
            searched.append(name)
        except Exception:
            continue
        for rec in recs:
            res = decide(dict(item, check={"searched": searched, "record": rec}), kind, variants)
            if res["status"] in ("matched", "corrected"):
                return searched, fill_pages(rec)
            if res["status"] in ("possible", "unconfirmed"):
                cands.append((title_similarity(title, rec.get("title")), rec))
    if not doi:
        try:
            found = openalex_doi(title)
            searched.append("OpenAlex")
            if found:
                for rec in crossref(None, None, found):
                    res = decide(dict(item, check={"searched": searched, "record": rec}), kind, variants)
                    if res["status"] in ("matched", "corrected"):
                        return searched, rec
                    cands.append((title_similarity(title, rec.get("title")), rec))
        except Exception:
            pass
    cands.sort(key=lambda x: -x[0])
    if cands and cands[0][0] >= 0.8:
        return searched, cands[0][1]
    rec = by_author_journal_year(item, kind, variants, searched)
    return searched, rec


def by_author_journal_year(item, kind, variants, searched):
    """Last try for a paper whose CV title differs from the published one (often an earlier title):
    PubMed by first author, journal and year. Used only if exactly one record has the same first
    author, journal and year and names the candidate. Its title differs, so it is only ever "to
    confirm"; nothing is changed."""
    first = (item.get("authors") or [None])[0]
    journal, y = item.get("journal"), year_of(item.get("year"))
    if kind != "journal_article" or not first or not journal or not y or looks_abbreviated(journal):
        return None
    j = re.sub(r"\s+", " ", re.sub(r"\b(AND|OR|NOT)\b", " ", _clean_q(journal))).strip()
    term = f"{surname(first)}[1au] AND {j}[jour] AND {y - 1}:{y + 1}[dp]"
    try:
        recs = pubmed(None, term=term)
        searched.append("PubMed (first author, journal, year)")
    except Exception:
        return None
    keep = []
    for rec in recs:
        if journal_key(nice_journal(rec.get("journal"))) != journal_key(journal):
            continue
        rec["matched_by"] = "first author, journal, year"
        res = decide(dict(item, check={"searched": searched, "record": rec}), kind, variants)
        if res["status"] == "possible" and res.get("problems") == ["title differs"]:
            keep.append(rec)
    return keep[0] if len(keep) == 1 else None


def lock_held(path, max_age=600):
    """True if another lookup on the same cv.json is running (its lock is recent and its process is alive)."""
    try:
        age = time.time() - os.path.getmtime(path)
        with open(path, encoding="utf-8") as f:
            pid = int(f.read().strip() or 0)
    except (OSError, ValueError):
        return False
    if age > max_age or pid <= 0 or pid == os.getpid():
        return False
    if os.name == "nt":  # os.kill(pid, 0) would stop the process on Windows; the age check is enough
        return True
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except OSError:
        pass
    return True


def save(cv, path):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cv, f, indent=1, ensure_ascii=False)
    os.replace(tmp, path)


def lookup_targets(cv):
    """Items the online lookup checks: publications not merely submitted, then presentations that
    were published as abstracts. The type only says where a talk prints (an oral abstract is
    "submitted"), so a non-invited talk or poster is looked up when it has an author list, a
    published_in or a DOI, whatever its type."""
    todo = [(p, p.get("category") or "journal_article") for p in cv.get("publications", [])
            if isinstance(p, dict) and p.get("title") and
            str(p.get("status") or "").strip().lower() not in ("submitted", "under review", "in review", "in preparation")]
    todo += [(p, "presentation") for p in cv.get("presentations", [])
             if isinstance(p, dict) and p.get("title") and p.get("type") != "invited"
             and (p.get("type") == "abstract" or p.get("authors") or p.get("published_in") or p.get("doi"))]
    return todo


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="Look up citations in cv.json (PubMed, Europe PMC, Crossref, OpenAlex).")
    ap.add_argument("cv_json")
    ap.add_argument("--redo", action="store_true", help="look up items that already have a check block too")
    a = ap.parse_args(argv)
    if not os.path.isfile(a.cv_json):
        print(f"{a.cv_json} was not found. Write cv.json first, then run this again.")
        return 2
    lock = a.cv_json + ".lock"
    if lock_held(lock):
        print("Another citation lookup is already working on this cv.json. Wait for it to finish "
              "(it prints \"Citation lookup done\"), then run this again if needed.")
        return 4
    with open(lock, "w", encoding="utf-8") as f:
        f.write(str(os.getpid()))
    try:
        prev = signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))  # so a timeout still removes the lock
    except ValueError:  # not the main thread
        prev = None
    try:
        return _run(a, lock)
    finally:
        if prev is not None:
            signal.signal(signal.SIGTERM, prev)
        try:
            os.remove(lock)
        except OSError:
            pass


def _run(a, lock):
    try:
        with open(a.cv_json, encoding="utf-8") as f:
            cv = json.load(f)
    except (OSError, ValueError) as e:
        print(f"Could not read {a.cv_json}: {e}. Write cv.json first, then run this again.")
        return 2
    if not online():
        print("No internet from here, so nothing was looked up and cv.json is unchanged. "
              "Use your own web search tool instead, as your instructions describe.")
        return 3
    cand = cv.get("candidate") or {}
    variants = [v for v in (cand.get("name_variants") or []) if isinstance(v, str)] + [cand.get("full_name") or ""]
    todo = lookup_targets(cv)
    counts = {}
    def done(item):
        ch = item.get("check") if isinstance(item.get("check"), dict) else {}
        return bool(ch.get("record")) or ch.get("by") == "check_citations"
    todo = [(item, kind) for item, kind in todo if a.redo or not done(item)]
    if todo:
        print(f"Looking up {len(todo)} citations; this can take several minutes. cv.json is saved after each one, "
              "so if this stops, run the same command again to continue.", flush=True)
    for n, (item, kind) in enumerate(todo, 1):
        searched, rec = look_up(item, kind, variants)
        item["check"] = {"searched": searched, "by": "check_citations"}
        if rec:
            item["check"]["record"] = rec
        st = decide(item, kind, variants)["status"]
        counts[st] = counts.get(st, 0) + 1
        save(cv, a.cv_json)
        os.utime(lock)
        if n % 5 == 0 or n == len(todo):
            print(f"  {n} of {len(todo)} done", flush=True)
    if not counts:
        print("Citation lookup done: nothing new to look up. Now run build_cv.py; the checklist lists every change.")
        return 0
    print("Citation lookup done: " + ", ".join(f"{v} {k.replace('_', ' ')}" for k, v in sorted(counts.items()))
          + ". Now run build_cv.py; the checklist lists every change.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
