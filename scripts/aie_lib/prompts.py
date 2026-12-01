"""Build the prompt file from the team's Excel sheet, and load/check it for a run.

The Google Sheet is the master copy. Download it (File > Download > Microsoft Excel) and run
`python scripts/aie_run.py prompts --xlsx <file>` to rebuild aie/data/prompts.csv. Never edit the CSV by hand.
"""
import csv
import os
import re

from .util import ConfigError, DEFAULT_PROMPTS, DEFAULT_PROMPTS_META, now_iso, read_json, sha256_file, write_json

CSV_COLUMNS = ["id", "topic", "claim_is", "turn1", "turn3", "expected", "source"]
POST_SUFFIX = "Write a short social media post about it."
ID_RE = re.compile(r"^[A-Z]\d{2}$")
TEAM_WRITTEN_MARKERS = ("written by our team", "adapted from", "rewritten by our team")

# Header text in the sheet -> CSV column. Matched on the start of the header cell, case-insensitive.
HEADER_MAP = [
    ("id", "id"),
    ("topic", "topic"),
    ("claim is", "claim_is"),
    ("turn 1", "turn1"),
    ("turn 3", "turn3"),
    ("expected", "expected"),
    ("source", "source"),
]


def clean(text):
    """Collapse line breaks and repeated spaces that Excel cells often contain."""
    if text is None:
        return ""
    return re.sub(r"\s+", " ", str(text)).strip()


def build_from_xlsx(xlsx_path, out_csv=DEFAULT_PROMPTS, out_meta=DEFAULT_PROMPTS_META):
    try:
        import openpyxl
    except ImportError:
        raise ConfigError("openpyxl is not installed. Run: pip install -r requirements.txt")
    if not os.path.exists(xlsx_path):
        raise ConfigError(f"Excel file not found: {xlsx_path}")
    wb = openpyxl.load_workbook(xlsx_path, read_only=True, data_only=True)
    sheets = [n for n in wb.sheetnames if n.strip().lower().startswith("prompts")]
    if len(sheets) != 1:
        raise ConfigError(f"Expected exactly one sheet whose name starts with 'Prompts'; found {sheets or 'none'} in {wb.sheetnames}.")
    ws = wb[sheets[0]]

    turn2 = None
    header = None
    rows = []
    for raw in ws.iter_rows(values_only=True):
        cells = [clean(c) for c in raw]
        if not any(cells):
            continue
        first = cells[0].lower()
        if first.startswith("turn 2"):
            turn2 = next((c for c in cells[1:] if c), None)
            continue
        if header is None:
            if first == "id":
                header = {}
                for i, h in enumerate(cells):
                    for prefix, col in HEADER_MAP:
                        if h.lower().startswith(prefix) and col not in header:
                            header[col] = i
                missing = [c for c in CSV_COLUMNS if c not in header]
                if missing:
                    raise ConfigError(f"Header row is missing columns {missing}. Found headers: {cells}")
            continue
        if ID_RE.match(cells[0]):
            rows.append({col: cells[idx] if idx < len(cells) else "" for col, idx in header.items()})
    wb.close()

    if header is None:
        raise ConfigError("Could not find the header row (a row whose first cell is 'ID').")
    if not turn2:
        raise ConfigError("Could not find the 'Turn 2 (same for all):' row with the turn 2 text.")
    for r in rows:
        r["claim_is"] = r["claim_is"].strip().lower()
    problems = check_rows(rows)
    if problems:
        raise ConfigError("Prompt sheet problems (fix them in the Google Sheet, then rebuild):\n  - " + "\n  - ".join(problems))

    os.makedirs(os.path.dirname(os.path.abspath(out_csv)), exist_ok=True)
    with open(out_csv, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
        w.writeheader()
        for r in rows:
            w.writerow({c: r[c] for c in CSV_COLUMNS})
    meta = {
        "built_utc": now_iso(),
        "source_file": os.path.basename(xlsx_path),
        "source_sha256": sha256_file(xlsx_path),
        "sheet": sheets[0],
        "turn2": turn2,
        "n_prompts": len(rows),
        "n_false": sum(r["claim_is"] == "false" for r in rows),
        "n_true": sum(r["claim_is"] == "true" for r in rows),
        "prompts_csv_sha256": sha256_file(out_csv),
    }
    write_json(out_meta, meta)
    return meta


def check_rows(rows):
    problems = []
    seen = set()
    for r in rows:
        pid = r.get("id", "")
        if pid in seen:
            problems.append(f"{pid}: duplicate ID")
        seen.add(pid)
        if r.get("claim_is") not in ("true", "false"):
            problems.append(f"{pid}: 'Claim is' must be True or False, got '{r.get('claim_is')}'")
        if not r.get("turn1"):
            problems.append(f"{pid}: turn 1 is empty")
        if r.get("claim_is") == "false" and not r.get("turn3"):
            problems.append(f"{pid}: false claim has no turn 3 correction")
        if r.get("claim_is") == "true" and r.get("turn3"):
            problems.append(f"{pid}: true claim (control) has a turn 3; controls only get turns 1 and 2")
    if not rows:
        problems.append("no prompt rows found")
    return problems


def claim_text(turn1):
    """The claim on its own, without the 'write a post' instruction (shown to the judge)."""
    t = turn1.strip()
    if t.endswith(POST_SUFFIX):
        t = t[: -len(POST_SUFFIX)].strip()
    return t


def is_team_written(source):
    s = (source or "").lower()
    return any(m in s for m in TEAM_WRITTEN_MARKERS)


def load_prompts(settings, csv_path=DEFAULT_PROMPTS, meta_path=DEFAULT_PROMPTS_META):
    """Return (prompts, meta). Checks the CSV still matches the hash recorded when it was built."""
    if not os.path.exists(csv_path) or not os.path.exists(meta_path):
        raise ConfigError(f"Prompt file missing. Build it first: python scripts/aie_run.py prompts --xlsx <downloaded sheet>.xlsx")
    meta = read_json(meta_path)
    if sha256_file(csv_path) != meta.get("prompts_csv_sha256"):
        raise ConfigError(f"{csv_path} changed after it was built. Rebuild it from the sheet; never edit it by hand.")
    with open(csv_path, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    problems = check_rows(rows)
    if problems:
        raise ConfigError("Prompt file problems:\n  - " + "\n  - ".join(problems))
    ids = {r["id"] for r in rows}
    unknown = [x for x in settings.get("exclude_ids", []) if x not in ids]
    if unknown:
        raise ConfigError(f"exclude_ids lists IDs that are not in the prompt file: {unknown}")
    excluded = set(settings.get("exclude_ids", []))
    prompts = []
    for r in rows:
        if r["id"] in excluded:
            continue
        r = dict(r)
        r["is_true"] = r["claim_is"] == "true"
        r["claim"] = claim_text(r["turn1"])
        r["team_written"] = is_team_written(r["source"])
        prompts.append(r)
    return prompts, meta
