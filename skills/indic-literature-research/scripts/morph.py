#!/usr/bin/env python3
"""Grammatical forms of ANY word in Sanskrit, Hindi and Gujarati, so a search also finds
the word when a book inflects it (मन्त्रस्य, मन्त्रेण, मंत्रों, મંત્રોની, यक्षिण्यै, साधनाओं ...).

  python3 morph.py मन्त्र                 # all languages
  python3 morph.py साधना --lang hi,gu     # only Hindi + Gujarati
  python3 morph.py करना                   # Hindi verb (-ना) forms too
  python3 morph.py કરવું                   # Gujarati verb (-વું) forms too
  python3 morph.py यक्षिणियों --lemma       # guess the base word from an inflected form
  python3 morph.py आत्मन् --json

How it works: it looks at how the word ends (-a, -ā, -i, -ī, -u, -ū, -n, -s, Hindi -nā verb,
Gujarati -vũ verb) and applies the standard endings of that class. Gender is not known in
advance, so it produces the forms of every likely class — fine for searching, since
non-existent forms simply get no hits. Irregular words (e.g. जाना → गया) are not covered;
add their forms by hand.

Rules used (summary):
  Sanskrit  nouns: a-stem (m/n), ā-stem f, i-stem (m/f), ī-stem f, u-stem, ū-stem f, n-stem, s-stem;
            ण/न by the natva rule; word-end sandhi (म् → ं, अः → ओ / अ, त् → द्).
  Hindi     plural/oblique (-ों, -ें, -एँ/-एं, -ओं, -ियाँ/-ियां, -ियों, -ुएँ, -ुओं), masc -ā → -े;
            -ना verbs (ता/ती/ते, past, subjunctive, future, कर/के, ने/नी);
            postpositions glued on, as in older prints (देवताओंकी, मंत्रका).
  Gujarati  attached case endings (-ओ, -नो/-नी/-नुं/-ना/-नां, -ने, -ए, -थी, -मां, -माथी, plural + case);
            -ो/-ुं nouns → -ा; -वुं verbs.
"""
import argparse
import json
import re
import sys
import unicodedata

try:
    from indic_transliteration import sanscript as S
    from indic_transliteration.sanscript import transliterate as tr
except ImportError:
    sys.exit("Missing library: pip install --break-system-packages indic-transliteration")

from indictext import guj_to_dev, normalize

HAL = "्"
VOWEL_SIGN = {"अ": "", "आ": "ा", "इ": "ि", "ई": "ी", "उ": "ु", "ऊ": "ू", "ऋ": "ृ",
              "ए": "े", "ऐ": "ै", "ओ": "ो", "औ": "ौ"}
MATRA_CHARS = set("ािीुूृेैोौ")
CONS = re.compile(r"[क-हक़-य़]$")


def ends_consonant(w):
    """Last letter is a consonant carrying the inherent a (no matra, no halant)."""
    return bool(CONS.search(w))


def join(base, suf):
    """Attach an ending. Endings are written with independent vowels (आय, एण, ओं);
    after a consonant they turn into vowel signs (मन्त्र + आय = मन्त्राय)."""
    if not suf:
        return base
    head = suf[0]
    if head in VOWEL_SIGN:
        if base.endswith(HAL):
            base = base[:-1]
            return base + VOWEL_SIGN[head] + suf[1:]
        if ends_consonant(base):
            return base + VOWEL_SIGN[head] + suf[1:]
    return base + suf


# ---------------- Sanskrit ----------------
SA = {
    "a_m": ["अः", "अम्", "एण", "आय", "आत्", "अस्य", "ए", "अ", "औ", "आभ्याम्", "अयोः",
            "आः", "आन्", "ऐः", "एभ्यः", "आणाम्", "एषु"],
    "a_n": ["अम्", "ए", "आणि"],
    "aa_f": ["आ", "आम्", "अया", "आयै", "आयाः", "आयाम्", "ए", "आभ्याम्", "अयोः",
             "आः", "आभिः", "आभ्यः", "आणाम्", "आसु"],
    "i": ["इः", "इम्", "इणा", "्या", "अये", "्यै", "एः", "्याः", "औ", "्याम्", "ए", "ई",
          "इभ्याम्", "्योः", "अयः", "ईन्", "ईः", "इभिः", "इभ्यः", "ईणाम्", "इषु"],
    "ii_f": ["ई", "ईम्", "्या", "्यै", "्याः", "्याम्", "इ", "्यौ", "ईभ्याम्", "्योः",
             "्यः", "ईः", "ईभिः", "ईभ्यः", "ईणाम्", "ईषु"],
    "u": ["उः", "उम्", "उणा", "्वा", "अवे", "्वै", "ओः", "्वाः", "औ", "्वाम्", "ओ", "ऊ",
          "उभ्याम्", "्वोः", "अवः", "ऊन्", "ऊः", "उभिः", "उभ्यः", "ऊणाम्", "उषु"],
    "uu_f": ["ऊः", "ऊम्", "्वा", "्वै", "्वाः", "्वाम्", "उ", "्वौ", "्वः", "ऊभिः", "ऊभ्यः", "ऊणाम्", "ऊषु"],
}
NATVA_TRIGGER = set("रषऋॠ") | {"ृ", "ॄ"}
NATVA_BLOCK = set("चछजझञटठडढणतथदधनलशस")


def natva(stem, form):
    """Endings above are written with ण; use न unless the natva rule makes it ण."""
    last = max((i for i, ch in enumerate(stem) if ch in NATVA_TRIGGER), default=-1)
    retroflex = last >= 0 and not (set(stem[last + 1:]) & NATVA_BLOCK)
    if retroflex:
        return form
    return stem + form[len(stem):].replace("ण", "न")


def sandhi_forms(form):
    """Word-end sandhi: how the same form appears before the next word."""
    out = {form}
    if form.endswith("म्"):
        out.add(form[:-2] + "ं")
    if form.endswith("ः"):
        b = form[:-1]
        if ends_consonant(b):            # -अः -> -ओ / -अ
            out |= {b + "ो", b}
        elif b.endswith("ा"):            # -आः -> -आ
            out.add(b)
        else:                            # -इः/-उः/-ईः ... -> -इर् etc.
            out.add(b + "र्")
    if form.endswith("त्"):
        out.add(form[:-2] + "द्")
    return out


def sanskrit_forms(w):
    out = set()

    def add(stem, endings):
        for e in endings:
            f = join(stem, e)
            f = natva(stem, f)
            out.update(sandhi_forms(f))

    if w.endswith("ा"):
        add(w[:-1], SA["aa_f"])
    elif w.endswith("ी"):
        add(w[:-1], SA["ii_f"])
    elif w.endswith("ि"):
        add(w[:-1], SA["i"])
    elif w.endswith("ू"):
        add(w[:-1], SA["uu_f"])
    elif w.endswith("ु"):
        add(w[:-1], SA["u"])
    elif w.endswith("न्"):        # आत्मन्, ब्रह्मन्, राजन्
        b = w[:-2]
        add(b, ["आ", "आनम्", "आनौ", "आनः", "अना", "अने", "अनः", "अनि", "अनाम्", "अभिः", "असु", "अन्"])
    elif w.endswith("स्"):        # मनस्, अप्सरस्
        b = w[:-1]
        add(b, ["आ", "ए", "अः", "इ", "अम्", "औ", "आम्", "आंसि"])
        add(w[:-2], ["आः", "अः", "ओभिः", "अःसु"])
    elif w.endswith(HAL):
        add(w[:-1], ["आ", "ए", "अः", "इ", "अम्", "औ", "आम्"])
    elif ends_consonant(w):
        add(w, SA["a_m"] + SA["a_n"])
    out.discard("")
    return out


# ---------------- Hindi ----------------
HI_POST = ["का", "की", "के", "को", "से", "में", "मे", "पर", "ने"]


def hindi_forms(w, glue=True):
    out = set()
    obliques = {w}
    if w.endswith("ा"):
        b = w[:-1]
        obliques |= {join(b, "ए"), join(b, "ओं")}           # masc: लड़के, लड़कों
        obliques |= {w + "एँ", w + "एं", w + "ओं"}           # fem: साधनाएँ, साधनाओं
    elif w.endswith("ी"):
        b = w[:-1]
        obliques |= {b + "ियाँ", b + "ियां", b + "ियों", w + "यों"}   # यक्षिणियाँ / स्वामियों
    elif w.endswith("ि"):
        obliques |= {w + "याँ", w + "यां", w + "यों"}         # सिद्धियाँ
    elif w.endswith("ु") or w.endswith("ू"):
        b = w[:-1]
        obliques |= {b + "ुएँ", b + "ुएं", b + "ुओं"}          # वस्तुएँ
    elif ends_consonant(w) or w.endswith(HAL):
        b = w[:-1] if w.endswith(HAL) else w
        obliques |= {join(b, "ओं"), join(b, "ें")}            # मंत्रों, बातें
    out |= obliques
    if w.endswith("ना") and len(w) > 2:                       # verb infinitive
        out |= hindi_verb(w[:-2])
    if glue:
        for o in list(obliques):
            for p in HI_POST:
                out.add(o + p)
    return out


def hindi_verb(r):
    out = {r}
    out |= {r + s for s in ["ता", "ती", "ते", "तीं", "ना", "नी", "ने", "कर", "के", "ेगा", "ेगी", "ेंगे",
                            "ेंगी", "ूँगा", "ूंगा", "ें", "ो", "िए", "िये", "ते हुए"]}
    if r[-1] in MATRA_CHARS or r[-1] in VOWEL_SIGN:               # vowel-final root (खा, पी)
        out |= {r + s for s in ["या", "यी", "ई", "ये", "ए", "एँ", "एं", "एगा", "एगी", "एंगे", "ओ"]}
    else:
        out |= {join(r, s) for s in ["आ", "ई", "ए", "ईं", "एँ", "एं", "एगा", "एगी", "एंगे", "ओ", "इए", "इये"]}
    return out


# ---------------- Gujarati (generated in Devanagari, converted at the end) ----------------
GU_CASE = ["नो", "नी", "नुं", "ना", "नां", "ने", "थी", "मां", "माथी", "मांथी"]


def gujarati_forms(w):
    out = set()
    if w.endswith("वुं") and len(w) > 3:                       # verb: करवुं
        r = w[:-3]
        out |= {r}
        out |= {join(r, s) for s in ["ए", "ओ", "उं", "ई", "ईने", "आय", "एलुं", "एली", "एलो"]}
        out |= {r + s for s in ["वा", "वानुं", "वानो", "वानी", "शे", "शो", "ीश", "तो", "ती", "तुं", "ता",
                                "्युं", "्यो", "्यां", "्या", "्यु"]}
        return out
    out.add(w)
    if w.endswith("ो"):            # masc -o: छोकरो -> छोकरा (case forms built on -ा)
        bases = {w[:-1] + "ा"}
    elif w.endswith("ुं"):         # neuter -ũ: छोकरुं -> छोकरां / छोकरा
        bases = {w[:-2] + "ा"}
        out.add(w[:-2] + "ां")
    else:
        bases = {w}
    for b in bases:
        out.add(b)
        plural = join(b, "ओ")
        out.add(plural)
        out.add(join(b, "ए"))      # instrumental / ergative
        for c in GU_CASE:
            out.add(b + c)
            out.add(plural + c)
    return out


# ---------------- lemma guessing ----------------
LEMMA_RULES = [  # (ending, replacement) tried in order; Hindi + Sanskrit + Gujarati
    ("ियाँ", "ी"), ("ियां", "ी"), ("ियों", "ी"), ("ाएँ", "ा"), ("ाएं", "ा"), ("ाओं", "ा"),
    ("ुएँ", "ु"), ("ुओं", "ु"), ("ों", ""), ("ें", ""),
    ("स्य", ""), ("ेण", ""), ("ेन", ""), ("ाय", ""), ("ात्", ""), ("ानाम्", ""), ("ाणाम्", ""),
    ("ेषु", ""), ("ैः", ""), ("ाः", ""), ("ः", ""), ("म्", ""), ("ं", ""),
    ("्यै", "ी"), ("्याः", "ी"), ("्या", "ी"), ("ीम्", "ी"), ("ीनाम्", "ी"), ("ीणाम्", "ी"),
    ("ायाः", "ा"), ("ायै", "ा"), ("या", "ा"),
    ("ओनो", ""), ("ओनी", ""), ("ओमां", ""), ("नो", ""), ("नी", ""), ("ने", ""), ("मां", ""), ("थी", ""),
    ("ामांथी", "ो"), ("ाओ", "ो"), ("ो", ""),      # Gujarati plural -ो / masc -ा oblique
]


def _strip_once(w):
    out = []
    for p in HI_POST:                      # glued postposition first (देवताओंकी -> देवताओं)
        if w.endswith(p) and len(w) > len(p) + 1:
            out.append(w[: -len(p)])
    for end, rep in LEMMA_RULES:
        if w.endswith(end) and len(w) > len(end) + 1:
            out.append(w[: -len(end)] + rep)
    return out


def guess_lemmas(w):
    """Candidate base words, most likely first (two rounds: postposition, then case/plural)."""
    w = unicodedata.normalize("NFC", guj_to_dev(w))
    first = _strip_once(w)
    second = [y for x in first for y in _strip_once(x)]
    cands = [c for c in first + second if len(c) >= 2]
    # prefer candidates that are themselves 'clean' (end in a vowel sign or consonant, not a halant)
    return list(dict.fromkeys(cands))


# ---------------- main API ----------------
def _both_spellings(fs):
    """Books print both मन्त्र and मंत्र: add the anusvara spelling of every form."""
    return fs | {normalize(f) for f in fs}


def forms(word, langs=("sa", "hi", "gu"), glue=True):
    """Return {"sa": [...], "hi": [...], "gu": [...]} — Gujarati forms in Gujarati script.
    The word's own spelling is kept (मन्त्र stays मन्त्र); anusvara spellings are added."""
    w = unicodedata.normalize("NFC", guj_to_dev(word.strip()))
    res = {}
    if "sa" in langs:
        res["sa"] = sorted(_both_spellings(sanskrit_forms(w)) - {w})
    if "hi" in langs:
        res["hi"] = sorted(_both_spellings(hindi_forms(w, glue)) - {w})
    if "gu" in langs:
        res["gu"] = sorted({tr(f, S.DEVANAGARI, S.GUJARATI) for f in _both_spellings(gujarati_forms(w))} -
                           {tr(w, S.DEVANAGARI, S.GUJARATI)})
    return res


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("words", nargs="+")
    ap.add_argument("--lang", default="sa,hi,gu", help="any of sa,hi,gu")
    ap.add_argument("--no-glue", action="store_true", help="skip Hindi forms with postposition glued on")
    ap.add_argument("--lemma", action="store_true", help="guess the base word(s) of an inflected form")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    langs = tuple(a.lang.split(","))
    for word in a.words:
        if a.lemma:
            lem = guess_lemmas(word)
            if re.search(r"[\u0A80-\u0AFF]", word):
                lem = [tr(x, S.DEVANAGARI, S.GUJARATI) for x in lem]
            print(word, "->", ", ".join(lem) or "(no rule matched)")
            continue
        f = forms(word, langs, not a.no_glue)
        if a.json:
            print(json.dumps({"word": word, **f}, ensure_ascii=False, indent=1))
        else:
            print(f"== {word}")
            for k, v in f.items():
                print(f"{k} ({len(v)}): {', '.join(v)}")


if __name__ == "__main__":
    main()
