#!/usr/bin/env python3
"""Is this extracted / OCR text usable, or must the pages be re-OCR'd from images?

  python3 textcheck.py book_djvu.txt
  python3 textcheck.py pages.jsonl --per-page        # find the bad pages only
  pdftotext file.pdf - | python3 textcheck.py -

Verdicts
  GOOD        read and search normally
  FUZZY       usable, but search with fuzzygrep.py (OCR slips like मत्र for मंत्र)
  RE-OCR      the text layer is broken: run ocr_pdf.py on the page images
Problems it detects
  legacy-font   Latin junk from Kruti Dev / Chanakya style fonts ("dkyh" for काली)
  glyph-codes   digits / &#NN; codes inside words ("5थान", "मं&#24;")
  dropped-matras vowel signs lost in extraction ("क लए" for "के लिए")
  low-words     few real Hindi/Sanskrit words (heavy OCR damage)
  no-text       nothing to read (image-only PDF)
"""
import argparse
import gzip
import json
import re
import sys

from indictext import normalize, script_counts, tokens

# Very common Hindi + Sanskrit function words and ritual words. A healthy text hits these often.
COMMON = set("""
के की का है हैं में और को से यह वह पर लिए करें करे कर करना करने किया जाता जाती जाए होता होती हो हुए हुई भी तो
ही नहीं एक इस उस इसके उसके जो जब तब अपने आप साधक साधना सिद्धि मंत्र मन्त्र जप माला दिन रात्रि पूजा देवी ॐ स्वाहा
नमः च तु वा अपि इति तत् यत् सः सा ते मे न हि तथा एव अथ यदि सर्व सर्वं श्री फट् हुं ह्रीं क्लीं श्रीं ऐं वषट् विधि प्रयोग
""".split())
COMMON = {normalize(w) for w in COMMON}

KRUTI_HINTS = re.compile(r"\b(ds|dk|dh|gS|esa|vkSj|ugha|fd|;g|tks|fy,|djs|ea=|lk/kuk)\b")
GLYPH_CODE = re.compile(r"&#\d+;|[ऀ-ॿ][0-9@\\%$]+[ऀ-ॿ]|[0-9]+[क-ह]")
SINGLE_CONS = re.compile(r"^[क-ह]$")


def read_input(path):
    if path == "-":
        return [(None, sys.stdin.read())]
    opener = gzip.open if path.endswith(".gz") else open
    with opener(path, "rt", encoding="utf-8", errors="replace") as f:
        if path.endswith(".jsonl") or path.endswith(".jsonl.gz"):
            return [(json.loads(l).get("page"), json.loads(l).get("text", "")) for l in f if l.strip()]
        return [(None, f.read())]


def assess(text: str) -> dict:
    sc = script_counts(text)
    indic = sc["devanagari"] + sc["gujarati"]
    letters = indic + sc["latin"] + sc["arabic"] + sc["other"]
    toks = [normalize(t) for t, _, _ in tokens(text)]
    indic_toks = [t for t in toks if re.search(r"[ऀ-ॿ]", t)]
    n = max(len(indic_toks), 1)
    common_rate = sum(t in COMMON for t in indic_toks) / n
    single_rate = sum(bool(SINGLE_CONS.match(t)) for t in indic_toks) / n
    glyph_hits = len(GLYPH_CODE.findall(text))
    kruti_hits = len(KRUTI_HINTS.findall(text))
    problems = []
    if letters < 40:
        problems.append("no-text")
    if sc["latin"] > indic and kruti_hits >= 5:
        problems.append("legacy-font")
    if glyph_hits >= max(5, n * 0.01):
        problems.append("glyph-codes")
    if single_rate > 0.08:
        problems.append("dropped-matras")
    if indic_toks and common_rate < 0.06:
        problems.append("low-words")
    if set(problems) & {"no-text", "legacy-font", "glyph-codes", "dropped-matras"}:
        verdict = "RE-OCR"
    elif "low-words" in problems or common_rate < 0.22:
        verdict = "FUZZY"
    else:
        verdict = "GOOD"
    return {
        "verdict": verdict,
        "problems": problems,
        "indic_share": round(indic / max(letters, 1), 2),
        "common_word_rate": round(common_rate, 3),
        "single_consonant_rate": round(single_rate, 3),
        "glyph_code_hits": glyph_hits,
        "legacy_font_hits": kruti_hits,
        "chars": len(text),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("path", help="txt, txt.gz, pages .jsonl, or - for stdin")
    ap.add_argument("--per-page", action="store_true", help="for .jsonl: report each page")
    a = ap.parse_args()
    pages = read_input(a.path)
    if a.per_page:
        bad = []
        for pg, txt in pages:
            r = assess(txt)
            print(f"page {pg}: {r['verdict']} {','.join(r['problems'])}")
            if r["verdict"] == "RE-OCR":
                bad.append(str(pg))
        print("RE-OCR pages:", ",".join(bad) if bad else "none")
    else:
        r = assess("\n".join(t for _, t in pages))
        print(json.dumps(r, ensure_ascii=False))


if __name__ == "__main__":
    main()
