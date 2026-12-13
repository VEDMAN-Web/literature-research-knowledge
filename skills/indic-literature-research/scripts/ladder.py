#!/usr/bin/env python3
"""Search ladder: try a word in many forms, round by round, and show what each round adds.

Rounds
  R0 base word   if the word given is inflected (मन्त्रस्य, यक्षिणियों), also try its base form(s)
  R1 exact       the word as given
  R2 spelling    spelling variants (variants.py): ष/श/स, ण/न, ी/ि, क्ष/ख/छ, य/ज, anusvara ...
                 + Gujarati script + loose English spellings (archive only)
  R3 grammar     Sanskrit declensions + sandhi, Hindi plural/oblique/verb forms,
                 Gujarati case endings (morph.py)
  R4 grammar of spellings   grammar forms of the top spelling variants
  R5 fuzzy       (local text only) OCR-damaged forms and the word inside compounds

  python3 ladder.py local text/*.jsonl --word मन्त्र --word यक्षिणी
  python3 ladder.py archive साधना --pages 1 --save ladder_sadhana.json
  python3 ladder.py archive "सुरसुन्दरी" --rounds R1,R2,R3        # choose rounds

Speed: local ~10 s per word per 300-page book. Archive ~10-15 s per form, so default 15 forms/round
(about 10 minutes per word for all rounds); raise --max-per-round for exhaustive runs.
Archive mode remembers which forms actually had hits (~/.cache/indic-research/productive_forms.json)
and tries those first next time. archive.org full-text search has no wildcard/stem search
(यक्षिण* matches only the literal "यक्षिण"), which is why every form is generated.
"""
import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from indictext import normalize  # noqa: E402
from morph import forms, guess_lemmas  # noqa: E402
from variants import build  # noqa: E402

CACHE = os.path.expanduser("~/.cache/indic-research/productive_forms.json")
ALL_ROUNDS = ["R0", "R1", "R2", "R3", "R4", "R5"]


def plan(word, for_archive, max_per_round):
    """Ordered rounds: list of (round, [terms]). Each term appears only in its first round."""
    v = build(word)
    main_dev = v["devanagari"][0]
    rounds = []
    lemmas = [l for l in guess_lemmas(word) if normalize(l) != normalize(word)][:3]
    rounds.append(("R0", lemmas))
    rounds.append(("R1", [word]))
    spell = v["devanagari"][1:]
    if for_archive:
        spell = spell[:12] + v["gujarati"][:3] + v["roman_loose"][:4]
    rounds.append(("R2", spell))
    f = forms(main_dev)
    glued = ("का", "की", "के", "को", "से", "में", "मे", "पर", "ने")
    hi_plain = [g for g in f["hi"] if not g.endswith(glued)]
    hi_glued = [g for g in f["hi"] if g.endswith(glued)]
    # alternate languages so a per-round cap still covers Sanskrit, Hindi and Gujarati
    gram = interleave(f["sa"], hi_plain, f["gu"]) + hi_glued
    rounds.append(("R3", gram))
    g2 = []
    for sv in v["devanagari"][1:4]:
        f2 = forms(sv, langs=("sa", "hi"), glue=False)
        g2 += interleave(f2["sa"], f2["hi"])
    rounds.append(("R4", g2))
    if not for_archive:
        rounds.append(("R5", [word]))
    seen, out = set(), []
    for name, terms in rounds:
        uniq = []
        for t in terms:
            # local search normalises (Gujarati == Devanagari); archive search is literal
            k = None if name == "R5" else (t if for_archive else normalize(t))
            if k is not None and k in seen:
                continue
            if k is not None:
                seen.add(k)
            uniq.append(t)
        out.append((name, uniq[:max_per_round]))
    return out


def interleave(*lists):
    out = []
    for i in range(max((len(l) for l in lists), default=0)):
        for l in lists:
            if i < len(l):
                out.append(l[i])
    return out


# ---------------- local files ----------------
def run_local(a):
    from fuzzygrep import Term, load_units, search_unit, snippet
    units = [(p, lbl, txt) for p in a.files for lbl, txt in load_units(p)]
    for word in a.word:
        print(f"\n######## {word}")
        found = {}
        table = []
        for rnd, terms in plan(word, False, a.max_per_round):
            if rnd not in a.rounds:
                continue
            min_s = a.min_score if rnd == "R5" else 100   # R0-R4 = exact after spelling normalisation
            productive, new = [], 0
            for t in terms:
                term = Term(t)
                got = 0
                for path, lbl, txt in units:
                    for score, s, e in search_unit(txt, term, min_s):
                        if rnd != "R5" and score < 100:
                            continue
                        key = (path, lbl, s)
                        got += 1
                        if key not in found:
                            loc = lbl or f"line {txt.count(chr(10), 0, s) + 1}"
                            found[key] = (rnd, round(score), path, loc, txt[s:e], snippet(txt, s, e, a.context))
                            new += 1
                if got:
                    productive.append(f"{t}({got})")
            table.append((rnd, len(terms), productive, new))
        print(f"{'round':6} {'tried':>5} {'new':>5}  productive forms")
        for rnd, n, prod, new in table:
            print(f"{rnd:6} {n:5} {new:5}  {', '.join(prod[:12])}{' …' if len(prod) > 12 else ''}")
        print(f"total distinct places: {len(found)}")
        for rnd, score, path, loc, m, snip in sorted(found.values(), key=lambda r: (r[2], r[3]))[: a.show]:
            print(f"  [{rnd} {score}] {path} | {loc} | {m}\n      {snip}")


# ---------------- archive.org ----------------
def load_cache():
    try:
        return json.load(open(CACHE, encoding="utf-8"))
    except Exception:
        return {}


def save_cache(c):
    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    json.dump(c, open(CACHE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def run_archive(a):
    from ia import fts_page
    cache = load_cache()
    for word in a.word:
        print(f"\n######## {word}  (archive.org full text)")
        items, table = {}, []
        known = cache.get(normalize(word), {})
        for rnd, terms in plan(word, True, a.max_per_round):
            if rnd not in a.rounds:
                continue
            terms = sorted(terms, key=lambda t: -known.get(t, 0))  # productive-first
            productive, new_items = [], 0
            for t in terms:
                q = f'"{t}"' if " " in t else t
                total = 0
                for p in range(1, a.pages + 1):
                    try:
                        hits = fts_page(q, p, a.hits)
                    except Exception as e:
                        print(f"  ! {t}: {e}", file=sys.stderr)
                        break
                    total = hits.get("total") or 0
                    for h in hits.get("hits", []):
                        fl = h["fields"]
                        it = items.get(fl["identifier"])
                        if it is None:
                            new_items += 1
                            it = items[fl["identifier"]] = {
                                "identifier": fl["identifier"], "title": fl.get("title"),
                                "first_round": rnd, "forms": {}, "snippets": []}
                        it["forms"][t] = it["forms"].get(t, 0) + 1
                        for snip in (h.get("highlight") or {}).get("text", [])[:2]:
                            if len(it["snippets"]) < 4:
                                it["snippets"].append(" ".join(snip.replace("{{{", "[[").replace("}}}", "]]").split()))
                    if len(hits.get("hits", [])) < a.hits:
                        break
                known[t] = total
                if total:
                    productive.append(f"{t}({total})")
                time.sleep(0.2)
            table.append((rnd, len(terms), productive, new_items))
        cache[normalize(word)] = known
        save_cache(cache)
        print(f"{'round':6} {'tried':>5} {'new books':>9}  forms with hits (pages-with-hits in all archive.org)")
        for rnd, n, prod, new in table:
            print(f"{rnd:6} {n:5} {new:9}  {', '.join(prod[:10])}{' …' if len(prod) > 10 else ''}")
        ranked = sorted(items.values(), key=lambda i: (-len(i["forms"]), -sum(i["forms"].values())))
        print(f"total books: {len(ranked)}")
        for it in ranked[: a.show]:
            print(f"  {it['identifier']} | {it['title']} | found in {it['first_round']} | forms={list(it['forms'])[:5]}")
            if it["snippets"]:
                print(f"      {it['snippets'][0][:200]}")
        if a.save:
            json.dump({"word": word, "rounds": [{"round": r, "tried": n, "productive": p, "new": nw}
                                                 for r, n, p, nw in table], "items": ranked},
                      open(a.save if len(a.word) == 1 else f"{os.path.splitext(a.save)[0]}_{word}.json", "w",
                           encoding="utf-8"), ensure_ascii=False, indent=1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="mode", required=True)
    p = sub.add_parser("local", help="search downloaded / OCR'd text files")
    p.add_argument("files", nargs="+")
    p.add_argument("--word", action="append", required=True)
    p.add_argument("--min-score", type=float, default=75, help="extra threshold for R5 fuzzy")
    p.add_argument("--context", type=int, default=70)
    p.add_argument("--show", type=int, default=60)
    p.add_argument("--max-per-round", type=int, default=120)
    p.add_argument("--rounds", default=",".join(ALL_ROUNDS))
    p = sub.add_parser("archive", help="search inside all archive.org books")
    p.add_argument("word", nargs="+")
    p.add_argument("--pages", type=int, default=1, help="result pages per form (100 hits each)")
    p.add_argument("--hits", type=int, default=100)
    p.add_argument("--max-per-round", type=int, default=15,
                   help="forms per round; each form is one archive.org query (~10-15 s)")
    p.add_argument("--show", type=int, default=30)
    p.add_argument("--rounds", default="R0,R1,R2,R3,R4")
    p.add_argument("--save")
    a = ap.parse_args()
    a.rounds = set(a.rounds.split(","))
    if a.mode == "local":
        run_local(a)
    else:
        run_archive(a)


if __name__ == "__main__":
    main()
