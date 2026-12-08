"""Simulated web access for a citation-check run. sim_setup.py copies this file and the case's
web_index.json into <round>/_web/<case>/ (outside the sandbox).

    python3 web.py search "words to search for"
    python3 web.py open <url>

search returns up to 5 results (title, link, a short snippet); open prints one page. A PubMed,
Crossref or Google Scholar search URL can also be opened; it runs the same search on that site.
"""
import json
import os
import re
import sys
import unicodedata
from urllib.parse import parse_qs, unquote, urlparse

PAGES = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "index.json"), encoding="utf-8"))
STOP = set("a an the of in on and or for with to by at from as is are was were vs after among into using pubmed doi pmid "
           "journal article site org gov com www http https".split())


def words(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    return [w for w in re.findall(r"[a-z0-9][a-z0-9./-]*[a-z0-9]|[a-z0-9]", s) if w not in STOP]


def search(q, site=None):
    qw = set(words(q))
    if not qw:
        return []
    out = []
    for p in PAGES:
        if site and site not in p["url"]:
            continue
        hay = p["title"] + " " + p["text"]
        pw = set(words(hay))
        hit = len(qw & pw) / len(qw)
        ids = [w for w in qw if re.fullmatch(r"\d{8}|10\.\d{4}/\S+", w)]
        if ids:
            hit = 1.0 if any(i in hay.lower() for i in ids) else 0.0
        if hit >= 0.6:
            out.append((hit, p))
    out.sort(key=lambda x: -x[0])
    return [p for _, p in out[:5]]


def show_results(res):
    if not res:
        print("No results found.")
        return
    for p in res:
        snip = " ".join(p["text"].split())[:220]
        print(f"{p['title']}\n{p['url']}\n{p['site']}: {snip}...\n")


def main(argv):
    if len(argv) < 2 or argv[0] not in ("search", "open"):
        print(__doc__)
        return 2
    if argv[0] == "search":
        show_results(search(" ".join(argv[1:])))
        return 0
    url = argv[1].strip()
    for p in PAGES:
        if p["url"].rstrip("/") == url.rstrip("/"):
            print(p["text"])
            return 0
    u = urlparse(url)
    qs = parse_qs(u.query)
    term = " ".join(qs.get("term", []) or qs.get("q", []) or qs.get("query", []) or qs.get("query.bibliographic", []))
    if term:
        site = "pubmed" if "pubmed" in u.netloc else ("scholar" if "scholar" in u.netloc else None)
        show_results(search(unquote(term), site))
        return 0
    if "doi.org" in u.netloc:
        doi = unquote(u.path.lstrip("/")).lower()
        for p in PAGES:
            if doi and doi in p["text"].lower():
                print(p["text"])
                return 0
        print("DOI Not Found: this DOI cannot be found in the DOI system.")
        return 0
    print("404: page not found.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
