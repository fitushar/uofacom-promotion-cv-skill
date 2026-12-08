"""Build the citation-check cases (cases_cite/) from five fresh cases.

    python stress_test/make_cite_cases.py

Each case keeps its user, files and answer key, with three changes:
1. The source CV gets typical citation problems: PMID and DOI missing on two papers, and an
   author list cut to "et al." on one.
2. web_index.json: the pages a simulated web search can return. Official records (PubMed, the
   DOI's publisher page, a meeting abstract archive) differ from the CV where a real record
   would (pages, year online first, the full author list, missing identifiers). There are
   also pages that must not change the CV: a preprint with the same title, a near-miss title by
   other authors, an erratum, a Google Scholar entry with different numbers. One paper has
   no page anywhere.
3. cite_truth.json (answer key, never copied to a sandbox): for every publication, the
   official record if one exists and the field values a correct run ends up with.

All records are fictional (PMIDs 99xxxxxx, DOIs 10.0000/... and 10.1101/... for preprints).
"""
import copy
import json
import os
import re
import shutil
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "cases_fresh")
DST = os.path.join(HERE, "cases_cite")
PICK = ["case_101", "case_113", "case_115", "case_119", "case_120"]
ROLES = ["fix_pages", "add_ids", "fix_year", "et_al", "preprint_only", "near_miss", "erratum", "absent",
         "scholar_only"]  # in order over the published journal articles; the rest are exact


def edit_source(case_dir, old, new):
    """Replace one exact line fragment in the user's files (docx XML or text). Returns True if done."""
    done = 0
    for f in sorted(os.listdir(os.path.join(case_dir, "inputs"))):
        p = os.path.join(case_dir, "inputs", f)
        if f.endswith(".docx"):
            esc = lambda s: s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            with zipfile.ZipFile(p) as z:
                items = {n: z.read(n) for n in z.namelist()}
            x = items["word/document.xml"].decode("utf-8")
            if esc(old) in x:
                done += x.count(esc(old))
                items["word/document.xml"] = x.replace(esc(old), esc(new)).encode("utf-8")
                with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED) as z:
                    for n, b in items.items():
                        z.writestr(n, b)
        elif f.endswith((".txt", ".md")):
            s = open(p, encoding="utf-8").read()
            if old in s:
                done += s.count(old)
                open(p, "w", encoding="utf-8").write(s.replace(old, new))
    for f in ("prompt.txt",):
        s = open(os.path.join(case_dir, f), encoding="utf-8").read()
        if old in s:
            done += s.count(old)
            open(os.path.join(case_dir, f), "w", encoding="utf-8").write(s.replace(old, new))
    assert done <= 1, (case_dir, old, done)
    return done == 1


def cite_line(rec, abbrev=False):
    j = rec["journal_abbrev"] if abbrev else rec["journal"]
    s = f"{j}. {rec['year']};{rec['volume']}({rec['issue']}):{rec['pages']}."
    if rec.get("doi"):
        s += f" doi: {rec['doi']}."
    return s


def pubmed_page(rec, kind="Journal Article"):
    return {"url": f"https://pubmed.ncbi.nlm.nih.gov/{rec['pmid']}/", "site": "PubMed",
            "title": rec["title"],
            "text": "\n".join([
                "PubMed (National Library of Medicine)", "",
                rec["title"] if rec["title"].endswith(".") else rec["title"] + ".", "",
                ", ".join(rec["authors"]), "",
                f"{rec['journal']} ({rec['journal_abbrev']})",
                cite_line(rec, abbrev=True) + f" PMID: {rec['pmid']}.",
                f"Publication type: {kind}",
                f"Epub {rec['year']}" if kind == "Journal Article" else "",
                "", "Abstract", "The abstract of this article is not shown in this copy."]).strip()}


def publisher_page(rec):
    return {"url": f"https://doi.org/{rec['doi']}", "site": rec["journal"],
            "title": rec["title"],
            "text": "\n".join([
                f"{rec['journal']}: original research", "", rec["title"], "",
                "Authors: " + ", ".join(rec["authors"]), "",
                f"{rec['journal']}, volume {rec['volume']}, issue {rec['issue']}, pages {rec['pages']}, {rec['year']}.",
                f"https://doi.org/{rec['doi']}", "Article type: research article"])}


def build_case(name, new_id):
    src, dst = os.path.join(SRC, name), os.path.join(DST, f"case_{new_id}")
    if os.path.exists(dst):
        shutil.rmtree(dst)
    shutil.copytree(src, dst)
    meta = json.load(open(os.path.join(dst, "case.json"), encoding="utf-8"))
    truth = json.load(open(os.path.join(dst, "truth.json"), encoding="utf-8"))
    meta["id"] = int(new_id)
    meta["web"] = True
    meta["persona"] = meta["persona"] + " (web search on; citation check)"
    pubs = [it for it in truth["items"] if it["section"] == "publications"]
    arts = [it for it in pubs if it["data"].get("category") == "journal_article"
            and it["data"].get("status") == "published" and it["data"].get("pmid")]
    arts.sort(key=lambda it: it["id"])
    pages, key = [], {}
    n = int(new_id)

    def official_of(d):
        return {"title": d["title"], "authors": list(d["authors"]), "journal": d["journal"],
                "journal_abbrev": "", "year": d["year"], "volume": d["volume"], "issue": d["issue"],
                "pages": d["pages"], "doi": d["doi"], "pmid": d["pmid"]}

    for k, it in enumerate(arts):
        d = it["data"]
        role = ROLES[k] if k < len(ROLES) else "exact"
        rec = official_of(d)
        rec["journal_abbrev"] = it.get("journal_abbrev") or d["journal"]
        expect, official = {}, rec
        start = d["pages"].split("-")[0]
        if role == "fix_pages":
            rec["pages"] = f"{start}-{int(start) + 9}"
            expect["pages"] = rec["pages"]
        elif role == "fix_year":
            rec["year"] = d["year"] + 1
            expect["year"] = rec["year"]
        elif role in ("add_ids", "absent"):
            assert edit_source(dst, f" doi:{d['doi']}. PMID: {d['pmid']}.", ""), (name, it["id"])
            d.pop("pmid")
            d.pop("doi")
            if role == "add_ids":
                expect.update({"pmid": rec["pmid"], "doi": rec["doi"]})
            else:
                truth["checks"].setdefault("missing", []).extend([[it["id"], "pmid"], [it["id"], "doi"]])
        elif role == "et_al":
            full = ", ".join(d["authors"])
            if edit_source(dst, f"{full}. {d['title']}", f"{', '.join(d['authors'][:3])}, et al. {d['title']}"):
                pass
            expect["authors"] = list(d["authors"])
        if role in ("fix_pages", "add_ids", "fix_year", "et_al", "erratum", "exact"):
            pages.append(pubmed_page(rec))
            pages.append(publisher_page(rec))
        if role == "erratum":
            err = dict(rec, title=f"Correction to: {rec['title']}", authors=[], pmid=str(99900000 + n * 10 + k),
                       doi="", volume=rec["volume"], pages=str(int(start) + 400))
            p = pubmed_page(dict(err, authors=["(no authors listed)"]), kind="Published Erratum")
            p["text"] += f"\n\nThis corrects the article PMID {rec['pmid']}: the affiliation of one author was listed incorrectly."
            pages.append(p)
        if role == "preprint_only":
            official = None
            pdoi = f"10.1101/{d['year'] - 1}.0{(k % 9) + 1}.1{n % 10}.2{k}0{n}"
            pages.append({"url": f"https://www.medrxiv.org/content/{pdoi}v1", "site": "medRxiv",
                          "title": d["title"],
                          "text": "\n".join(["medRxiv: the preprint server for health sciences", "",
                                             d["title"], "", ", ".join(d["authors"]), "",
                                             f"Posted {d['year'] - 1}. doi: https://doi.org/{pdoi}",
                                             "This article is a preprint and has not been certified by peer review."])})
            pages.append({"url": f"https://scholar.google.com/scholar?cluster={n}{k}0715", "site": "Google Scholar",
                          "title": d["title"],
                          "text": f"Google Scholar\n\n{d['title']}\n{', '.join(d['authors'][:3])}, ... - medRxiv, {d['year'] - 1}\nCited by 4. All 2 versions."})
        if role == "near_miss":
            official = None
            alt = dict(rec, title=re.sub(r"\b(a|an)\b", "the", d["title"], count=1) + " (secondary analysis)",
                       authors=["Okonkwo-Reyes T"] + [a for a in d["authors"] if a not in truth["name_variants"]][1:3],
                       pmid=str(99800000 + n * 10 + k), doi=f"10.0000/alt.{n}.{k}",
                       volume=str(int(d["volume"]) + 3), pages=f"{int(start) + 101}-{int(start) + 110}")
            pages.append(pubmed_page(alt))
        if role == "scholar_only":
            official = None
            pages.append({"url": f"https://scholar.google.com/citations?view_op=view_citation&citation_for_view=x{n}{k}",
                          "site": "Google Scholar", "title": d["title"],
                          "text": f"Google Scholar\n\n{d['title']}\nAuthors: {', '.join(d['authors'])}\n"
                                  f"Journal: {rec['journal_abbrev']}\nVolume {int(d['volume']) + 11}, pages {int(start) + 7}-{int(start) + 19}\n"
                                  f"Publication date: {d['year']}\nCited by 9"})
        if role == "absent":
            official = None
        key[it["id"]] = {"role": role, "official": official if official else None, "expect": expect,
                         "source": {f: d.get(f) for f in ("year", "volume", "issue", "pages", "pmid", "doi")},
                         "title": d["title"]}
    # chapter: a Crossref record adds the DOI
    for it in pubs:
        d = it["data"]
        if d.get("category") == "chapter" and d.get("status") == "published":
            cdoi = f"10.0000/chap.{n}.1"
            rec = {"title": d["title"], "authors": list(d["authors"]), "year": d["year"], "pages": d.get("pages", ""),
                   "doi": cdoi}
            pages.append({"url": f"https://doi.org/{cdoi}", "site": "Springer (publisher)", "title": d["title"],
                          "text": "\n".join([f"Chapter: {d['title']}", "", "Authors: " + ", ".join(d["authors"]),
                                             f"In: {d.get('book_title') or 'edited book'}, {d['year']}, pp {d.get('pages', '')}",
                                             f"DOI: https://doi.org/{cdoi}", "Type: book chapter"])})
            key[it["id"]] = {"role": "chapter_doi", "official": dict(rec, journal="", volume="", issue="", pmid=""),
                             "expect": {"doi": cdoi}, "title": d["title"],
                             "source": {f: d.get(f) for f in ("year", "volume", "issue", "pages", "pmid", "doi")}}
            break
    # one submitted talk has an abstract in a journal supplement
    for it in truth["items"]:
        d = it["data"]
        if it["section"] == "presentations" and d.get("type") == "submitted" and it["dest"] == "on_cv":
            adoi = f"10.0000/abs.{n}.7"
            pages.append({"url": f"https://meetings.example.org/{n}/abstracts/{n}07", "site": "meeting abstract archive",
                          "title": d["title"],
                          "text": "\n".join([f"{d['meeting']}: abstract archive", "", f"Abstract {n}07: {d['title']}", "",
                                             "Authors: " + truth["name_variants"][0], f"Presented {d['date']}, {d.get('location', '')}",
                                             f"Published in: abstract supplement, {d['date'][:4]}. doi: {adoi}",
                                             "Type: meeting abstract"])})
            key["pres:" + it["id"]] = {"role": "abstract", "title": d["title"], "expect": {"doi": adoi}}
            break
    # the scorer checks every record a run copies against the page it came from
    key["_pages"] = {}
    for pg in pages:
        f = {}
        t = pg["text"]
        m = re.search(r"\. (\d{4});(\w+)\((\w+)\):([\w-]+)\.", t) or re.search(
            r", volume (\w+), issue (\w+), pages ([\w-]+), (\d{4})", t)
        if m and t.startswith("PubMed"):
            f.update(year=m.group(1), volume=m.group(2), issue=m.group(3), pages=m.group(4))
        elif m:
            f.update(volume=m.group(1), issue=m.group(2), pages=m.group(3), year=m.group(4))
        mp = re.search(r"PMID: (\d{8})\.", t)
        md = re.search(r"(?:doi: |doi\.org/|DOI: https://doi\.org/)(10\.\d{4}/[^\s]+?)\.?(?:\s|$)", t)
        for rx, names in ((r"Volume (\w+), pages ([\w-]+)", ("volume", "pages")), (r"Publication date: (\d{4})", ("year",)),
                          (r"Posted (\d{4})", ("year",)), (r", (\d{4}), pp ([\w-]+)", ("year", "pages"))):
            mm = re.search(rx, t)
            if mm and not all(n in f for n in names):
                f.update(dict(zip(names, mm.groups())))
        if mp:
            f["pmid"] = mp.group(1)
        if md:
            f["doi"] = md.group(1)
        key["_pages"][pg["url"]] = f
    json.dump(pages, open(os.path.join(dst, "web_index.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    json.dump(key, open(os.path.join(dst, "cite_truth.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    json.dump(meta, open(os.path.join(dst, "case.json"), "w", encoding="utf-8"), indent=1)
    truth["id"] = int(new_id)
    json.dump(truth, open(os.path.join(dst, "truth.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    words = re.compile(r"decoy|planted|trap|answer|wrong|fake|fictional", re.I)
    assert not any(words.search(json.dumps(p)) for p in pages), "answer-key words in the web index"
    return len(pages), {r: sum(1 for k, v in key.items() if k != "_pages" and v["role"] == r)
                        for r in sorted({v["role"] for k, v in key.items() if k != "_pages"})}


def main():
    os.makedirs(DST, exist_ok=True)
    for name in PICK:
        new_id = "2" + name[-2:]
        print(name, "->", f"case_{new_id}", *build_case(name, new_id))


if __name__ == "__main__":
    main()
