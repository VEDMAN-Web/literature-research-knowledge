#!/usr/bin/env python3
"""OCR scanned / broken-text PDFs in Hindi, Sanskrit, Gujarati (and Urdu) with Tesseract's
high-accuracy models. Writes one JSON line per page: {"page": n, "text": ...}.

  python3 ocr_pdf.py book.pdf --pages 1-30 -o book_ocr.jsonl            # Hindi + Sanskrit (default)
  python3 ocr_pdf.py book.pdf --pages 12,15,40-44 --lang guj -o g.jsonl  # Gujarati book
  python3 ocr_pdf.py book.pdf --pages 5 --keep-images                    # also keep PNGs to view
  python3 ocr_pdf.py --setup                                             # only fetch language models

Speed: about 5 s per page per CPU core at 300 dpi. OCR only the pages you need
(find them first with `ia.py inside`, the book's contents page, or fuzzygrep on the old text).
Needs: tesseract and pdftoppm (poppler) on PATH. Models are downloaded once from
github.com/tesseract-ocr/tessdata_best into ~/.cache/indic-ocr/tessdata.
"""
import argparse
import concurrent.futures as cf
import json
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.request

MODEL_DIR = os.path.expanduser("~/.cache/indic-ocr/tessdata")
MODELS = {
    "hin": "hin", "san": "san", "guj": "guj", "urd": "urd", "eng": "eng", "mar": "mar",
    "Devanagari": "script/Devanagari", "Gujarati": "script/Gujarati", "Arabic": "script/Arabic",
}
URL = "https://raw.githubusercontent.com/tesseract-ocr/tessdata_best/main/{}.traineddata"


def ensure_models(langs):
    os.makedirs(MODEL_DIR, exist_ok=True)
    for lang in langs:
        path = os.path.join(MODEL_DIR, f"{lang}.traineddata")
        if os.path.exists(path) and os.path.getsize(path) > 1_000_000:
            continue
        print(f"downloading model {lang} ...", file=sys.stderr)
        with urllib.request.urlopen(URL.format(MODELS[lang]), timeout=300) as r, open(path, "wb") as f:
            shutil.copyfileobj(r, f)


def page_count(pdf):
    out = subprocess.run(["pdfinfo", pdf], capture_output=True, text=True).stdout
    for line in out.splitlines():
        if line.startswith("Pages:"):
            return int(line.split()[1])
    return 0


def parse_pages(spec, n):
    if not spec:
        return list(range(1, n + 1))
    pages = []
    for part in spec.split(","):
        if "-" in part:
            a, b = part.split("-")
            pages += range(int(a), min(int(b), n) + 1)
        else:
            pages.append(int(part))
    return [p for p in dict.fromkeys(pages) if 1 <= p <= n]


def ocr_page(pdf, page, lang, dpi, psm, workdir, keep):
    stem = os.path.join(workdir, f"p{page:05d}")
    subprocess.run(["pdftoppm", "-r", str(dpi), "-gray", "-png", "-f", str(page), "-l", str(page),
                    "-singlefile", pdf, stem], check=True, capture_output=True)
    png = stem + ".png"
    res = subprocess.run(["tesseract", png, "-", "--tessdata-dir", MODEL_DIR, "-l", lang, "--psm", str(psm)],
                         capture_output=True, text=True)
    if not keep:
        os.remove(png)
    return {"page": page, "text": res.stdout, "image": png if keep else None,
            "error": res.stderr.strip()[-300:] if res.returncode else None}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pdf", nargs="?")
    ap.add_argument("--pages", help="e.g. 1-20 or 3,7,10-12 (1-based). Default: all")
    ap.add_argument("--lang", default="hin+san", help="tesseract langs, e.g. hin+san, guj, hin+eng, urd")
    ap.add_argument("--dpi", type=int, default=300)
    ap.add_argument("--psm", type=int, default=6, help="6 = one block of text (default); 4 = columns; 3 = auto")
    ap.add_argument("--jobs", type=int, default=os.cpu_count() or 2)
    ap.add_argument("-o", "--out", help="output .jsonl (default: <pdf>.ocr.jsonl)")
    ap.add_argument("--keep-images", action="store_true", help="keep page PNGs (to look at mantras/yantras)")
    ap.add_argument("--setup", action="store_true", help="download models and exit")
    a = ap.parse_args()

    langs = a.lang.split("+")
    ensure_models(set(langs) | ({"hin", "san", "guj"} if a.setup else set()))
    if a.setup:
        print(f"models ready in {MODEL_DIR}")
        return
    if not a.pdf:
        sys.exit("Give a PDF path.")
    n = page_count(a.pdf)
    pages = parse_pages(a.pages, n)
    out = a.out or os.path.splitext(a.pdf)[0] + ".ocr.jsonl"
    workdir = (os.path.splitext(out)[0] + "_pages") if a.keep_images else tempfile.mkdtemp(prefix="ocr_")
    os.makedirs(workdir, exist_ok=True)
    print(f"{a.pdf}: {n} pages, OCR {len(pages)} with {a.lang} on {a.jobs} cores", file=sys.stderr)
    results = []
    with cf.ThreadPoolExecutor(max_workers=a.jobs) as ex:
        futs = [ex.submit(ocr_page, a.pdf, p, a.lang, a.dpi, a.psm, workdir, a.keep_images) for p in pages]
        for i, f in enumerate(cf.as_completed(futs), 1):
            results.append(f.result())
            if i % 10 == 0:
                print(f"  {i}/{len(pages)} pages", file=sys.stderr)
    results.sort(key=lambda r: r["page"])
    with open(out, "w", encoding="utf-8") as f:
        for r in results:
            f.write(json.dumps({k: v for k, v in r.items() if v is not None}, ensure_ascii=False) + "\n")
    errs = [r["page"] for r in results if r.get("error")]
    print(f"wrote {out}" + (f"  (errors on pages {errs})" if errs else ""), file=sys.stderr)
    if not a.keep_images:
        shutil.rmtree(workdir, ignore_errors=True)


if __name__ == "__main__":
    main()
