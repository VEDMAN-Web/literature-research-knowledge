#!/usr/bin/env python3
"""archive.org helper: find books, search inside them, download their text page by page.

  python3 ia.py meta  'title:(yakshini) AND mediatype:texts' --rows 50
  python3 ia.py fts   यक्षिणी "सुरसुन्दरी यक्षिणी" --pages 3          # search INSIDE all books
  python3 ia.py fts   यक्षिणी --variants --pages 2                     # + spelling variants
  python3 ia.py inside <identifier> यक्षिणी                            # which pages of one book
  python3 ia.py files <identifier>                                    # what files / access
  python3 ia.py pages <identifier> -o book.jsonl                      # per-page text + printed page no.
  python3 ia.py pdf   <identifier> -o book.pdf                        # original scan, for re-OCR

All calls are polite (1 new request/second, retries on 429/5xx) and need no login.
Full-text searches take 20-40 s each on archive.org's side; triage.py runs several in parallel.
Results from `fts` are also saved as JSON (--save) so nothing has to be fetched twice.
"""
import argparse
import gzip
import json
import re
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

UA = "literature-research-skill/1.0 (personal research; polite)"
BASE = "https://archive.org"
_last = [0.0]
_lock = threading.Lock()


def get(url, binary=False, tries=4, timeout=120):
    for attempt in range(tries):
        with _lock:  # at most one new request per second, even from several threads
            wait = 1.0 - (time.time() - _last[0])
            if wait > 0:
                time.sleep(wait)
            _last[0] = time.time()
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                data = r.read()
                return data if binary else data.decode("utf-8", errors="replace")
        except urllib.error.HTTPError as e:
            if e.code in (401, 403):
                raise PermissionError(f"HTTP {e.code}: item is restricted (lending/borrow-only or dark): {url}")
            if e.code == 404:
                raise FileNotFoundError(url)
            if e.code in (429, 500, 502, 503, 504) and attempt < tries - 1:
                time.sleep(int(e.headers.get("Retry-After") or 0) or 5 * (attempt + 1))
                continue
            raise
        except (urllib.error.URLError, TimeoutError):
            if attempt < tries - 1:
                time.sleep(5 * (attempt + 1))
                continue
            raise


def get_json(url):
    return json.loads(get(url))


# ---------- catalogue (metadata) search ----------
def cmd_meta(a):
    fields = ["identifier", "title", "creator", "date", "language", "downloads", "collection"]
    params = [("q", a.query), ("rows", a.rows), ("page", a.page), ("output", "json")]
    params += [("fl[]", f) for f in fields]
    if a.sort:
        params.append(("sort[]", a.sort))
    q = urllib.parse.urlencode(params)
    d = get_json(f"{BASE}/advancedsearch.php?{q}")["response"]
    print(f"{d['numFound']} items")
    for doc in d["docs"]:
        print(f"{doc['identifier']} | {doc.get('title','')} | {doc.get('creator','')} | {doc.get('language','')} | dl={doc.get('downloads','')}")


# ---------- full-text search inside all books ----------
def fts_page(query, page, hits_per_page=100):
    q = urllib.parse.urlencode({"service_backend": "fts", "user_query": query,
                                "hits_per_page": hits_per_page, "page": page})
    body = get_json(f"{BASE}/services/search/beta/page_production/?{q}")["response"]["body"]
    return body["hits"]


def cmd_fts(a):
    terms = list(a.terms)
    if a.variants:
        sys.path.insert(0, __import__("os").path.dirname(__file__))
        from variants import build
        for t in a.terms:
            v = build(t)
            terms += v["devanagari"][: a.variants_n] + v["gujarati"][:2] + v["roman_loose"][:3]
        terms = list(dict.fromkeys(terms))
    items = {}
    for term in terms:
        q = f'"{term}"' if " " in term else term
        for p in range(1, a.pages + 1):
            try:
                hits = fts_page(q, p, a.hits)
            except Exception as e:  # keep going on one bad term
                print(f"! {term} page {p}: {e}", file=sys.stderr)
                break
            if p == 1:
                print(f"{term}: {hits.get('total')} pages-with-hits in all of archive.org", file=sys.stderr)
            for h in hits.get("hits", []):
                f = h["fields"]
                it = items.setdefault(f["identifier"], {
                    "identifier": f["identifier"], "title": f.get("title"), "creator": f.get("creator"),
                    "collection": f.get("collection"), "downloads": f.get("downloads"),
                    "terms": {}, "snippets": []})
                it["terms"][term] = it["terms"].get(term, 0) + 1
                for s in (h.get("highlight") or {}).get("text", [])[:3]:
                    s = s.replace("{{{", "[[").replace("}}}", "]]")
                    if s not in it["snippets"] and len(it["snippets"]) < 6:
                        it["snippets"].append(s)
            if len(hits.get("hits", [])) < a.hits:
                break
    ranked = sorted(items.values(), key=lambda i: (-len(i["terms"]), -sum(i["terms"].values()), -(i["downloads"] or 0)))
    if a.save:
        json.dump(ranked, open(a.save, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"saved {len(ranked)} items to {a.save}", file=sys.stderr)
    for it in ranked[: a.show]:
        print(f"\n{it['identifier']} | {it['title']} | terms={it['terms']} | dl={it['downloads']}")
        for s in it["snippets"][:2]:
            print("   ", " ".join(s.split())[:220])


# ---------- one item ----------
def item_meta(ident):
    d = get_json(f"{BASE}/metadata/{urllib.parse.quote(ident)}")
    if not d:
        raise FileNotFoundError(f"No such item: {ident}")
    return d


def cmd_files(a):
    d = item_meta(a.identifier)
    m = d.get("metadata", {})
    print(f"title: {m.get('title')}\nlanguage: {m.get('language')}  date: {m.get('date')}  "
          f"restricted: {m.get('access-restricted-item', 'false')}  server: {d.get('server')}{d.get('dir')}")
    for f in d.get("files", []):
        print(f"  {f['name']} | {f.get('format')} | {f.get('size', '')}")


def _base_name(d, ident):
    """The file stem used for OCR derivatives (may differ from the identifier)."""
    for f in d.get("files", []):
        if f["name"].endswith("_hocr_searchtext.txt.gz"):
            return f["name"][: -len("_hocr_searchtext.txt.gz")]
    for f in d.get("files", []):
        if f["name"].endswith("_djvu.txt"):
            return f["name"][: -len("_djvu.txt")]
    return None


def cmd_inside(a):
    d = item_meta(a.identifier)
    stem = _base_name(d, a.identifier) or a.identifier
    pn = _page_numbers(a.identifier, stem)
    for term in a.terms:
        q = urllib.parse.urlencode({"item_id": a.identifier, "doc": stem, "path": d["dir"], "q": term})
        try:
            r = get_json(f"https://{d['server']}/fulltext/inside.php?{q}")
        except Exception as e:
            print(f"{term}: search-inside failed ({e})")
            continue
        ms = r.get("matches", [])
        print(f"== {term}: {len(ms)} matches (indexed={r.get('indexed')})")
        for m in ms[: a.max]:
            leaf = m["par"][0]["page"] if m.get("par") else None
            printed = pn.get(leaf, "")
            txt = m["text"].replace("<IA_FTS_MATCH>", "[[").replace("</IA_FTS_MATCH>", "]]")
            print(f"  leaf {leaf} (printed {printed or '?'}): {' '.join(txt.split())[:200]}")


def _page_numbers(ident, stem):
    try:
        pj = get_json(f"{BASE}/download/{urllib.parse.quote(ident)}/{urllib.parse.quote(stem)}_page_numbers.json")
        return {p["leafNum"]: p.get("pageNumber") or "" for p in pj.get("pages", [])}
    except Exception:
        return {}


def cmd_pages(a):
    d = item_meta(a.identifier)
    if str(d.get("metadata", {}).get("access-restricted-item", "")).lower() == "true":
        print("! Restricted (lending) item: full text is not downloadable. Use `fts` snippets / `inside`,"
              " or find another edition.", file=sys.stderr)
    stem = _base_name(d, a.identifier)
    if not stem:
        sys.exit("No OCR text in this item. Download the scan with `pdf` and run ocr_pdf.py.")
    q_id, q_stem = urllib.parse.quote(a.identifier), urllib.parse.quote(stem)
    out = open(a.out, "w", encoding="utf-8") if a.out else sys.stdout
    try:
        text = gzip.decompress(get(f"{BASE}/download/{q_id}/{q_stem}_hocr_searchtext.txt.gz", binary=True)).decode("utf-8")
        index = json.loads(gzip.decompress(get(f"{BASE}/download/{q_id}/{q_stem}_hocr_pageindex.json.gz", binary=True)))
        pn = _page_numbers(a.identifier, stem)
        for leaf, span in enumerate(index):
            rec = {"identifier": a.identifier, "page": leaf, "printed_page": pn.get(leaf, ""),
                   "text": text[span[0]: span[1]]}
            out.write(json.dumps(rec, ensure_ascii=False) + "\n")
        print(f"{len(index)} pages written", file=sys.stderr)
    except FileNotFoundError:
        # older items: only the flat djvu.txt (no page breaks)
        txt = get(f"{BASE}/download/{q_id}/{q_stem}_djvu.txt")
        out.write(json.dumps({"identifier": a.identifier, "page": None, "printed_page": "", "text": txt},
                             ensure_ascii=False) + "\n")
        print("Only flat text available (no page numbers).", file=sys.stderr)


def cmd_pdf(a):
    d = item_meta(a.identifier)
    pdfs = [f for f in d.get("files", []) if f["name"].lower().endswith(".pdf")]
    if not pdfs:
        sys.exit("No PDF in this item; try `files` to see what exists.")
    orig = [f for f in pdfs if f.get("source") == "original"] or pdfs
    f = max(orig, key=lambda f: int(f.get("size") or 0))
    print(f"downloading {f['name']} ({int(f.get('size') or 0) / 1e6:.1f} MB)", file=sys.stderr)
    data = get(f"{BASE}/download/{urllib.parse.quote(a.identifier)}/{urllib.parse.quote(f['name'])}",
               binary=True, timeout=600)
    open(a.out, "wb").write(data)
    print(a.out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("meta"); p.add_argument("query"); p.add_argument("--rows", type=int, default=50)
    p.add_argument("--page", type=int, default=1); p.add_argument("--sort", default="downloads desc")
    p.set_defaults(fn=cmd_meta)
    p = sub.add_parser("fts"); p.add_argument("terms", nargs="+"); p.add_argument("--pages", type=int, default=2)
    p.add_argument("--hits", type=int, default=100); p.add_argument("--show", type=int, default=40)
    p.add_argument("--variants", action="store_true"); p.add_argument("--variants-n", type=int, default=6)
    p.add_argument("--save"); p.set_defaults(fn=cmd_fts)
    p = sub.add_parser("inside"); p.add_argument("identifier"); p.add_argument("terms", nargs="+")
    p.add_argument("--max", type=int, default=50); p.set_defaults(fn=cmd_inside)
    p = sub.add_parser("files"); p.add_argument("identifier"); p.set_defaults(fn=cmd_files)
    p = sub.add_parser("pages"); p.add_argument("identifier"); p.add_argument("-o", "--out")
    p.set_defaults(fn=cmd_pages)
    p = sub.add_parser("pdf"); p.add_argument("identifier"); p.add_argument("-o", "--out", required=True)
    p.set_defaults(fn=cmd_pdf)
    a = ap.parse_args()
    try:
        a.fn(a)
    except PermissionError as e:
        sys.exit(f"! {e}")
    except FileNotFoundError as e:
        sys.exit(f"! not found: {e}")


if __name__ == "__main__":
    main()
