"""Shared helpers for Hindi / Sanskrit / Gujarati text: normalising, fuzzy keys, script detection.

Used by variants.py, fuzzygrep.py and textcheck.py. Standard library only.
"""
import re
import unicodedata

DEV_START, DEV_END = 0x0900, 0x097F
GUJ_START, GUJ_END = 0x0A80, 0x0AFF
GUJ_TO_DEV_OFFSET = 0x180  # Gujarati block mirrors the Devanagari block

HALANT = "्"
NUKTA = "़"
ANUSVARA = "ं"
CHANDRABINDU = "ँ"
VISARGA = "ः"
ZW = dict.fromkeys(map(ord, "‌‍​﻿"), None)

# Dependent vowel signs (matras) in Devanagari
MATRAS = set(chr(c) for c in range(0x093E, 0x094D)) | {"ॢ", "ॣ", "ॕ", "ॖ", "ॗ"}
INDEP_VOWELS = set(chr(c) for c in range(0x0904, 0x0915)) | {"ॠ", "ॡ"}

# Nasal consonant + halant before a consonant of its own class -> anusvara (संध्या == सन्ध्या)
_NASAL_CLASS = {
    "ङ": "कखगघ", "ञ": "चछजझ", "ण": "टठडढ", "न": "तथदध", "म": "पफबभ",
}
_NASAL_RE = re.compile("(" + "|".join(_NASAL_CLASS) + ")" + HALANT + "(?=[" + "".join(_NASAL_CLASS.values()) + "])")

# Letters that scanned-book OCR and folk spelling commonly confuse.
# Each group is collapsed to its first letter when building a fuzzy key.
CONFUSION_GROUPS = [
    "बव",      # ब / व
    "धघ",      # ध / घ  (साधन -> साघन)
    "मभ",      # म / भ
    "षपश",     # ष / प / श  (ष often OCR'd as प)
    "शस",      # श / स  (folk spelling)
    "णन",      # ण / न
    "यज",      # य / ज  (यक्ष -> जख folk form)
]
# Merge overlapping groups transitively (union-find) so every letter maps to one representative.
_parent = {}


def _find(c):
    while _parent.setdefault(c, c) != c:
        c = _parent[c]
    return c


for _grp in CONFUSION_GROUPS:
    for _ch in _grp[1:]:
        _parent[_find(_ch)] = _find(_grp[0])
_CONF_MAP = {ch: _find(ch) for ch in list(_parent)}

DIGITS = str.maketrans("०१२३४५६७८९૦૧૨૩૪૫૬૭૮૯", "01234567890123456789")


def guj_to_dev(text: str) -> str:
    out = []
    for ch in text:
        c = ord(ch)
        if GUJ_START <= c <= GUJ_END:
            out.append(chr(c - GUJ_TO_DEV_OFFSET))
        else:
            out.append(ch)
    return "".join(out)


def script_counts(text: str) -> dict:
    counts = {"devanagari": 0, "gujarati": 0, "latin": 0, "arabic": 0, "other": 0}
    for ch in text:
        if not ch.isalpha() and unicodedata.category(ch)[0] != "M":
            continue
        c = ord(ch)
        if DEV_START <= c <= DEV_END:
            counts["devanagari"] += 1
        elif GUJ_START <= c <= GUJ_END:
            counts["gujarati"] += 1
        elif c < 0x250:
            counts["latin"] += 1
        elif 0x0600 <= c <= 0x06FF or 0x0750 <= c <= 0x077F:
            counts["arabic"] += 1
        else:
            counts["other"] += 1
    return counts


def normalize(text: str) -> str:
    """Spelling-level normalisation. Keeps vowel signs; safe for exact-ish matching."""
    t = unicodedata.normalize("NFC", text).translate(ZW)
    t = guj_to_dev(t)
    t = unicodedata.normalize("NFD", t).replace(NUKTA, "")   # क़ -> क, ड़ -> ड
    t = unicodedata.normalize("NFC", t)
    t = t.replace(CHANDRABINDU, ANUSVARA)
    t = _NASAL_RE.sub(ANUSVARA, t)
    t = t.translate(DIGITS)
    t = t.replace("॥", " ").replace("।", " ")
    return t


def fuzzy_key(word: str) -> str:
    """Consonant skeleton: drops vowel signs, halant, anusvara, visarga; merges confusable letters.

    'मंत्र', 'मन्त्र', 'मत्र', 'मंतर' all give 'मतर'.  Use for OCR-damaged text.
    """
    w = normalize(word)
    w = w.replace("रव", "ख")  # ख is often OCR'd as र + व
    out = []
    for ch in w:
        if ch in MATRAS or ch in (HALANT, ANUSVARA, VISARGA):
            continue
        if ch in INDEP_VOWELS:
            # keep only the fact that a vowel starts the word
            if not out:
                out.append("अ")
            continue
        if DEV_START <= ord(ch) <= DEV_END:
            out.append(_CONF_MAP.get(ch, ch))
        elif ch.isalnum():
            out.append(ch.lower())
    return "".join(out)


TOKEN_RE = re.compile("[\\u0900-\\u0963\\u0966-\\u097F\\u0A80-\\u0AFF\\w]+")  # danda । ॥ excluded


def tokens(text: str):
    """Yield (token, start, end) for words in text."""
    for m in TOKEN_RE.finditer(text):
        yield m.group(0), m.start(), m.end()
