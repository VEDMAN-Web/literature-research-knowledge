# Sources and how to reach them

## archive.org (main library) — endpoints tested Dec 2026, no login needed

| Need | Endpoint | Script |
|---|---|---|
| Catalogue search (title, creator, subject…) | `https://archive.org/advancedsearch.php?q=...&fl[]=identifier&rows=50&output=json` | `ia.py meta` |
| **Search inside all books' text** | `https://archive.org/services/search/beta/page_production/?service_backend=fts&user_query=WORD&hits_per_page=100&page=N` → `response.body.hits.hits[].fields.identifier`, `.highlight.text` (match in `{{{ }}}`) | `ia.py fts` |
| Item metadata + file list | `https://archive.org/metadata/<id>` (`server`, `dir`, `files`, `metadata.access-restricted-item`) | `ia.py files` |
| Search inside one book (page hits) | `https://<server>/fulltext/inside.php?item_id=<id>&doc=<stem>&path=<dir>&q=WORD` → `matches[].par[0].page` (leaf) | `ia.py inside` |
| Page-split OCR text | `<stem>_hocr_searchtext.txt.gz` + `<stem>_hocr_pageindex.json.gz` (list of `[start,end,…]` char offsets per leaf) | `ia.py pages` |
| Printed page numbers | `<stem>_page_numbers.json` (`pages[].leafNum` → `pageNumber`) | used by `ia.py` |
| Flat text (older items) | `<stem>_djvu.txt` (follow redirects) | fallback in `ia.py pages` |
| Original scan | the `.pdf` in the file list | `ia.py pdf` |

Notes
- `<stem>` is the file name before `_djvu.txt` — it often differs from the identifier (DLI: id `in.ernet.dli.2015.342164`, stem `2015.342164.Brihat-Kamaksha`).
- The "Search text contents" radio button on archive.org/details/texts is the `fts` backend above.
- `fts` does exact word matching (no fuzzy). Run several spellings (`--variants`). Quote phrases.
- Lucene in `meta`: `title:(yakshini OR यक्षिणी) AND mediatype:texts AND language:(hin OR san)`; `creator:(shrimali)`; `collection:digitallibraryindia`.
- Useful collections seen in hits: `digitallibraryindia` (DLI, 2015.* ids, old prints, weak OCR), `booksbylanguage_hindi`, `JaiGyan`, and IGNCA / eGangotri uploads (rare books and manuscripts).
- leaf = scan image index (0-based); printed page = the number on the paper. Cite both.

## Google Drive (the person's own collections)

- List a folder: `search_files` with `parentId = '<folderId>'` (`pageSize` 100, `excludeContentSnippets: true`). Subfolders need their own query.
- Read text: `read_file_content` (first ~80 pages only; text layer may be broken — see blockers B1–B3).
- Get the PDF: `download_file_content` → saves a file under `/tmp/claude-tool-results/...` (copy it into the work folder). Large files (100 MB+) may fail: look for the same book on archive.org first.
- Many Drive files are archive.org downloads (names like `2015.342164.Brihat-Kamaksha.pdf`, `iCoP_…`, `rook_…`). Searching the title on archive.org gives page-split OCR for free.

## Other places worth checking (via web search / browser)

| Source | Good for |
|---|---|
| 84000.co (Bhūtaḍāmara Tantra, Toh 747) | Full English translation of the Tibetan Bhūtaḍāmara — yakshini / kātyāyanī / nāginī chapters; useful to cross-check the Sanskrit/Hindi editions |
| wisdomlib.org | Sanskrit dictionary entries, Purana/Tantra translations, glossary lookups |
| Monier-Williams (sanskrit-lexicon.uni-koeln.de) | Word meanings |
| GRETIL / Muktabodha (muktabodha.org) | Clean e-texts of Sanskrit tantras (Muktabodha needs free login) |
| jainqq.org | Page-text of many Sanskrit/Hindi books incl. tantra dictionaries |
| eGangotri / IGNCA uploads on archive.org | Rare manuscripts and old prints |

## Which source to trust (state this in every finding)

| Tier | What | How to treat |
|---|---|---|
| 1 | Classical Sanskrit tantra / its critical edition (उड्डामरेश्वर, भूतडामर, रुद्रयामल extracts, तन्त्रराज, मन्त्रमहोदधि …) | The reference. Note edition and editor. |
| 2 | Old printed Hindi/Gujarati commentaries (pre-1960, DLI scans) | Usually faithful translations; check verses against tier 1. |
| 3 | Modern Hindi books (1980–today: Ranadhir, Maha Maya, Amit Pocket Books, Shrimali, Tantrik Bahal …) | Often mix sources, add their own steps, rarely cite. Useful for practice detail, weak for authenticity. |
| 4 | PDFs/blogs selling yantras, sindoor, "siddh" items, WhatsApp numbers | Marketing. Use only as "what is circulating"; never as authority. |

Always record: identifier/file, edition/publisher/year, leaf + printed page, tier.
