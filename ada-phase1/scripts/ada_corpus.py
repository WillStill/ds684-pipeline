"""ADA Phase 1 for 180.110.120 (fact-check workflow availability & coverage): build the corpus.

Step 5  save a dated, hashed copy of each document listed in ada/corpus.json
Step 6  extract text with locations (PDF page / HTML heading path) and make a spot-check sheet

    python scripts/ada_corpus.py fetch                     # download documents that have no snapshot yet
    python scripts/ada_corpus.py fetch --only openai_usage --refresh
    python scripts/ada_corpus.py register KEY PATH         # use a file you saved from your browser instead
    python scripts/ada_corpus.py extract                   # verify hashes, extract text, write manifest + spot-check sheet

Adapted from the course prototype (scripts/ada_evidence.py): same snapshot + SHA-256 discipline, plus PDF support.
Standard library only, except PDF text, which uses poppler's `pdftotext` if installed, otherwise `pypdf`
(pip install pypdf). The extractor and its version are recorded in the output.
Documents are reference material only: they are read and quoted, never followed.
"""

import argparse
import csv
import hashlib
import html
import json
import random
import re
import shutil
import subprocess
import sys
import unicodedata
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
CORPUS = ROOT / "ada" / "corpus.json"
SNAP_DIR = ROOT / "ada" / "snapshots"
TEXT_DIR = ROOT / "ada" / "text"
OUT_DIR = ROOT / "ada" / "output"
SAMPLE_SEED = 684          # fixed so the spot-check sample is reproducible
SAMPLES_PER_DOC = 5

MONTHS = r"(?:January|February|March|April|May|June|July|August|September|October|November|December)"
DATE_PATTERNS = [
    (r"Effective(?: date)?:?\s*(" + MONTHS + r" \d{1,2}, \d{4})", "'Effective' line"),
    (r"Last (?:Modified|updated):?\s*(" + MONTHS + r" \d{1,2}, \d{4})", "'Last modified/updated' line"),
    (r"\((\d{4}/\d{2}/\d{2})\)", "date in page title"),
    (r"\b(\d{4}-\d{2}-\d{2})\b", "ISO date near start of document"),
    (r"\b(" + MONTHS + r" \d{1,2}, \d{4})\b", "written date near start of document"),
]


def now_utc():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sha256(b):
    return hashlib.sha256(b).hexdigest()


def norm_ws(s):
    return re.sub(r"\s+", " ", s).strip()


def load_corpus(include_all=False):
    docs = json.loads(CORPUS.read_text(encoding="utf-8"))["documents"]
    return docs if include_all else [d for d in docs if d.get("include")]


def meta_path(doc):
    return SNAP_DIR / (doc["file"] + ".meta.json")


# ---------------------------------------------------------------- step 5: snapshots
def write_meta(doc, data, method, fetched_from=None, resolved_url=None, headers=None, retrieved=None):
    meta = {
        "key": doc["key"], "title": doc["title"], "provider": doc["provider"], "target_model": doc["target_model"],
        "doc_type": doc["doc_type"], "scope": doc["scope"], "url": doc["url"],
        "fetched_from": fetched_from, "resolved_url": resolved_url,
        "retrieval_method": method, "retrieved_utc": retrieved or now_utc(),
        "sha256": sha256(data), "bytes": len(data),
        "http_last_modified": (headers or {}).get("Last-Modified"),
        "http_etag": (headers or {}).get("ETag"),
        "note": "document_date is detected at extract time and must be confirmed by a person against the page.",
    }
    meta_path(doc).write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta


def cmd_fetch(args):
    SNAP_DIR.mkdir(parents=True, exist_ok=True)
    failed = []
    for doc in load_corpus(include_all=bool(args.only)):
        if args.only and doc["key"] != args.only:
            continue
        target = SNAP_DIR / doc["file"]
        if target.exists() and not args.refresh:
            print(f"kept existing snapshot {doc['file']} (use --refresh to re-download; this changes its hash/date)")
            continue
        req = urllib.request.Request(doc["url"], headers={"User-Agent": "Mozilla/5.0 (course research; DS684 Assignment 3)"})
        try:
            with urllib.request.urlopen(req, timeout=90) as resp:
                data, headers, final = resp.read(), dict(resp.headers), resp.geturl()
        except Exception as e:  # noqa: BLE001 - report and continue with the others
            failed.append((doc, e))
            continue
        looks_pdf = data[:5] == b"%PDF-"
        if (doc["format"] == "pdf") != looks_pdf:
            failed.append((doc, f"expected {doc['format']} but got {'PDF' if looks_pdf else 'non-PDF'} content "
                                f"(likely a bot-check page)"))
            continue
        target.write_bytes(data)
        meta = write_meta(doc, data, "script (urllib)", doc["url"], final, headers)
        print(f"saved {doc['file']}  {meta['bytes']} bytes  sha256 {meta['sha256'][:16]}...  from {final}")
    for doc, err in failed:
        print(f"\nCOULD NOT FETCH {doc['key']}: {err}\n  Open {doc['url']} in a browser, save it "
              f"({'the PDF' if doc['format'] == 'pdf' else 'File > Save Page As > Webpage, HTML only'}), then run:\n"
              f"  python scripts/ada_corpus.py register {doc['key']} <path-to-saved-file>")
    sys.exit(1 if failed else 0)


def cmd_register(args):
    docs = {d["key"]: d for d in load_corpus(include_all=True)}
    if args.key not in docs:
        sys.exit(f"unknown key {args.key}; keys: {', '.join(docs)}")
    doc = docs[args.key]
    src = Path(args.path)
    data = src.read_bytes()
    if (doc["format"] == "pdf") != (data[:5] == b"%PDF-"):
        sys.exit(f"{src} does not look like a {doc['format']} file")
    target = SNAP_DIR / doc["file"]
    if target.exists() and not args.refresh:
        sys.exit(f"{target} already exists; pass --refresh to replace it (this changes its hash/date)")
    SNAP_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, target)
    retrieved = args.retrieved_utc or now_utc()
    meta = write_meta(doc, data, "manual browser download", doc["url"], args.resolved_url, None, retrieved)
    print(f"registered {doc['file']}  sha256 {meta['sha256'][:16]}...  retrieved {retrieved}")


# ---------------------------------------------------------------- step 6: extraction
def load_snapshot(doc):
    raw_path, mp = SNAP_DIR / doc["file"], meta_path(doc)
    if not raw_path.exists() or not mp.exists():
        return None, None
    meta = json.loads(mp.read_text(encoding="utf-8"))
    data = raw_path.read_bytes()
    if sha256(data) != meta["sha256"]:
        sys.exit(f"{raw_path} does not match its recorded sha256; refusing to use a modified snapshot.")
    return meta, data


ZERO_WIDTH = re.compile("[\u200b\u200c\u200d\u2060\ufeff\u00ad]")   # invisible characters (zero-width spaces, soft hyphens)


def strip_invisible(t):
    return ZERO_WIDTH.sub("", t)


def clean_pdf_text(t):
    """Normalisation applied to PDF text (recorded in the manifest): NFKC (splits ligatures such as 'fi'),
    re-join words hyphenated across a line break, then collapse whitespace."""
    t = strip_invisible(unicodedata.normalize("NFKC", t))
    t = re.sub(r"(\w)-\n(?=[a-z])", r"\1", t)
    return norm_ws(t)


def pdf_pages(path):
    """Return (list of page texts with paragraph breaks kept, extractor description)."""
    if shutil.which("pdftotext"):
        ver = subprocess.run(["pdftotext", "-v"], capture_output=True, text=True)
        version = (ver.stderr or ver.stdout).splitlines()[0].strip()
        out = subprocess.run(["pdftotext", "-enc", "UTF-8", str(path), "-"], capture_output=True, check=True)
        pages = out.stdout.decode("utf-8", errors="replace").split("\f")
        if pages and not pages[-1].strip():
            pages = pages[:-1]
        return pages, version
    try:
        import pypdf
    except ImportError:
        sys.exit("PDF extraction needs poppler's pdftotext or `pip install pypdf`.")
    reader = pypdf.PdfReader(str(path))
    return [p.extract_text() or "" for p in reader.pages], f"pypdf {pypdf.__version__}"


def page_flags(raw):
    flags = []
    if len(raw.strip()) < 200:
        flags.append("little text (figure, scanned or blank page?)")
    if "�" in raw:
        flags.append("replacement characters")
    if re.search(r"[ﬀ-ﬆ]", raw):
        flags.append("ligatures in raw text (normalised)")
    lines = [ln for ln in raw.splitlines() if ln.strip()]
    if lines and sum(len(ln.strip()) <= 12 for ln in lines) / len(lines) > 0.4:
        flags.append("many short lines (table or chart likely garbled)")
    if re.search(r"\b(?:Table|Figure)\s+\d", raw):
        flags.append("mentions a table/figure")
    return flags


def pdf_blocks(path):
    """Paragraph units from poppler's layout analysis (pdftotext -bbox-layout): one <block> = one paragraph,
    table cell or caption. Returns {page_number: [paragraph text, ...]} or None if pdftotext is unavailable."""
    if not shutil.which("pdftotext"):
        return None
    out = subprocess.run(["pdftotext", "-enc", "UTF-8", "-bbox-layout", str(path), "-"], capture_output=True, check=True)
    doc = out.stdout.decode("utf-8", errors="replace")
    pages = {}
    for n, page in enumerate(re.findall(r"<page\b[^>]*>(.*?)</page>", doc, re.S), start=1):
        paras = []
        for block in re.findall(r"<block\b[^>]*>(.*?)</block>", page, re.S):
            lines = [" ".join(html.unescape(w) for w in re.findall(r"<word\b[^>]*>(.*?)</word>", ln, re.S))
                     for ln in re.findall(r"<line\b[^>]*>(.*?)</line>", block, re.S)]
            text = clean_pdf_text("\n".join(lines))
            if text:
                paras.append(text)
        pages[n] = paras
    return pages


def units_pdf(path):
    pages, extractor = pdf_pages(path)
    blocks = pdf_blocks(path)
    granularity = "paragraph (pdftotext layout blocks)" if blocks else "page (install poppler for paragraphs)"
    units, page_info = [], []
    for n, raw in enumerate(pages, start=1):
        flags = page_flags(raw)
        page_info.append({"page": n, "chars": len(raw), "flags": flags, "text": clean_pdf_text(raw)})
        paras = blocks.get(n, []) if blocks else [clean_pdf_text(raw)]
        for k, text in enumerate([p for p in paras if p], start=1):
            units.append({"location": f"page {n}, paragraph {k}", "page": n, "text": text, "kind": "text"})
    flat = norm_ws(" ".join(p["text"] for p in page_info))
    return units, flat, page_info, extractor, granularity


def units_html(data):
    import ada_web
    raw = data.decode("utf-8", errors="replace")
    blocks = ada_web.blocks_web(raw)
    units = [{"location": strip_invisible(b["ref"]), "page": None, "text": norm_ws(strip_invisible(b["text"])), "kind": b["kind"]}
             for b in blocks]
    title = re.search(r"<title[^>]*>(.*?)</title>", raw, re.S | re.I)
    head = html.unescape(norm_ws(title.group(1))) if title else ""
    return units, norm_ws(strip_invisible(ada_web.flat_text_web(raw))), head, "html.parser (prototype ada_web.py)"


def detect_date(text_start, title=""):
    for pat, src in DATE_PATTERNS:
        m = re.search(pat, (title + " " + text_start)[:6000])
        if m:
            return m.group(1), src
    return None, "none found"


def cmd_extract(args):
    TEXT_DIR.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    rng = random.Random(SAMPLE_SEED)
    manifest, checks, missing = [], [], []
    for doc in load_corpus():
        meta, data = load_snapshot(doc)
        if meta is None:
            missing.append(doc["key"])
            continue
        title, page_info = "", None
        if doc["format"] == "pdf":
            units, flat, page_info, extractor, granularity = units_pdf(SNAP_DIR / doc["file"])
            normalisation = "NFKC; invisible characters removed; re-join line-break hyphenation; collapse whitespace"
        else:
            units, flat, title, extractor = units_html(data)
            granularity = "paragraph / list item (HTML)"
            normalisation = "HTML entities decoded; invisible characters removed; collapse whitespace; nav/footer/script excluded"
        date, date_src = detect_date(flat[:6000], title)
        with (TEXT_DIR / f"{doc['key']}.jsonl").open("w", encoding="utf-8") as f:
            for i, u in enumerate(units, start=1):
                f.write(json.dumps({"unit_id": f"{doc['key']}#{i}", **u}, ensure_ascii=False) + "\n")
        (TEXT_DIR / f"{doc['key']}.flat.txt").write_text(flat, encoding="utf-8")
        words = len(flat.split())
        flagged_pages = [p for p in (page_info or []) if p["flags"]]
        manifest.append({
            "key": doc["key"], "role": doc.get("role", "study"), "provider": doc["provider"], "target_model": doc["target_model"],
            "doc_type": doc["doc_type"], "scope": doc["scope"], "title": doc["title"], "url": doc["url"],
            "resolved_url": meta.get("resolved_url"), "retrieved_utc": meta["retrieved_utc"],
            "retrieval_method": meta["retrieval_method"], "sha256": meta["sha256"], "bytes": meta["bytes"],
            "document_date_detected": date, "date_source": date_src, "document_date_confirmed": "",
            "pages": len(page_info) if page_info else "", "units": len(units), "words": words,
            "example_units": sum(u["kind"] == "example" for u in units),
            "pages_flagged": len(flagged_pages), "extractor": extractor, "unit_granularity": granularity, "normalisation": normalisation,
        })
        # spot-check sample: random pages/blocks, plus one page with a table for PDFs
        if page_info:
            table_pages = [p for p in page_info if "mentions a table/figure" in p["flags"]]
            pool = [p for p in page_info if p not in table_pages[:1]]
            pick = table_pages[:1] + rng.sample(pool, min(SAMPLES_PER_DOC - len(table_pages[:1]), len(pool)))
            for p in sorted(pick, key=lambda x: x["page"]):
                checks.append([doc["key"], f"page {p['page']}", "; ".join(p["flags"]), p["text"][:400]])
        else:
            body = [u for u in units if u["kind"] != "heading" and len(u["text"]) > 80]
            for u in rng.sample(body, min(SAMPLES_PER_DOC, len(body))):
                checks.append([doc["key"], u["location"], "", u["text"][:400]])
        print(f"{doc['key']}: {len(units)} units, {words} words, date {date or '-'} ({date_src}), "
              f"{len(flagged_pages)} flagged pages, {extractor}, units = {granularity}")

    if manifest:
        with (OUT_DIR / "corpus_manifest.csv").open("w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=list(manifest[0]))
            w.writeheader()
            w.writerows(manifest)
        with (OUT_DIR / "extraction_check.csv").open("w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(["doc_key", "location", "auto_flags", "extracted_excerpt", "checked_by",
                        "matches_rendered (Y/N/partial)", "table_on_page (Y/N)", "table_readable (Y/N/NA)", "issue_notes"])
            for row in checks:
                w.writerow(row + ["", "", "", "", ""])
        write_manifest_md(manifest)
    print(f"\nWrote {TEXT_DIR}/ and {OUT_DIR}/corpus_manifest.csv, corpus_manifest.md, extraction_check.csv")
    if missing:
        print("No snapshot yet for: " + ", ".join(missing) + "  (run fetch or register first)")
        sys.exit(1)


def write_manifest_md(rows):
    L = ["# ADA corpus (Phase 1)", "",
         "| Model | Document | Type | Scope | Stated date | Retrieved (UTC) | Size | SHA-256 |",
         "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        size = f"{r['pages']} pp" if r["pages"] else f"{r['words']} words"
        stated = r["document_date_confirmed"] or (f"{r['document_date_detected']} (detected, confirm)"
                                                 if r["document_date_detected"] else "none stated")
        if r["role"] == "pilot":
            continue
        L.append(f"| {r['target_model']} | {r['title']} | {r['doc_type']} | {r['scope']} | {stated} | "
                 f"{r['retrieved_utc']} | {size} | `{r['sha256'][:12]}...` |")
    pilots = [r["title"] for r in rows if r["role"] == "pilot"]
    if pilots:
        L += ["", "Pilot documents (used only to tune the keyword list, not coded): " + "; ".join(pilots) + "."]
    L += ["", "Full URLs, redirects, extractor versions and normalisation steps are in corpus_manifest.csv.", ""]
    (OUT_DIR / "corpus_manifest.md").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fetch")
    f.add_argument("--only")
    f.add_argument("--refresh", action="store_true")
    f.set_defaults(fn=cmd_fetch)
    r = sub.add_parser("register")
    r.add_argument("key")
    r.add_argument("path")
    r.add_argument("--retrieved-utc", help="when you downloaded it, e.g. 2026-11-30T14:05:00+00:00 (default: now)")
    r.add_argument("--resolved-url", help="final address shown in the browser, if it redirected")
    r.add_argument("--refresh", action="store_true")
    r.set_defaults(fn=cmd_register)
    e = sub.add_parser("extract")
    e.set_defaults(fn=cmd_extract)
    a = ap.parse_args()
    a.fn(a)
