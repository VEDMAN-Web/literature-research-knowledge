---
name: indic-literature-research
description: Find, read and research Hindi, Sanskrit and Gujarati books (tantra, mantra, shabar, jyotish, puranas, old prints) on archive.org and Google Drive. Searches any word in many attempts (spellings, Sanskrit/Hindi/Gujarati grammatical forms, OCR damage) and handles broken PDF fonts and coded mantras. Use for any research across Indic-language books or scans.
---

# Indic literature research

For research questions answered from Hindi / Sanskrit / Gujarati books: tantra, yakshini/apsara sadhana,
shabar mantras, jyotish, karmakanda, old Digital Library of India scans, the person's Drive PDF collections.

The language is not the hard part — reading it is native. The hard parts are **getting clean text**,
**finding words despite spelling/OCR variation**, **decoding tantric shorthand**, and **keeping sources straight**.
This skill handles those. When anything fails, open `references/blockers-playbook.md` first.

## Files

| File | Use |
|---|---|
| `scripts/ia.py` | archive.org: `meta` (catalogue), `fts` (search inside all books), `inside` (page hits in one book), `files`, `pages` (per-page text → .jsonl), `pdf` |
| `scripts/triage.py` | **Find books fast (best first step).** Runs many inside-text searches (4 at a time), ranks books by title match, how many searches hit them, and signal words near the hits; shows snippets. Multi-word queries become exact phrases. Saves partial results; `--load` re-ranks without searching again |
| `scripts/ladder.py` | **Main search tool.** Tries any word round by round — R0 base word, R1 exact, R2 spellings, R3 grammar forms, R4 grammar of spellings, R5 fuzzy/OCR — and shows what each round adds. `local` (your text files) or `archive` (all archive.org books) |
| `scripts/morph.py` | Grammatical forms of any word: Sanskrit declensions + sandhi, Hindi plural/oblique/verb forms and glued postpositions, Gujarati case endings and verbs; `--lemma` guesses the base word |
| `scripts/variants.py` | One word → all spellings (Devanagari variants, Gujarati, IAST, loose English) and a ready OR-query |
| `scripts/textcheck.py` | Is the text usable? GOOD / FUZZY / RE-OCR, detects legacy fonts, dropped vowel signs, glyph codes |
| `scripts/ocr_pdf.py` | OCR page ranges with Tesseract best models (hin, san, guj, urd) → .jsonl |
| `scripts/fuzzygrep.py` | Search text with OCR errors, variants, compounds; reports page numbers |
| `scripts/indictext.py` | Shared normalising (used by the others) |
| `references/blockers-playbook.md` | Every known failure and its fix — read when stuck |
| `references/sources-and-access.md` | archive.org endpoints, Drive, other sites, source tiers |
| `references/tantric-codes.md` | Bija code names, मन्त्रोद्धार letters, word-numbers, count rules |
| `references/topics/<topic>.md` | Topic vocabulary, names, key texts, extraction table (first: `yakshini.md`) |

## Setup (once per session, ~1 min)

```bash
pip install --break-system-packages -q indic-transliteration rapidfuzz
cd <skill>/scripts && python3 ocr_pdf.py --setup      # tesseract models hin/san/guj
which tesseract pdftoppm pdfinfo pdftotext            # must exist (poppler-utils, tesseract-ocr)
```
Work in a project folder (e.g. `research/<topic>/`): `raw/` downloads, `text/` .jsonl, `notes/` findings. Never paste whole books into the conversation.

## Workflow

**1. Pin the question.** Write it in one line in `notes/README.md` (e.g. "simplest documented yakshini siddhi method; compare all methods"). If a topic sheet exists in `references/topics/`, read it; if not, create one with the same sections.

**2. Build vocabulary.** List the key words of the question in their dictionary form (Sanskrit stem or Hindi base: मन्त्र, साधना, यक्षिणी, सिद्धि; Gujarati: મંત્ર, કરવું). Check the right spelling with a quick web search of the word in Hindi/Gujarati/Sanskrit. `python3 variants.py WORD` and `python3 morph.py WORD` show what the ladder will try; `morph.py FORM --lemma` turns an inflected word from a book back into its base. Save terms to a terms file.

**3. Find books.**
- Wide first pass (start here): `python3 triage.py --queries "phrase one" WORD "phrase two" … --title-words … --signal … --save notes/triA.json --show 40` (~30 queries ≈ 5 min). Read the snippets; open only books you are 50–70% sure about, and inside them read only the matching pages.
- Inside-text search, all attempts: `python3 ladder.py archive WORD --save ladder_WORD.json` (~10 min per word; `--max-per-round 40` for exhaustive). It learns which forms had hits and tries them first next time.
- Quick inside-text search of fixed terms: `python3 ia.py fts TERM … --variants --pages 2 --save fts.json` — ranks books by how many different terms they contain, with snippets.
- Catalogue: `python3 ia.py meta 'title:(…) AND mediatype:texts'`.
- The person's Drive folders: list with `search_files parentId = '<id>'`; match titles to archive.org items (most are re-uploads) to get page-split OCR.
- Shortlist 5–15 books; label each with a source tier (`sources-and-access.md`). Classical texts first.

**4. Get clean text, per book.**
```
python3 ia.py pages <id> -o text/<id>.jsonl        # or: pdftotext / Drive download for Drive-only files
python3 textcheck.py text/<id>.jsonl               # GOOD / FUZZY / RE-OCR
python3 textcheck.py text/<id>.jsonl --per-page    # which pages are broken
```
RE-OCR → `python3 ia.py pdf <id> -o raw/<id>.pdf` then `python3 ocr_pdf.py raw/<id>.pdf --pages <needed> -o text/<id>.ocr.jsonl`. Only OCR the pages that matter (find them with `ia.py inside <id> TERM`, the contents page, or fuzzygrep on the old text). Gujarati book: `--lang guj`; Urdu: `--lang urd`; two columns: `--psm 4`.

**5. Locate passages.** `python3 ladder.py local text/*.jsonl --word W1 --word W2 > notes/hits.txt` (every round, labelled R0–R5 with score), or for a fixed list `python3 fuzzygrep.py text/*.jsonl --terms-file terms.txt --context 150`. Treat R5 (fuzzy) hits as "probably" until read. Read the hits, then the full pages around the good ones (print just those pages from the .jsonl).

**6. Read and decode.**
- Split sandhi and compounds when reading Sanskrit; give a plain-English rendering; for rare words check wisdomlib / Monier-Williams and say when unsure.
- Decode coded mantras, word-numbers and counts with `references/tantric-codes.md`; keep the original wording next to the decoded form.
- **Mantras must be checked against the page image** (`ocr_pdf.py <pdf> --pages N --keep-images`, then view the PNG with Read). OCR routinely corrupts ॐ (→ 3, 35, 3%), ह्रीं (→ हीं), क्रीं (→ कीं) and anusvara dots.

**7. Record each finding** in `notes/findings.md` as one row/block: what, exact text (short), decoded meaning, source id + edition, leaf + printed page, tier, confidence (verified-on-image / OCR-only), and conflicts with other sources. Never merge differing versions into one.

**8. Synthesise.** Build the comparison table the topic sheet asks for, then the answer, with: what most sources agree on, where they differ, which version comes from the oldest/most authoritative text, and the risk flags. Offer the person the table as a Sheet or the write-up as a Doc if they will keep it.

## Rules

- Cite every claim to a book and page. "OCR-only" findings are labelled as such.
- Report what texts say; never state that a ritual works or guarantees a result.
- Flag physical and mental-health risks plainly (night in cremation grounds, long fasts, sleep loss, isolation, toxic plants, fire). Long isolation plus sleep loss can itself cause frightening perceptions — say so where relevant.
- Don't help direct control/harm rites (वशीकरण, मारण, उच्चाटन) at a real, specific person; historical description is fine.
- Copyright: summarise modern books, quote only short lines; classical texts can be quoted.
- Don't bypass archive.org lending restrictions; find another copy instead.
- Bulk steps (downloads, OCR, grep) are fine on a cheaper model; reading Sanskrit, decoding and judging sources needs the strongest model.
- When a new blocker or fix is discovered, add it to `references/blockers-playbook.md` so the next session starts smarter.
