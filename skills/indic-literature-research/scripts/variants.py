#!/usr/bin/env python3
"""Turn one search word into every spelling a book or catalogue might use.

Input can be Devanagari, Gujarati, IAST (yakṣiṇī), ITRANS (yakShiNI) or plain English
spelling (yakshini). Output: Devanagari spelling variants, Gujarati script, scholarly
romanisations, and the loose English spellings used in archive.org titles.

  python3 variants.py यक्षिणी
  python3 variants.py yakṣiṇī --json
  python3 variants.py यक्षिणी --fts-query      # ready-made OR query for ia.py / archive.org

Needs: pip install indic-transliteration
Output is a starting list: check odd forms against Google / the books themselves.
"""
import argparse
import itertools
import json
import re
import sys

try:
    from indic_transliteration import sanscript as S
    from indic_transliteration.sanscript import transliterate as tr
except ImportError:
    sys.exit("Missing library: pip install --break-system-packages indic-transliteration")

from indictext import guj_to_dev, normalize, script_counts

HALANT = "्"

# Spelling swaps seen in Hindi books, folk (Shabar) texts and OCR. (from, to) applied to Devanagari.
DEV_SWAPS = [
    ("क्ष", "क्श"), ("क्ष", "ख"), ("क्ष", "छ"), ("क्ष", "कष"),
    ("ष", "श"), ("ष", "स"), ("श", "स"),
    ("ण", "न"), ("व", "ब"), ("य", "ज"),
    ("ऋ", "रि"), ("ृ", "्रि"), ("ज्ञ", "ग्य"),
    ("ी", "ि"), ("ि", "ी"), ("ू", "ु"), ("ु", "ू"),
    ("ं", "न्"), ("ं", "म्"),
    ("त्र", "तर"), ("न्त्र", "ंत्र"), ("न्त्र", "ंतर"),
]


def to_devanagari(word: str) -> str:
    c = script_counts(word)
    if c["gujarati"] > 0:
        return guj_to_dev(word)
    if c["devanagari"] > 0:
        return word
    if re.search(r"[āīūṛṝḷṃṁḥśṣṇṭḍñṅ]", word):
        return tr(word, S.IAST, S.DEVANAGARI)
    if re.search(r"[A-Z]", word[1:]):
        return tr(word, S.ITRANS, S.DEVANAGARI)
    # plain English spelling: guess via ITRANS on lower-case (approximate, review the result)
    w = word.lower().replace("ee", "I").replace("oo", "U").replace("aa", "A")
    w = w.replace("ksh", "kSh")
    w = re.sub(r"i\b", "I", w)  # Hindi feminine nouns end in long ī (yakshini -> यक्षिणी is checked by variants)
    dev = tr(w, S.ITRANS, S.DEVANAGARI)
    # retroflex ण after ष/ऋ/र is the usual Sanskrit spelling (yakshini -> यक्षिणी)
    return re.sub(r"(ष[ािीुूेैोौ]?)न", r"\1ण", dev)


def dev_variants(dev: str, limit: int = 40) -> list:
    """Apply single and double spelling swaps; keep unique results."""
    seen = {dev}
    singles = []
    for a, b in DEV_SWAPS:
        if a in dev:
            for i in [m.start() for m in re.finditer(re.escape(a), dev)]:
                v = dev[:i] + b + dev[i + len(a):]
                if v not in seen:
                    seen.add(v)
                    singles.append(v)
    doubles = []
    for v in singles:
        for a, b in DEV_SWAPS:
            if a in v:
                v2 = v.replace(a, b, 1)
                if v2 not in seen:
                    seen.add(v2)
                    doubles.append(v2)
    out = [dev] + singles + doubles
    return out[:limit]


def loose_roman(iast: str) -> list:
    """English-style spellings used in archive.org titles (yakshini, yakshni, yakshinee ...)."""
    base = iast.lower().replace("jñ", "gy").replace("ch", "\x00").replace("c", "ch").replace("\x00", "chh")
    table = {"ṣ": "sh", "ś": "sh", "ṇ": "n", "ñ": "n", "ṅ": "n", "ṭ": "t", "ḍ": "d",
             "ṃ": "m", "ṁ": "m", "ḥ": "h", "ṛ": "ri", "ā": "a", "ī": "i", "ū": "u"}
    simple = "".join(table.get(ch, ch) for ch in base)
    long_vowels = "".join({"ā": "aa", "ī": "ee", "ū": "oo"}.get(ch, table.get(ch, ch)) for ch in base)
    forms = {simple, long_vowels}
    # Hindi drops the final short 'a' (mantra -> mantr is rare, but tantra/mantra keep it in titles)
    for f in list(forms):
        forms.add(f.replace("sh", "s"))
        forms.add(re.sub(r"(?<=[^aeiou])i(?=[^aeiou]+[ie]$)", "", f))  # yakshini -> yakshni
        if f.endswith("i"):
            forms.add(f[:-1] + "ee")
        if f.endswith("a"):
            forms.add(f[:-1])
        forms.add(f.replace("v", "w"))
        forms.add(f.replace("ksh", "x"))
    return sorted(x for x in forms if x)


def build(word: str) -> dict:
    dev = normalize(to_devanagari(word.strip()))
    devs = dev_variants(dev)
    iast = tr(dev, S.DEVANAGARI, S.IAST)
    return {
        "input": word,
        "devanagari": devs,
        "gujarati": sorted({tr(d, S.DEVANAGARI, S.GUJARATI) for d in devs[:8]}),
        "iast": iast,
        "itrans": tr(dev, S.DEVANAGARI, S.ITRANS),
        "harvard_kyoto": tr(dev, S.DEVANAGARI, S.HK),
        "roman_loose": loose_roman(iast),
    }


def fts_query(v: dict, max_terms: int = 25) -> str:
    terms = v["devanagari"][:12] + v["gujarati"][:3] + v["roman_loose"]
    uniq = list(dict.fromkeys(terms))[:max_terms]
    return " OR ".join(f'"{t}"' if " " in t else t for t in uniq)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("words", nargs="+")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--fts-query", action="store_true", help="print one OR query per word")
    a = ap.parse_args()
    results = [build(w) for w in a.words]
    if a.fts_query:
        for v in results:
            print(fts_query(v))
        return
    if a.json:
        print(json.dumps(results, ensure_ascii=False, indent=1))
        return
    for v in results:
        print(f"== {v['input']}")
        print("Devanagari :", ", ".join(v["devanagari"]))
        print("Gujarati   :", ", ".join(v["gujarati"]))
        print("IAST/ITRANS:", v["iast"], "/", v["itrans"], "/", v["harvard_kyoto"])
        print("Roman loose:", ", ".join(v["roman_loose"]))


if __name__ == "__main__":
    main()
