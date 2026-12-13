#!/usr/bin/env python3
"""Triage: which books are worth opening? Run many inside-text searches, then rank books
by (1) title relevance, (2) how many different searches hit them, (3) signal words in the
matching passages. Read the snippets, open only books you are 50-70% sure about.

archive.org search syntax (tested): words separated by spaces = ALL on the same page
(यक्षिणी शीघ्र); "quoted phrase" = exact phrase; AND / OR / NOT / * are NOT supported.

  python3 triage.py --subjects यक्षिणी योगिनी अप्सरा परी \
                    --modifiers शीघ्र सरल "सात दिन" "तीन दिन" तत्काल \
                    --title-words yakshini yogini apsara pari यक्षिणी योगिनी अप्सरा परी sadhana साधना tantra तंत्र \
                    --signal शीघ्र सरल तुरन्त तत्काल दिन रात्रि प्रत्यक्ष सिद्धि \
                    --save notes/triage.json --show 40

Each subject x modifier pair is one query (plus each subject alone with --solo). archive.org needs
20-40 s per search; 4 run in parallel (--workers). Progress goes to stderr; partial results to <save>.partial.
Re-running with --load notes/triage.json re-ranks without searching again.
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from indictext import normalize  # noqa: E402


def run_queries(queries, pages, hits, workers=4, save=None, items=None):
    """Run searches in parallel (archive.org takes 20-40 s per search); save after each one."""
    import concurrent.futures as cf
    import threading
    from ia import fts_page
    items = items if items is not None else {}
    lock = threading.Lock()
    done = [0]

    def one(q):
        got, tot = [], 0
        for p in range(1, pages + 1):
            try:
                res = fts_page(q, p, hits)
            except Exception as e:
                return q, got, f"error {e}"
            tot = res.get("total") or 0
            got += res.get("hits", [])
            if len(res.get("hits", [])) < hits:
                break
        return q, got, tot

    with cf.ThreadPoolExecutor(max_workers=workers) as ex:
        for fut in cf.as_completed([ex.submit(one, q) for q in queries]):
            q, hits_list, tot = fut.result()
            with lock:
                for h in hits_list:
                    f = h["fields"]
                    it = items.setdefault(f["identifier"], {"identifier": f["identifier"], "title": f.get("title") or "",
                                                           "downloads": f.get("downloads") or 0, "queries": {},
                                                           "snippets": []})
                    it["queries"][q] = it["queries"].get(q, 0) + 1
                    for sn in (h.get("highlight") or {}).get("text", [])[:2]:
                        sn = " ".join(sn.replace("{{{", "[[").replace("}}}", "]]").split())
                        if sn not in it["snippets"] and len(it["snippets"]) < 8:
                            it["snippets"].append(sn)
                done[0] += 1
                print(f"[{done[0]}/{len(queries)}] {q}: {tot}", file=sys.stderr, flush=True)
                if save:
                    json.dump(list(items.values()), open(save + ".partial", "w", encoding="utf-8"), ensure_ascii=False)
    return items


def score(it, title_words, signal):
    t = normalize(it["title"].lower())
    title_hits = sum(1 for w in title_words if normalize(w.lower()) in t)
    text = normalize(" ".join(it["snippets"]))
    sig = sum(text.count(normalize(w)) for w in signal)
    cov = len(it["queries"])
    it["score"] = round(3 * title_hits + 2 * cov + min(sig, 15) * 0.5, 1)
    it["why"] = f"title={title_hits} queries={cov} signal={sig}"
    return it


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--subjects", nargs="*", default=[])
    ap.add_argument("--modifiers", nargs="*", default=[])
    ap.add_argument("--queries", nargs="*", default=[], help="extra queries; multi-word ones become exact phrases")
    ap.add_argument("--no-quote", action="store_true", help="don't turn multi-word --queries into phrases")
    ap.add_argument("--solo", action="store_true", help="also search each subject alone")
    ap.add_argument("--title-words", nargs="*", default=[])
    ap.add_argument("--signal", nargs="*", default=[])
    ap.add_argument("--pages", type=int, default=1)
    ap.add_argument("--hits", type=int, default=100)
    ap.add_argument("--workers", type=int, default=4, help="parallel searches")
    ap.add_argument("--save")
    ap.add_argument("--load", nargs="*", help="re-rank saved triage files (merged)")
    ap.add_argument("--show", type=int, default=40)
    ap.add_argument("--snips", type=int, default=2)
    a = ap.parse_args()

    if a.load:
        items = {}
        for path in a.load:
            for it in json.load(open(path, encoding="utf-8")):
                old = items.get(it["identifier"])
                if old:
                    old["queries"].update(it["queries"])
                    old["snippets"] += [s for s in it["snippets"] if s not in old["snippets"]][:8]
                else:
                    items[it["identifier"]] = it
    else:
        # multi-word raw queries are searched as exact phrases unless already quoted (--no-quote to disable)
        qs = [q if (a.no_quote or '"' in q or " " not in q.strip()) else f'"{q}"' for q in a.queries]
        for s in a.subjects:
            if a.solo:
                qs.append(s)
            for m in a.modifiers:
                qs.append(f'{s} {m}' if " " not in m else f'{s} "{m}"')
        qs = list(dict.fromkeys(qs))
        print(f"{len(qs)} queries", file=sys.stderr)
        items = run_queries(qs, a.pages, a.hits, a.workers, a.save)
    ranked = sorted((score(it, a.title_words, a.signal) for it in items.values()),
                    key=lambda i: (-i["score"], -i["downloads"]))
    if a.save:
        json.dump(ranked, open(a.save, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{len(ranked)} books")
    for i, it in enumerate(ranked[: a.show], 1):
        print(f"\n{i}. [{it['score']}] {it['identifier']} | {it['title'][:90]} | {it['why']} | dl={it['downloads']}")
        for s in it["snippets"][: a.snips]:
            print(f"     {s[:230]}")


if __name__ == "__main__":
    main()
