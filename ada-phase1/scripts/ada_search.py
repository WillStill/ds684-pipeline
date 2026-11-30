"""ADA Steps 4 and 7 for 180.110.120: run the keyword list over the extracted text and save candidate passages.

    python scripts/ada_search.py pilot      # Step 4: run on the pilot documents only, to tune ada/keywords.json
    python scripts/ada_search.py run        # Step 7: run the FROZEN list on the study documents

Reads ada/corpus.json, ada/keywords.json and ada/text/ (made by ada_corpus.py extract). Writes, in ada/output/:
  pilot_hits.csv + pilot_summary.md     (pilot)
  hits.csv + search_summary.md          (run)  - hits.csv has blank columns for the two coders

A "unit" is one paragraph (PDF) or one paragraph / list item (HTML). Rules (see keywords.json):
  Q1  any workflow (W) term     Q2  W term + high-impact (D) term in the same unit
  Q3  metric (M) term + a number in the same unit, or within the next 8 units on the same page (tables)
Worked-example blocks (e.g. the Model Spec's sample conversations) and headings are counted but not searched.
Every saved quote is re-checked word-for-word (ignoring whitespace) against the document's flat text.
No model is used; the output is a list of candidates for human coding, not a judgment.
"""

import argparse
import csv
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / "ada" / "corpus.json"
KEYWORDS = ROOT / "ada" / "keywords.json"
TEXT_DIR = ROOT / "ada" / "text"
OUT_DIR = ROOT / "ada" / "output"
WINDOW = 40          # characters either side of a match checked against the term's exclude pattern
LOOKAHEAD = 8        # Q3 table rule: how many following units on the same page may hold the number
CODER_COLUMNS = ["coder", "keep (Y/N)", "supports (Q1/Q2/Q3/none)", "note"]


def compact(s):
    return re.sub(r"\s+", "", s)


def load_keywords():
    raw = KEYWORDS.read_bytes()
    kw = json.loads(raw)
    terms = []
    for group, items in kw["groups"].items():
        for t in items:
            if not t.get("use", True):
                continue
            flags = 0 if t.get("case_sensitive") else re.I
            terms.append({**t, "group": group, "rx": re.compile(t["pattern"], flags),
                          "ex": re.compile(t["exclude"], re.I) if t.get("exclude") else None})
    return kw, terms, re.compile(kw["number_pattern"], re.I), hashlib.sha256(raw).hexdigest()


def match_terms(text, terms, excluded):
    found = defaultdict(list)                     # group -> [term, ...]
    for t in terms:
        for m in t["rx"].finditer(text):
            ctx = text[max(0, m.start() - WINDOW):m.end() + WINDOW]
            if t["ex"] and t["ex"].search(ctx):
                excluded[t["term"]] += 1
                continue
            if t["term"] not in found[t["group"]]:
                found[t["group"]].append(t["term"])
            break                                 # one kept match per term per unit is enough
    return found


def search_doc(doc, terms, number_rx, excluded, term_units):
    path = TEXT_DIR / f"{doc['key']}.jsonl"
    flat_path = TEXT_DIR / f"{doc['key']}.flat.txt"
    if not path.exists():
        return None
    units = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    flat = compact(flat_path.read_text(encoding="utf-8"))
    searchable = [u for u in units if u["kind"] not in ("example", "heading")]
    found = [match_terms(u["text"], terms, excluded) for u in searchable]
    has_num = [bool(number_rx.search(u["text"])) for u in searchable]
    hits = []
    for i, (u, f) in enumerate(zip(searchable, found)):
        for g in ("W", "D", "M"):
            for term in f.get(g, []):
                term_units[(doc["key"], term)] += 1
        rules = []
        if f.get("W"):
            rules.append("Q1")
            if f.get("D"):
                rules.append("Q2")
        follow = []                                  # Q3 table rule: caption/metric term, numbers in later cells
        if f.get("M") and not has_num[i] and u.get("page") is not None:
            for j in range(i + 1, min(i + 1 + LOOKAHEAD, len(searchable))):
                if searchable[j].get("page") != u.get("page"):
                    break
                follow.append(searchable[j]["text"])
                if has_num[j]:
                    break
            else:
                follow = []
            if follow and not number_rx.search(follow[-1]):
                follow = []
        if f.get("M") and (has_num[i] or follow):
            rules.append("Q3" if has_num[i] else "Q3 (number in following text on page)")
            if f.get("D"):
                rules.append("Q3_high_impact")
        if not rules:
            continue
        quote = u["text"] + (("  [FOLLOWING TEXT ON PAGE:] " + " | ".join(follow)) if follow else "")
        verified = compact(u["text"]) in flat and all(compact(t) in flat for t in follow)
        hits.append({
            "hit_id": f"{doc['key']}-{len(hits) + 1:03d}", "doc_key": doc["key"], "provider": doc["provider"],
            "target_model": doc["target_model"], "doc_type": doc["doc_type"], "scope": doc["scope"],
            "location": u["location"], "page": u.get("page") or "", "rules": "; ".join(rules),
            "W_terms": ", ".join(f.get("W", [])), "D_terms": ", ".join(f.get("D", [])),
            "M_terms": ", ".join(f.get("M", [])), "has_number": "Y" if has_num[i] else "N",
            "quote": quote, "quote_verified": "Y" if verified else "N",
        })
    words = len(flat_path.read_text(encoding="utf-8").split())
    return {"hits": hits, "units": len(units), "searched": len(searchable),
            "examples": sum(u["kind"] == "example" for u in units), "words": words}


def write_outputs(prefix, kw, kw_hash, docs, results, terms, excluded, term_units, mode):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    all_hits = [h for r in results.values() for h in r["hits"]]
    cols = list(all_hits[0]) + CODER_COLUMNS if all_hits else ["hit_id"]
    with (OUT_DIR / f"{prefix}hits.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for h in all_hits:
            w.writerow({**h, **{c: "" for c in CODER_COLUMNS}})

    L = [f"# ADA keyword search - {mode}", "",
         f"Keyword list version **{kw['version']}** (frozen on: {kw.get('frozen_on') or 'NOT FROZEN'}), "
         f"keywords.json sha256 `{kw_hash[:16]}...`; {len(terms)} terms in use.", "",
         "## Candidate passages per document", "",
         "| Document | Units searched | Worked examples skipped | Q1 | Q2 | Q3 | Q3 high-impact | All hits | Hits per 10k words | Quotes not verified |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for d in docs:
        r = results.get(d["key"])
        if not r:
            L.append(f"| {d['title']} | *no extracted text - run ada_corpus.py extract* | | | | | | | | |")
            continue
        c = Counter(rule.split(" (")[0] for h in r["hits"] for rule in h["rules"].split("; "))
        per10k = len(r["hits"]) / r["words"] * 10000 if r["words"] else 0
        bad = sum(h["quote_verified"] == "N" for h in r["hits"])
        L.append(f"| {d['title']} | {r['searched']} | {r['examples']} | {c['Q1']} | {c['Q2']} | {c['Q3']} | "
                 f"{c['Q3_high_impact']} | {len(r['hits'])} | {per10k:.1f} | {bad} |")
    L += ["", "Counts describe the search output only. They are not scores: longer documents produce more hits.", "",
          "## Matches per term", "",
          "Units containing each term (after exclusions), and matches removed by the term's exclude pattern. "
          "Use this in the pilot to drop terms that are mostly noise or never match.", "",
          "| Group | Term | Origin | " + " | ".join(d["key"] for d in docs) + " | Excluded matches |",
          "|---|---|---|" + "---|" * len(docs) + "---|"]
    for t in terms:
        counts = " | ".join(str(term_units.get((d["key"], t["term"]), 0)) for d in docs)
        L.append(f"| {t['group']} | {t['term']} | {t['origin']} | {counts} | {excluded.get(t['term'], 0)} |")
    if mode.startswith("pilot"):
        L += ["", "## Pilot checklist", "",
              "1. Read 20-30 rows of pilot_hits.csv. Note terms whose hits are mostly irrelevant (precision) and "
              "relevant pilot passages that were NOT flagged (recall): skim the honesty/hallucination and election "
              "sections of each pilot card for this.",
              "2. Edit keywords.json: set `use: false`, tighten a pattern, or add an exclude phrase. Rerun `pilot`.",
              "3. Make sure no change is aimed at one provider's wording (both pilot cards should look reasonable).",
              "4. Freeze: set version to `1.0` and `frozen_on`, commit, and record the changes you made in the paper's appendix."]
    (OUT_DIR / f"{prefix}summary.md" if prefix else OUT_DIR / "search_summary.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    return all_hits


def main(mode):
    kw, terms, number_rx, kw_hash = load_keywords()
    if mode == "run" and ("draft" in str(kw["version"]) or not kw.get("frozen_on")):
        print("WARNING: keywords.json is not frozen (version contains 'draft' or frozen_on is empty). "
              "Freeze it after the pilot, before running on study documents.\n")
    role = "pilot" if mode == "pilot" else "study"
    docs = [d for d in json.loads(CORPUS.read_text(encoding="utf-8"))["documents"]
            if d.get("include") and d.get("role", "study") == role]
    excluded, term_units, results = Counter(), Counter(), {}
    for d in docs:
        r = search_doc(d, terms, number_rx, excluded, term_units)
        if r:
            results[d["key"]] = r
            print(f"{d['key']}: {len(r['hits'])} candidate passages from {r['searched']} units")
        else:
            print(f"{d['key']}: no extracted text (run: python scripts/ada_corpus.py extract)")
    prefix = "pilot_" if mode == "pilot" else ""
    hits = write_outputs(prefix, kw, kw_hash, docs, results, terms, excluded, term_units,
                         "pilot documents" if mode == "pilot" else "study documents")
    bad = sum(h["quote_verified"] == "N" for h in hits)
    print(f"\nWrote ada/output/{prefix}hits.csv and {prefix or 'search_'}summary.md. "
          f"{len(hits)} candidate passages; quotes not verified: {bad}")
    sys.exit(1 if bad or len(results) < len(docs) else 0)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["pilot", "run"])
    main(ap.parse_args().mode)
