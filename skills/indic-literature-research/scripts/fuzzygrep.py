#!/usr/bin/env python3
"""Search Hindi / Sanskrit / Gujarati text that has OCR errors and spelling variants.

Finds a word even when the book prints it differently: मंत्र / मन्त्र / मत्र (OCR) / मंतर,
साधन / साघन, यक्षिणी / यक्षणी / जक्षिणी, Gujarati script, or joined into a compound
(सुरसुन्दरीयक्षिणी).

  python3 fuzzygrep.py book_pages.jsonl यक्षिणी "मंत्र साधना"
  python3 fuzzygrep.py *.txt --terms-file terms.txt --min-score 88 --context 120
  python3 fuzzygrep.py book.txt यक्षिणी --expand     # also add variants.py spellings

Input: .txt / .txt.gz (reports line numbers) or .jsonl from ia.py / ocr_pdf.py
       (one {"page": n, "text": ...} per line; reports page numbers).
Scores: 100 = same after normalising, 97 = same skeleton (spelling/OCR variant),
        95 = inside a compound word, lower = fuzzy. Short words (3 letters or less) only match at 97+.
        Fuzzy limit: skeletons of 6 letters or less may differ in ONE letter (same length, same
        first letter);
        longer ones in up to TWO edits.
Needs: pip install rapidfuzz   (falls back to slower difflib without it)
"""
import argparse
import functools
import gzip
import json
import re
import sys

from indictext import fuzzy_key, normalize, tokens

try:
    from rapidfuzz.distance import Levenshtein
    from rapidfuzz.fuzz import ratio as _ratio

    def ratio(a, b):
        return _ratio(a, b)

    def edit_distance(a, b):
        return Levenshtein.distance(a, b)
except ImportError:  # pragma: no cover
    from difflib import SequenceMatcher

    def ratio(a, b):
        return 100.0 * SequenceMatcher(None, a, b).ratio()

    def edit_distance(a, b):
        prev = list(range(len(b) + 1))
        for i, ca in enumerate(a, 1):
            cur = [i]
            for j, cb in enumerate(b, 1):
                cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
            prev = cur
        return prev[-1]


def load_units(path):
    """Yield (location_label, text) units: pages for jsonl, the whole file otherwise."""
    opener = gzip.open if path.endswith(".gz") else open
    with opener(path, "rt", encoding="utf-8", errors="replace") as f:
        if ".jsonl" in path:
            for line in f:
                if line.strip():
                    d = json.loads(line)
                    label = f"page {d.get('page')}"
                    if d.get("printed_page"):
                        label += f" (printed {d['printed_page']})"
                    yield label, d.get("text", "")
        else:
            yield None, f.read()


STEM_END = re.compile("[\\u093e-\\u094c\\u0902\\u0903]+$")


class Term:
    def __init__(self, raw):
        self.raw = raw
        words = [normalize(t) for t, _, _ in tokens(raw)]
        self.n = max(len(words), 1)
        self.norm = " ".join(words)
        self.key = "".join(fuzzy_key(w) for w in words)
        # stem = word without its final vowel sign(s): यक्षिणी -> यक्षिण, साधना -> साधन
        self.stem = STEM_END.sub("", self.norm) if self.n == 1 else ""


@functools.lru_cache(maxsize=4096)
def _prepare(text):
    """Split once per page/file; reused for every search term."""
    toks = list(tokens(text))
    norm_toks = [normalize(t) for t, _, _ in toks]
    keys = [fuzzy_key(t) for t in norm_toks]
    return toks, norm_toks, keys


def search_unit(text, term, min_score):
    toks, norm_toks, keys = _prepare(text)
    short = len(term.key) <= 3
    hits = []
    for i in range(len(toks)):
        best = None
        for size in {max(term.n - 1, 1), term.n, term.n + 1}:
            j = i + size
            if j > len(toks):
                continue
            window_norm = " ".join(norm_toks[i:j])
            window_key = "".join(keys[i:j])
            if not window_key:
                continue
            if window_norm == term.norm:
                score = 100.0
            elif window_key == term.key:
                score = 97.0  # same consonant skeleton: spelling / OCR variant
            elif size == 1 and term.n == 1 and len(term.stem) >= 4 and term.stem in window_norm \
                    and window_norm != term.norm:
                score = 95.0  # term (its stem) inside a compound or an inflected form
            else:
                if short or size != term.n:
                    continue  # split words (यक्षि णियों) count only when they join to an exact match
                # OCR-damage tolerance by length: short words = one wrong letter, same length;
                # long words (7+ skeleton letters) = up to two edits.
                lk, lw = len(term.key), len(window_key)
                if lk <= 6:
                    if lw != lk or window_key[0] != term.key[0] or \
                            sum(x != y for x, y in zip(window_key, term.key)) > 1:
                        continue
                elif abs(lw - lk) > 2 or edit_distance(window_key, term.key) > 2:
                    continue
                score = ratio(window_key, term.key)
            if score >= min_score and (best is None or score > best[0]):
                best = (score, toks[i][1], toks[j - 1][2])
        if best:
            hits.append(best)
    # drop overlapping hits, keep the higher score
    hits.sort(key=lambda h: (-h[0], h[1]))
    kept, taken = [], []
    for h in hits:
        if all(h[2] <= s or h[1] >= e for s, e in taken):
            kept.append(h)
            taken.append((h[1], h[2]))
    return sorted(kept, key=lambda h: h[1])


def snippet(text, start, end, ctx):
    a, b = max(0, start - ctx), min(len(text), end + ctx)
    s = text[a:start] + "[[" + text[start:end] + "]]" + text[end:b]
    return " ".join(s.split())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inputs", nargs="+", help="files, then search terms (terms are anything that is not a file)")
    ap.add_argument("--terms-file", help="one term per line")
    ap.add_argument("--expand", action="store_true", help="add spelling variants from variants.py")
    ap.add_argument("--min-score", type=float, default=75,
                    help="extra filter; letter-error limits (1 for short words, 2 for long) apply anyway")
    ap.add_argument("--context", type=int, default=80, help="characters of context each side")
    ap.add_argument("--max-hits", type=int, default=200)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    import os
    files = [x for x in a.inputs if os.path.exists(x)]
    raw_terms = [x for x in a.inputs if not os.path.exists(x)]
    if a.terms_file:
        raw_terms += [l.strip() for l in open(a.terms_file, encoding="utf-8") if l.strip() and not l.startswith("#")]
    if a.expand:
        from variants import build
        extra = []
        for t in raw_terms:
            extra += build(t)["devanagari"][:10]
        raw_terms = list(dict.fromkeys(raw_terms + extra))
    if not files or not raw_terms:
        sys.exit("Give at least one existing file and one search term.")
    terms = [Term(t) for t in raw_terms]

    total = 0
    results = []
    for path in files:
        for label, text in load_units(path):
            for term in terms:
                for score, s, e in search_unit(text, term, a.min_score):
                    loc = label or f"line {text.count(chr(10), 0, s) + 1}"
                    rec = {"file": path, "where": loc, "start": s, "term": term.raw, "score": round(score),
                           "match": text[s:e], "snippet": snippet(text, s, e, a.context)}
                    results.append(rec)
                    total += 1
                    if total >= a.max_hits:
                        break
    # same spot found by several variant terms -> keep one
    seen, uniq = set(), []
    for r in sorted(results, key=lambda r: -r["score"]):
        k = (r["file"], r["where"], r["start"])
        if k not in seen:
            seen.add(k)
            uniq.append(r)
    uniq.sort(key=lambda r: (r["file"], r["where"], r["start"]))
    if a.json:
        print(json.dumps(uniq, ensure_ascii=False, indent=1))
    else:
        for r in uniq:
            print(f"{r['file']} | {r['where']} | {r['score']} | {r['match']}\n    {r['snippet']}")
        print(f"\n{len(uniq)} hits")


if __name__ == "__main__":
    main()
