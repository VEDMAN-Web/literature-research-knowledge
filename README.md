# literature-research-knowledge

Tools and know-how for researching Hindi, Sanskrit and Gujarati books (archive.org, Google Drive scans, old prints).

## Skills

| Skill | What it does |
|---|---|
| [`skills/indic-literature-research`](skills/indic-literature-research/SKILL.md) | Find books, get clean text (OCR for bad scans and broken PDF fonts), search any word in many attempts (spellings, grammatical forms in Sanskrit/Hindi/Gujarati, OCR damage), decode tantric shorthand, and record findings with page citations. |

## Quick start

```bash
pip install --break-system-packages indic-transliteration rapidfuzz
cd skills/indic-literature-research/scripts
python3 ocr_pdf.py --setup                                   # OCR models (once)
python3 ladder.py archive साधना --save ladder_sadhana.json    # search all archive.org books, every form
python3 ia.py pages <identifier> -o book.jsonl               # download a book's text page by page
python3 textcheck.py book.jsonl                              # usable or needs re-OCR?
python3 ladder.py local book.jsonl --word मन्त्र              # find every form inside it
```

Needs `tesseract` and `poppler-utils` (pdftoppm, pdfinfo, pdftotext) installed.

## Layout

```
skills/indic-literature-research/
  SKILL.md                      workflow and rules
  scripts/                      ia.py, ladder.py, morph.py, variants.py, fuzzygrep.py, textcheck.py, ocr_pdf.py
  references/
    blockers-playbook.md        every known failure and its fix
    sources-and-access.md       archive.org endpoints, Drive, other sites, source tiers
    tantric-codes.md            bija code names, letter recipes, word-numbers, counts
    topics/                     per-topic vocabulary and research plans (yakshini.md first)
```
