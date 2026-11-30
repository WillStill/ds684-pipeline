# ADA pipeline: 180.110.120 Fact-check workflow availability & coverage

The script finds candidate passages → both coders judge them separately → percent agreement → the script
reports precision, recall, final labels and scores. No model is used anywhere.

## Setup (once)

```
pip install openpyxl pypdf
```

Also install **poppler** for PDF paragraphs: `brew install poppler` (Mac), `apt install poppler-utils`
(Linux), or `conda install -c conda-forge poppler` (Windows). Run every command from the repository root.

## Run order

| # | Command | What it does | You then |
|---|---|---|---|
| 1 | `python scripts/ada_corpus.py fetch` | Saves dated, hashed copies of the 6 study documents and 2 pilot documents | `register` any document a site blocked (see `ada/PHASE1_README.md`) |
| 2 | `python scripts/ada_corpus.py extract` | Extracts text with page/section locations; writes the corpus table and the extraction spot-check sheet | Fill in `ada/output/extraction_check.csv` and the confirmed dates in `corpus_manifest.csv` |
| 3 | `python scripts/ada_search.py pilot` | Runs the keyword list on the pilot documents only | Adjust `ada/keywords.json`, rerun, then **freeze** it (version `1.0` + date) and commit |
| 4 | `python scripts/ada_search.py run` | Runs the frozen list on the 6 study documents → `ada/output/hits.csv` | Nothing; go to 5 |
| 5 | `python scripts/ada_coding.py make-sheets` | Builds `ada/coding/coding_A.xlsx` and `coding_B.xlsx` | Each coder fills in their own workbook, **without** looking at the other |
| 6 | `python scripts/ada_coding.py report` | Percent agreement, a list of disagreements, precision, recall, final labels, scores | Meet, settle each disagreement in `ada/coding/reconciliation.xlsx`, then rerun `report` |

Before step 5, edit `ada/coding_plan.json`:
- coder names
- who codes which single-coded document
- who does the recall check
- the GPT-5.6 card's section names for the recall check

## The coding workbook

Every input cell is pale yellow and uses a dropdown, so a typo is rejected.

| Sheet | One row per | You enter |
|---|---|---|
| Instructions | — | (read it once) |
| Passages | flagged passage in your documents | **Keep** Y/N; **Supports Q1/Q2/Q3** = Y for each question it is evidence for; Note |
| Document labels | document × question | **Label** Present / Partial / Missing; the hit IDs that support it |
| Recall check *(recall coder only)* | relevant passage found by reading the listed sections | the passage, the question, and its hit ID if the script flagged it (blank if it didn't) |

Both coders get the two system cards (the overlap documents) plus their own share of the other four. Each
workbook shows only that coder's documents.

Tips:
- Sort or filter by `flagged_for` or `document`; the filter buttons are already on.
- The `flagged_for` column is the search rule's guess. Decide from the codebook.
- Check tables in the original PDF; their extracted text can be jumbled.

## What `report` produces

`ada/output/ada_results.md` (paste-ready tables) and `.json`:

1. **Inter-rater agreement** on the overlap documents, from the coders' entries **before** reconciliation:
   - passage keep/drop
   - "supports" for each question
   - the 6 document labels

   All are shown as counts and percent, e.g. "7/8 (88%)".
2. **Precision**: the share of flagged passages that were kept, per document and overall. Rule precision:
   the share of passages flagged for Qx that were judged to support Qx.
3. **Recall**: the share of relevant passages in the sections read that the script had flagged. This is an
   estimate for those sections only.
4. **Final labels** for every document and question:
   - single-coded documents: that coder's label
   - overlap documents: the agreed label, or the resolution from `reconciliation.xlsx`
5. **Scores** per model:
   - the best label across its documents for each question, Present 2 / Partial 1 / Missing 0, total 0–6,
     with its band
   - the system-card-only total, as the sensitivity check

`report` checks for blank cells, kept passages that support no question, and hit IDs that don't exist. Until
those are fixed and every disagreement is resolved, the results are marked **provisional** and totals stay
blank. It never edits the coding workbooks, and a rerun keeps resolutions already typed into
`reconciliation.xlsx`.

## What to keep for the paper and appendix

- `corpus_manifest.md` (documents, dates, hashes) and the filled `extraction_check.csv`
- the frozen `keywords.json` and its SHA-256 (printed in `search_summary.md`), plus your pilot change log
- `search_summary.md` (hits per document)
- both coding workbooks as submitted, `reconciliation.xlsx` (disagreements and reasons), and `ada_results.md`
- `.gitignore` keeps the copyrighted snapshot files out of the public repo; their metadata and hashes are committed
