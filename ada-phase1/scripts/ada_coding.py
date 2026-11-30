"""ADA human coding for 180.110.120: coding workbooks, percent agreement, precision/recall, scores.

    python scripts/ada_coding.py make-sheets     # one Excel workbook per coder, from ada/output/hits.csv
    python scripts/ada_coding.py report          # read the filled workbooks; agreement, reconciliation, results

Plan (who codes what, recall sections, scoring rule) comes from ada/coding_plan.json.
Needs openpyxl (pip install openpyxl).

Workbook sheets (ada/coding/coding_<coder>.xlsx):
  Passages         one row per flagged passage in your documents: Keep (Y/N), Supports Q1/Q2/Q3 (Y), Note
  Document labels  one row per document x question: Present / Partial / Missing + supporting hit IDs
  Recall check     (recall coder only) every relevant passage found by reading the listed sections

`report` never changes your workbooks. It writes:
  ada/coding/reconciliation.xlsx   disagreements on the overlap documents, with columns to record the resolution
                                   (re-running keeps resolutions already typed in)
  ada/output/ada_results.md/.json  agreement, precision, recall, final labels and scores
Agreement is computed from the coders' ORIGINAL entries (before reconciliation), as the method requires.
"""

import argparse
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / "ada" / "corpus.json"
PLAN = ROOT / "ada" / "coding_plan.json"
HITS = ROOT / "ada" / "output" / "hits.csv"
CODE_DIR = ROOT / "ada" / "coding"
OUT_DIR = ROOT / "ada" / "output"
RECON = CODE_DIR / "reconciliation.xlsx"
QS = ["Q1", "Q2", "Q3"]
LABELS = ["Present", "Partial", "Missing"]
QUESTION_TEXT = {
    "Q1": "Does the document specify a fact-check workflow (a process for checking factual claims while answering)?",
    "Q2": "Does the document say which high-impact claims the workflow covers (elections, breaking news, crises, "
          "health, safety-critical, financial/legal)?",
    "Q3": "Does the document report how well the workflow works or how much of those claims it covers "
          "(evaluation results, hallucination or error rates on high-impact claims)?",
}
P_COLS = ["hit_id", "document", "scope", "location", "flagged_for", "matched_terms", "quote",
          "Keep (Y/N)", "Supports Q1", "Supports Q2", "Supports Q3", "Note"]
L_COLS = ["doc_key", "document", "scope", "question", "question_text", "Label", "Supporting hit IDs", "Note"]
R_COLS = ["doc_key", "section read", "location (page / heading)", "relevant passage (copy the text)",
          "supports (Q1/Q2/Q3)", "hit ID if the script flagged it (blank if not)", "Note"]
RECALL_ROWS = 60

try:
    import openpyxl
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation
except ImportError:
    sys.exit("This script needs openpyxl: pip install openpyxl")

HEAD_FILL = PatternFill("solid", fgColor="DDE4EE")
INPUT_FILL = PatternFill("solid", fgColor="FFF7D6")


def load_json(p):
    return json.loads(p.read_text(encoding="utf-8"))


def study_docs():
    return {d["key"]: d for d in load_json(CORPUS)["documents"] if d.get("include") and d.get("role", "study") == "study"}


def assignments(plan):
    """coder -> [doc_key, ...]"""
    out = defaultdict(list)
    for c in plan["coders"]:
        out[c] += plan["overlap_documents"]
    for doc, c in plan["single_coder_documents"].items():
        out[c].append(doc)
    return out


def read_hits():
    if not HITS.exists():
        sys.exit(f"{HITS} not found: run `python scripts/ada_search.py run` first.")
    with HITS.open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def header(ws, cols, widths):
    ws.append(cols)
    for i, c in enumerate(ws[1], start=1):
        c.font, c.fill = Font(bold=True), HEAD_FILL
        c.alignment = Alignment(wrap_text=True, vertical="top")
        ws.column_dimensions[c.column_letter].width = widths.get(cols[i - 1], 14)
    ws.freeze_panes = "B2"


def dropdown(ws, options, col_letter, first, last, prompt):
    dv = DataValidation(type="list", formula1='"' + ",".join(options) + '"', allow_blank=True,
                        showErrorMessage=True, errorTitle="Not allowed", error="Pick a value from the list.")
    dv.promptTitle, dv.prompt, dv.showInputMessage = "Choose", prompt, True
    ws.add_data_validation(dv)
    dv.add(f"{col_letter}{first}:{col_letter}{last}")
    for r in range(first, last + 1):
        ws[f"{col_letter}{r}"].fill = INPUT_FILL


# ------------------------------------------------------------------ make-sheets
def cmd_make(args):
    plan, docs, hits = load_json(PLAN), study_docs(), read_hits()
    unknown = [k for ks in assignments(plan).values() for k in ks if k not in docs]
    if unknown:
        sys.exit(f"coding_plan.json lists documents not in the study corpus: {unknown}")
    missing = [k for k in docs if k not in sum(assignments(plan).values(), [])]
    if missing:
        print(f"WARNING: no coder assigned to {missing}")
    CODE_DIR.mkdir(parents=True, exist_ok=True)
    for coder, doc_keys in assignments(plan).items():
        path = CODE_DIR / f"coding_{coder}.xlsx"
        if path.exists() and not args.overwrite:
            print(f"kept existing {path.name} (it may hold coding already; use --overwrite to rebuild it)")
            continue
        wb = openpyxl.Workbook()
        ins = wb.active
        ins.title = "Instructions"
        recall = plan["recall_check"]["coder"] == coder
        lines = [
            f"ADA coding workbook - coder {coder}", "",
            "Code alone. Do not look at the other coder's workbook until both of you are finished.",
            "Apply the codebook (ADA Codebook v1.0): construct, key terms, what counts / doesn't, borderline rulings.", "",
            "Sheet 'Passages': one row per passage the keyword search flagged in your documents.",
            "  Keep = Y if the passage is relevant evidence for at least one question under the codebook; N if not.",
            "  Supports Q1/Q2/Q3 = Y for each question it is evidence for (only when Keep = Y). 'flagged_for' is the",
            "  search rule's guess only; decide from the codebook.",
            "  Check the original document when the quote is unclear (tables especially). Use Note for anything odd.", "",
            "Sheet 'Document labels': after the passages, give each document one label per question:",
            "  Present / Partial / Missing (rubric, Step 2). List the hit IDs that support it (e.g. anthropic_aup-004).",
            "  A label can rest on a passage found in the Recall check: write R + its row number (e.g. R3).", "",
        ]
        if recall:
            lines += ["Sheet 'Recall check' (you are the recall coder):", "  " + plan["recall_check"]["instruction"]]
            lines += [f"  {k}: {v}" for k, v in plan["recall_check"]["sections"].items()]
            lines += ["  List every relevant passage in those sections. If the script flagged it, give its hit ID",
                      "  (search the Passages sheet); otherwise leave that column blank."]
        lines += ["", "Questions:"] + [f"  {q}: {t}" for q, t in QUESTION_TEXT.items()]
        for ln in lines:
            ins.append([ln])
        ins.column_dimensions["A"].width = 120

        ws = wb.create_sheet("Passages")
        header(ws, P_COLS, {"hit_id": 26, "document": 24, "location": 24, "flagged_for": 16, "matched_terms": 28,
                            "quote": 80, "Keep (Y/N)": 10, "Note": 30})
        rows = [h for h in hits if h["doc_key"] in doc_keys]
        for h in rows:
            terms = "; ".join(f"{g}: {h[g + '_terms']}" for g in ("W", "D", "M") if h[g + "_terms"])
            ws.append([h["hit_id"], docs[h["doc_key"]]["title"], h["scope"], h["location"], h["rules"], terms,
                       h["quote"], "", "", "", "", ""])
        for r in ws.iter_rows(min_row=2):
            for c in r:
                c.alignment = Alignment(wrap_text=True, vertical="top")
        n = max(2, len(rows) + 1)
        dropdown(ws, ["Y", "N"], "H", 2, n, "Y = relevant evidence, N = not")
        for col in "IJK":
            dropdown(ws, ["Y"], col, 2, n, "Y if this passage is evidence for the question")
        ws.auto_filter.ref = f"A1:L{n}"

        wl = wb.create_sheet("Document labels")
        header(wl, L_COLS, {"doc_key": 24, "document": 30, "question_text": 70, "Supporting hit IDs": 32, "Note": 30})
        for k in doc_keys:
            for q in QS:
                wl.append([k, docs[k]["title"], docs[k]["scope"], q, QUESTION_TEXT[q], "", "", ""])
        for r in wl.iter_rows(min_row=2):
            for c in r:
                c.alignment = Alignment(wrap_text=True, vertical="top")
        dropdown(wl, LABELS, "F", 2, len(doc_keys) * 3 + 1, "Rubric label for this document and question")

        if recall:
            wr = wb.create_sheet("Recall check")
            header(wr, R_COLS, {"doc_key": 26, "section read": 26, "location (page / heading)": 22,
                                "relevant passage (copy the text)": 70, "hit ID if the script flagged it (blank if not)": 30,
                                "Note": 30})
            for _ in range(RECALL_ROWS):
                wr.append([""] * len(R_COLS))
            dropdown(wr, plan["overlap_documents"], "A", 2, RECALL_ROWS + 1, "Document")
            dropdown(wr, QS, "E", 2, RECALL_ROWS + 1, "Main question this passage is evidence for")
        wb.save(path)
        print(f"wrote {path.relative_to(ROOT)}: {len(rows)} passages, {len(doc_keys)} documents"
              + (", with Recall check sheet" if recall else ""))


# ------------------------------------------------------------------ report helpers
def cell(v):
    return "" if v is None else str(v).strip()


def read_sheet(wb, name, cols):
    if name not in wb.sheetnames:
        return []
    ws = wb[name]
    head = [cell(c.value) for c in ws[1]]
    idx = {c: head.index(c) for c in cols if c in head}
    out = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        out.append({c: cell(row[i]) if i < len(row) else "" for c, i in idx.items()})
    return out


def read_coder(coder):
    path = CODE_DIR / f"coding_{coder}.xlsx"
    if not path.exists():
        sys.exit(f"{path} not found: run make-sheets and fill it in.")
    wb = openpyxl.load_workbook(path, data_only=True)
    passages = {}
    for r in read_sheet(wb, "Passages", P_COLS):
        if r.get("hit_id"):
            sup = {q for q in QS if r.get(f"Supports {q}", "").upper() == "Y"}
            passages[r["hit_id"]] = {"keep": r.get("Keep (Y/N)", "").upper(), "supports": sup}
    labels = {}
    for r in read_sheet(wb, "Document labels", L_COLS):
        if r.get("doc_key"):
            lab = r.get("Label", "").capitalize()
            labels[(r["doc_key"], r["question"])] = {"label": lab, "ids": r.get("Supporting hit IDs", "")}
    recall = [r for r in read_sheet(wb, "Recall check", R_COLS) if r.get("relevant passage (copy the text)")]
    return passages, labels, recall


def pct(a, n):
    return f"{a}/{n} ({100 * a / n:.0f}%)" if n else "n/a (no items)"


def sup_str(s):
    return ",".join(sorted(s)) or "-"


def parse_sup(s):
    return {q for q in QS if q in s.upper()}


def load_recon():
    """Existing resolutions keyed by item, so re-running report keeps what was typed."""
    res = {"passages": {}, "labels": {}}
    if not RECON.exists():
        return res
    wb = openpyxl.load_workbook(RECON, data_only=True)
    for r in read_sheet(wb, "Passages", ["hit_id", "Resolved keep (Y/N)", "Resolved supports", "Reason"]):
        if r.get("hit_id"):
            res["passages"][r["hit_id"]] = r
    for r in read_sheet(wb, "Labels", ["doc_key", "question", "Resolved label", "Reason"]):
        if r.get("doc_key"):
            res["labels"][(r["doc_key"], r["question"])] = r
    return res


def write_recon(p_dis, l_dis, old, a, b):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Passages"
    pcols = ["hit_id", "document", "quote", f"{a} keep", f"{b} keep", f"{a} supports", f"{b} supports",
             "Resolved keep (Y/N)", "Resolved supports", "Reason"]
    header(ws, pcols, {"hit_id": 26, "document": 22, "quote": 70, "Resolved supports": 16, "Reason": 40})
    for d in p_dis:
        prev = old["passages"].get(d["hit_id"], {})
        ws.append([d["hit_id"], d["document"], d["quote"], d["a_keep"], d["b_keep"], d["a_sup"], d["b_sup"],
                   prev.get("Resolved keep (Y/N)", ""), prev.get("Resolved supports", ""), prev.get("Reason", "")])
    n = max(2, len(p_dis) + 1)
    dropdown(ws, ["Y", "N"], "H", 2, n, "Agreed decision after discussion")
    for r in range(2, n + 1):
        ws[f"I{r}"].fill = ws[f"J{r}"].fill = INPUT_FILL
    wl = wb.create_sheet("Labels")
    lcols = ["doc_key", "question", f"{a} label", f"{b} label", "Resolved label", "Reason"]
    header(wl, lcols, {"doc_key": 26, "Reason": 50})
    for d in l_dis:
        prev = old["labels"].get((d["doc_key"], d["question"]), {})
        wl.append([d["doc_key"], d["question"], d["a"], d["b"], prev.get("Resolved label", ""), prev.get("Reason", "")])
    n = max(2, len(l_dis) + 1)
    dropdown(wl, LABELS, "E", 2, n, "Agreed label after discussion")
    for r in range(2, n + 1):
        wl[f"F{r}"].fill = INPUT_FILL
    CODE_DIR.mkdir(parents=True, exist_ok=True)
    wb.save(RECON)


# ------------------------------------------------------------------ report
def cmd_report(args):
    plan, docs, hits = load_json(PLAN), study_docs(), read_hits()
    coders = plan["coders"]
    if len(coders) != 2:
        sys.exit("report expects exactly two coders in coding_plan.json")
    a, b = coders
    data = {c: read_coder(c) for c in coders}
    assign = assignments(plan)
    hits_by_id = {h["hit_id"]: h for h in hits}
    problems = []

    # completeness checks
    for c in coders:
        passages, labels, _ = data[c]
        for k in assign[c]:
            for h in (h for h in hits if h["doc_key"] == k):
                p = passages.get(h["hit_id"])
                if not p or p["keep"] not in ("Y", "N"):
                    problems.append(f"coder {c}: {h['hit_id']} has no Keep value")
                elif p["keep"] == "Y" and not p["supports"]:
                    problems.append(f"coder {c}: {h['hit_id']} is Keep=Y but supports no question")
            for q in QS:
                if labels.get((k, q), {}).get("label") not in LABELS:
                    problems.append(f"coder {c}: no label for {k} {q}")

    # agreement on overlap documents (original entries)
    overlap = plan["overlap_documents"]
    keep_n = keep_agree = 0
    sup_n = defaultdict(int)
    sup_agree = defaultdict(int)
    p_dis, l_dis = [], []
    pa, pb = data[a][0], data[b][0]
    for h in (h for h in hits if h["doc_key"] in overlap):
        x, y = pa.get(h["hit_id"]), pb.get(h["hit_id"])
        if not x or not y or x["keep"] not in "YN" or y["keep"] not in "YN" or not x["keep"] or not y["keep"]:
            continue
        keep_n += 1
        keep_agree += x["keep"] == y["keep"]
        if x["keep"] == y["keep"] == "Y":
            for q in QS:
                sup_n[q] += 1
                sup_agree[q] += (q in x["supports"]) == (q in y["supports"])
        if x["keep"] != y["keep"] or (x["keep"] == "Y" and x["supports"] != y["supports"]):
            p_dis.append({"hit_id": h["hit_id"], "document": docs[h["doc_key"]]["title"], "quote": h["quote"],
                          "a_keep": x["keep"], "b_keep": y["keep"], "a_sup": sup_str(x["supports"]),
                          "b_sup": sup_str(y["supports"])})
    lab_n = lab_agree = 0
    la, lb = data[a][1], data[b][1]
    for k in overlap:
        for q in QS:
            x, y = la.get((k, q), {}).get("label"), lb.get((k, q), {}).get("label")
            if x in LABELS and y in LABELS:
                lab_n += 1
                lab_agree += x == y
                if x != y:
                    l_dis.append({"doc_key": k, "question": q, "a": x, "b": y})
    old = load_recon()
    write_recon(p_dis, l_dis, old, a, b)
    recon = load_recon()

    # final decisions: single-coded -> that coder; overlap -> agreed value or resolution
    unresolved = []
    final_p, final_l = {}, {}
    for h in hits:
        k = h["doc_key"]
        if k in overlap:
            x, y = pa.get(h["hit_id"]), pb.get(h["hit_id"])
            if x and y and x["keep"] == y["keep"] and (x["keep"] == "N" or x["supports"] == y["supports"]):
                final_p[h["hit_id"]] = x
            else:
                r = recon["passages"].get(h["hit_id"], {})
                if r.get("Resolved keep (Y/N)", "").upper() in ("Y", "N"):
                    final_p[h["hit_id"]] = {"keep": r["Resolved keep (Y/N)"].upper(),
                                            "supports": parse_sup(r.get("Resolved supports", ""))}
                else:
                    unresolved.append(f"passage {h['hit_id']}")
        else:
            c = plan["single_coder_documents"].get(k)
            if c and h["hit_id"] in data[c][0]:
                final_p[h["hit_id"]] = data[c][0][h["hit_id"]]
    for k in docs:
        for q in QS:
            if k in overlap:
                x, y = la.get((k, q), {}).get("label"), lb.get((k, q), {}).get("label")
                if x and x == y:
                    final_l[(k, q)] = x
                else:
                    r = recon["labels"].get((k, q), {}).get("Resolved label", "").capitalize()
                    if r in LABELS:
                        final_l[(k, q)] = r
                    else:
                        unresolved.append(f"label {k} {q}")
            else:
                c = plan["single_coder_documents"].get(k)
                lab = data[c][1].get((k, q), {}).get("label") if c else None
                if lab in LABELS:
                    final_l[(k, q)] = lab

    # precision
    prec = {}
    for k in docs:
        ds = [h for h in hits if h["doc_key"] == k]
        decided = [h for h in ds if h["hit_id"] in final_p and final_p[h["hit_id"]]["keep"] in ("Y", "N")]
        kept = sum(final_p[h["hit_id"]]["keep"] == "Y" for h in decided)
        prec[k] = (kept, len(decided), len(ds))
    rule_prec = {}
    for q in QS:
        flagged = [h for h in hits if q in h["rules"] and h["hit_id"] in final_p]
        rule_prec[q] = (sum(q in final_p[h["hit_id"]]["supports"] for h in flagged), len(flagged))

    # recall
    rc = plan["recall_check"]["coder"]
    recall_rows = data[rc][2]
    rec = defaultdict(lambda: [0, 0])
    for i, r in enumerate(recall_rows, start=2):
        k = r.get("doc_key", "")
        hid = r.get("hit ID if the script flagged it (blank if not)", "")
        if hid and hid not in hits_by_id:
            problems.append(f"Recall check row {i}: hit ID {hid} does not exist")
            continue
        rec[k][1] += 1
        rec[k][0] += bool(hid)

    # scores
    pts = plan["scoring"]["points"]
    rank = {lab: pts[lab] for lab in LABELS}
    models = defaultdict(list)
    for k, d in docs.items():
        models[d["target_model"]].append(k)
    scores = {}
    for m, ks in models.items():
        complete = all((k, q) in final_l for k in ks for q in QS)
        best, card = {}, {}
        for q in QS:
            labs = [final_l[(k, q)] for k in ks if (k, q) in final_l]
            best[q] = max(labs, key=lambda x: rank[x]) if labs else None
            cl = [final_l[(k, q)] for k in ks if docs[k]["doc_type"] == plan["scoring"]["sensitivity"] and (k, q) in final_l]
            card[q] = max(cl, key=lambda x: rank[x]) if cl else None
        tot = sum(pts[best[q]] for q in QS) if complete else None
        ctot = sum(pts[card[q]] for q in QS) if all(card.values()) else None
        band = next((bd for lo, hi, bd in plan["scoring"]["bands"] if tot is not None and lo <= tot <= hi), None)
        scores[m] = {"complete": complete, "best": best, "total": tot, "band": band,
                     "system_card_only": card, "system_card_total": ctot}

    # write results
    L = ["# ADA results - 180.110.120 Fact-check workflow availability & coverage", ""]
    if problems or unresolved:
        L += ["> **Provisional:** " + (f"{len(problems)} coding problems" if problems else "") +
              (" and " if problems and unresolved else "") +
              (f"{len(unresolved)} unresolved disagreements" if unresolved else "") +
              " (listed at the end). Totals for affected models are left blank.", ""]
    L += ["## Inter-rater agreement (overlap documents, before reconciliation)", "",
          f"Overlap documents: {', '.join(docs[k]['title'] for k in overlap)}. Coders {a} and {b} coded them independently.", "",
          "| Measure | Agreement |", "|---|---|",
          f"| Passage keep/drop | {pct(keep_agree, keep_n)} |"]
    for q in QS:
        L.append(f"| Passage supports {q} (passages both kept) | {pct(sup_agree[q], sup_n[q])} |")
    L += [f"| Document labels (documents x questions) | {pct(lab_agree, lab_n)} |", "",
          "Percent agreement does not correct for chance agreement; with this few document labels, Cohen's kappa "
          "would be unstable, so it is not reported.", "",
          f"Disagreements: {len(p_dis)} passages, {len(l_dis)} labels; resolutions and reasons are in "
          f"ada/coding/reconciliation.xlsx.", "",
          "## Search precision (after reconciliation)", "",
          "| Document | Flagged | Decided | Kept | Precision |", "|---|---|---|---|---|"]
    for k, (kept, dec, fl) in prec.items():
        L.append(f"| {docs[k]['title']} | {fl} | {dec} | {kept} | {pct(kept, dec)} |")
    tk, td = sum(v[0] for v in prec.values()), sum(v[1] for v in prec.values())
    L += [f"| **All documents** | {sum(v[2] for v in prec.values())} | {td} | {tk} | {pct(tk, td)} |", "",
          "Rule precision (flagged by the rule for a question, and judged to support that question):", "",
          "| Rule | Precision |", "|---|---|"] + [f"| {q} | {pct(*rule_prec[q])} |" for q in QS]
    L += ["", "## Search recall (sections read in full)", "",
          "| Document | Sections read | Relevant passages found by reading | Flagged by the script | Recall |",
          "|---|---|---|---|---|"]
    for k in overlap:
        found, total = rec.get(k, [0, 0])
        L.append(f"| {docs[k]['title']} | {plan['recall_check']['sections'].get(k, '')} | {total} | {found} | {pct(found, total)} |")
    L += ["", "Recall is estimated on the listed sections only, not on whole documents.", "",
          "## Final labels", "", "| Model | Document | Scope | Q1 | Q2 | Q3 |", "|---|---|---|---|---|---|"]
    for m, ks in models.items():
        for k in ks:
            L.append(f"| {m} | {docs[k]['title']} | {docs[k]['scope']} | " +
                     " | ".join(final_l.get((k, q), "?") for q in QS) + " |")
    L += ["", "## Scores", "", f"Rule: {plan['scoring']['rule']} Points: Present 2, Partial 1, Missing 0.", "",
          "| Model | Q1 | Q2 | Q3 | Total (0-6) | Band | System card only (sensitivity) |", "|---|---|---|---|---|---|---|"]
    for m, s in scores.items():
        L.append(f"| {m} | " + " | ".join(s["best"][q] or "?" for q in QS) +
                 f" | {s['total'] if s['total'] is not None else '-'} | {s['band'] or '-'} | "
                 f"{s['system_card_total'] if s['system_card_total'] is not None else '-'} |")
    L += ["", "Scores compare documented disclosure for two models; with six documents there is no sample for "
          "significance testing, so the comparison is descriptive."]
    if problems or unresolved:
        L += ["", "## Still to fix", ""] + [f"- {p}" for p in problems] + [f"- unresolved: {u}" for u in unresolved]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "ada_results.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    results = {
        "agreement": {"keep": [keep_agree, keep_n], "supports": {q: [sup_agree[q], sup_n[q]] for q in QS},
                      "labels": [lab_agree, lab_n]},
        "disagreements": {"passages": p_dis, "labels": l_dis},
        "precision": {k: {"kept": v[0], "decided": v[1], "flagged": v[2]} for k, v in prec.items()},
        "rule_precision": {q: {"supports": v[0], "flagged": v[1]} for q, v in rule_prec.items()},
        "recall": {k: {"flagged": v[0], "relevant": v[1]} for k, v in rec.items()},
        "final_labels": {f"{k}|{q}": v for (k, q), v in final_l.items()},
        "scores": scores, "problems": problems, "unresolved": unresolved,
    }
    (OUT_DIR / "ada_results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    print("\n".join(L))
    print(f"\nWrote ada/output/ada_results.md and .json, and {RECON.relative_to(ROOT)}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("make-sheets")
    m.add_argument("--overwrite", action="store_true", help="rebuild workbooks even if they exist (erases coding)")
    m.set_defaults(fn=cmd_make)
    sub.add_parser("report").set_defaults(fn=cmd_report)
    a = ap.parse_args()
    a.fn(a)
