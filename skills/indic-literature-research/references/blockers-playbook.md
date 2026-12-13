# Blockers playbook — what goes wrong and the fix

Check this list whenever a step fails or results look thin. Each entry: **symptom → cause → fix**.

## A. Getting access

| # | Symptom | Cause | Fix |
|---|---|---|---|
| A1 | `curl`/Python to archive.org refused (403 from proxy, connection reset) | Sandbox network allowlist changed | Use the browser (Claude in Chrome): open archive.org, run `fetch()` of the same API URL with javascript_tool and save the JSON. WebFetch is lossy (summarises) — last resort. |
| A2 | HTTP 429 / 503 from archive.org | Rate limit | `ia.py` already waits 1 s per call and backs off. Don't parallelise downloads. Batch work, cache JSON with `--save`. |
| A3 | `ia.py pages` says restricted / HTTP 401-403 | Lending ("borrow") item, in copyright | Full text is not downloadable. Use `ia.py fts` snippets and `ia.py inside` page hits; look for another edition / DLI copy (`in.ernet.dli.2015.*`) of the same book. Do not try to bypass lending. |
| A4 | Item has no `_djvu.txt` / `_hocr_searchtext` | Never OCR'd, or OCR failed | `ia.py pdf <id> -o x.pdf` then `ocr_pdf.py` on needed pages. |
| A5 | Item 404 / "dark" | Removed | Search the title words with `ia.py meta` and `fts` for mirrors (same book is often uploaded 3-5 times). |
| A6 | Google Drive `read_file_content` returns only part | Connector gives max ~80 pages of a PDF | Use `download_file_content` (saves PDF to /tmp) then `pdftotext` / `ocr_pdf.py`. |
| A7 | Drive download fails on a 100-350 MB PDF | Size / timeout limit of the connector | (1) Check if the same book is on archive.org (most Drive files are archive.org downloads — search the title) and use `ia.py`. (2) Ask the person to add the Drive-synced folder from the desktop app, then stage only that file. (3) Ask them to split the PDF. |
| A8 | Drive folder listing repeats / page token gives "invalid argument" | Drive search paging quirk | Query `parentId = '<id>'` again with the returned token only; for subfolders query each `parentId`. Empty result for a subfolder = empty or not shared. |
| A9 | A site is declined by WebFetch for legal reasons | Content restriction | Don't route around it. Use another source or ask the person to open it. |

## B. The text is bad

| # | Symptom | Cause | Fix |
|---|---|---|---|
| B1 | Latin junk like `dkyh ds fy, ea=` in a Hindi PDF | Legacy non-Unicode font (Kruti Dev, Chanakya, DevLys, Shree-Dev) | `textcheck.py` → `legacy-font`. OCR the page images (`ocr_pdf.py`). Don't try to map characters by hand. |
| B2 | Words broken into letters: `क लए` for `के लिए`, `ह` for `है` | PDF text layer lost the vowel signs (font with missing ToUnicode) | `textcheck.py` → `dropped-matras`. Try `pdftotext` first (often better than Drive's reader); if still broken, OCR. |
| B3 | Digits / codes inside words: `5थान`, `मं&#24;`, `िव7यात` | Font glyphs mapped to wrong codes | `textcheck.py` → `glyph-codes`. OCR. |
| B4 | Old scan OCR full of slips: `मत्र`, `साघन`, `नीम्वू`, `हीं` for `ह्रीं` | Bad print / old OCR | Search with `fuzzygrep.py` (it matches these). Re-OCR the important pages with `ocr_pdf.py` (tessdata_best is much better than archive.org's old OCR). |
| B5 | `ॐ` appears as `3`, `35`, `3%`, `3&`, `३»`, `&`, `30` | OCR can't read the Om glyph | Expect it. When a mantra starts with a digit or symbol, it is almost always ॐ. Confirm on the page image. |
| B6 | Bija syllables garbled (`हीं/ह्रीं`, `कीं/क्रीं`, `श्री/श्रीं`, `ऐ/ऐं`) | Conjuncts and anusvara dots lost in OCR | **Never copy a mantra from OCR text alone.** Render the page (`ocr_pdf.py --pages N --keep-images`) and read the image with the Read tool. |
| B7 | Two columns mixed line by line | Page layout | `ocr_pdf.py --psm 4` (or 3). |
| B8 | Sanskrit verse + Hindi commentary (मूल + टीका) interleaved | Layout | Keep both; label which line is मूल. The verse is the authority, the टीका is the author's reading. |
| B9 | Gujarati book returns Devanagari junk | Wrong OCR language | `--lang guj` (Gujarati script). Gujarati books printing Sanskrit mantras: `guj+san`. |
| B10 | Urdu / Persian script in amliyat books | Arabic script | `--lang urd` (download happens automatically). Arabic phrases in Hindi script vary wildly (बिस्मिल्लाह / बस्मल्ला / बिसमिल्ला) — use fuzzygrep and compare with the standard Arabic. |
| B11 | Yantra / diagram pages give nonsense | Graphics, not text | Look at the image (Read tool). Describe the layout; don't trust OCR. |
| B12 | `pdftotext` gives nothing | Image-only PDF | OCR. |
| B13 | Urdu text from archive.org is unreadable | archive.org's Urdu OCR is very poor | Find the leaf with `ia.py inside <id> WORD` (or a nearby Hindi/Arabic word), then read the page image with the Read tool: `https://archive.org/download/<id>/page/n<leaf>_w1400.jpg`. |
| B14 | Printed page number from `ia.py` doesn't match the page | `_page_numbers.json` is auto-detected and can be wrong (seen: "19" on a page printed 40) | Read the number printed on the page image before citing. Cite leaf + printed page. |

## C. Search misses

| # | Symptom | Cause | Fix |
|---|---|---|---|
| C1 | Few hits for a word | Spelling variants (यक्षिणी / यक्षणी / जक्षिणी / yakshni) | `variants.py WORD`; `ia.py fts WORD --variants`; check the spelling Google returns for the Hindi word. |
| C2 | Book-level search finds the book, but word not found inside downloaded text | OCR slip, or the book uses an inflected form | `ladder.py local … --word W` (rounds R3 grammar and R5 fuzzy). Seen OCR slips: ष→ल (यक्लिणी), ध→घ (साघना), words split by a space (यक्षि णी). |
| C2b | Word appears only in inflected forms (मन्त्रस्य, मंत्रों, यक्षिणियाँ, મંત્રોની, साधनाओं) | Grammar | `ladder.py` round R3 / `morph.py`. archive.org has **no wildcard or stem search** (`यक्षिण*` only matches the literal "यक्षिण"), so every form must be searched; the ladder does this and remembers which forms pay off. |
| C2c | A form from a book needs to be searched across all books | Unknown base word | `morph.py FORM --lemma` → base word(s) → `ladder.py archive BASE`. |
| C2d | Gujarati book prints the word in Gujarati script | Script | archive search is literal: the ladder adds Gujarati-script spellings and case forms (R2/R3). Local search converts Gujarati to Devanagari automatically. |
| C3 | Sanskrit word not found | Sandhi / compound (`सुरसुन्दरीयक्षिणी`, `मन्त्रोऽयम्`) | fuzzygrep finds terms inside compounds (score 95). In `fts`, search the shortest distinctive stem. |
| C4 | Archive titles are wrong / gibberish (`2015.429689.VrihudHastrekhaShastraAC4926`) | Digital Library of India metadata | Never rely on titles; use `fts` (inside text). DLI ids look like `in.ernet.dli.2015.NNNNNN`. |
| C5 | Language tag missing / wrong | Uploader metadata | Don't filter on `language:` alone; filter after looking at the text. |
| C6 | Thousands of hits (e.g. 10,000+ for यक्षिणी) | Common word | Search specific phrases (`"सुरसुन्दरी यक्षिणी"`, a mantra fragment, a ritual word + name), rank books by how many different terms they hit (`ia.py fts` does this). |
| C7 | Same book many times | Re-uploads / editions | Group by title + page count; keep the best OCR copy, note edition and publisher. Different editions can differ in mantras — record which you read. |
| C8 | Text says "मायाबीज", "वाग्भव", "वह्निजाया" instead of the syllable | Coded mantra (मन्त्रोद्धार) | `references/tantric-codes.md`. |
| C9 | Numbers written as words: "वेदसंख्या", "बाणाक्षर" | Word-numerals (भूतसंख्या) | `references/tantric-codes.md`. |
| C10 | Devanagari digits `१०८` not found by `108` | Digit script | `normalize()` converts digits; fuzzygrep handles it. In `fts` search both. |
| C11 | ण/न, श/ष/स, ब/व, ड/ड़, chandrabindu/anusvara, संध्या/सन्ध्या differences | Normal spelling variation | All merged by `normalize()` / `fuzzy_key()`. |
| C12 | Multi-word search returns unrelated books (children's stories, novels) | Words separated by spaces only have to be on the same page; AND/OR/NOT and `*` are not supported | Put exact phrases in quotes. `triage.py` quotes multi-word queries automatically (`--no-quote` to turn off). |
| C13 | A list of searches seems stuck for 15+ minutes | Each full-text search takes 20–40 s on archive.org's side, however many hits | Use `triage.py`: 4 searches in parallel, progress on screen, partial results saved after every search. |

## D. Working limits

| # | Symptom | Cause | Fix |
|---|---|---|---|
| D1 | Context fills up | Pasting whole books | Never print whole files. Work in the shell: download → textcheck → fuzzygrep → read only the hit pages. Keep notes in files (`notes/<topic>.md`). |
| D2b | `ladder.py archive` is slow | ~10-15 s per archive.org query | Default 15 forms per round (~10 min/word). Run several words in one command and let it work; raise `--max-per-round` only for the key words. |
| D2 | OCR of a 300-page book takes ~25 min | ~5 s/page/core | OCR only needed pages: find them first with `ia.py inside`, the contents page (विषय-सूची, अनुक्रमणिका), or fuzzygrep on the old text. |
| D3 | Big batch jobs eat Opus time | Model cost | Bulk steps (downloads, OCR, grep) can run under Sonnet; reading Sanskrit, decoding mantras and judging sources is Opus work. |
| D4 | Long run stops when the reply ends | Background processes are stopped | Run long OCR in the foreground in chunks (≤ 10 min each), or tell the person it may be cut. |

## E. Judgement

| # | Situation | Rule |
|---|---|---|
| E1 | Sources disagree on a mantra, count or day | Record every version with its citation; never merge them into one "correct" version silently. |
| E2 | Modern booklet vs classical tantra | Say which is which (see `source-reliability.md`). The classical text is the reference; modern books often add, simplify or sell. |
| E3 | Copyrighted modern book | Summarise; quote only short parts (a mantra line is fine for research notes). Pre-1929 texts and classical Sanskrit can be quoted. |
| E4 | Practice involves real physical risk (cremation ground at night, long fasting, sleep loss, isolation, toxic plants like धतूरा / कनेर, fire, sharp objects, animal parts) | Flag it plainly in the findings. Report what the text says; don't present any result as proven. |
| E5 | Practice aims to control or harm a specific person (वशीकरण / मारण / उच्चाटन on someone) | Can describe historically what texts contain; don't help apply it to a real person. |
