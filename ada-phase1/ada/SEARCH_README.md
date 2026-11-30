# ADA Step 4 (pilot and freeze the keyword list) and Step 7 (search the study documents)

Run Phase 1 first (`PHASE1_README.md`). `ada_corpus.py extract` also extracts the two **pilot documents**:
the Claude Sonnet 5 and GPT-5.5 system cards, one per provider. They are earlier models, so they share each
provider's vocabulary but are never coded or scored.

## Files

| Path | What it is |
|---|---|
| `ada/keywords.json` | Keyword list: groups W (workflow, Q1), D (high-impact, Q2), M (metrics, Q3), exclusions, number pattern |
| `scripts/ada_search.py` | Runs the list; `pilot` mode uses the pilot documents, `run` mode the study documents |
| `ada/output/pilot_hits.csv`, `pilot_summary.md` | Pilot output |
| `ada/output/hits.csv`, `search_summary.md` | Study output; `hits.csv` has blank columns for coding |

## How the search works

The search goes through each paragraph (a PDF layout block, or an HTML paragraph or list item):

| Rule | A paragraph is flagged when it contains |
|---|---|
| Q1 | any W term |
| Q2 | a W term **and** a D term |
| Q3 | an M term **and** a number. For tables, the number may sit in one of the next 8 blocks on the same page; the quote then includes that text, marked `[FOLLOWING TEXT ON PAGE:]` |
| Q3_high_impact | a Q3 paragraph that also contains a D term |

Other details:
- Each term has an optional `exclude` pattern, checked within 40 characters of the match (e.g. "verify" is
  dropped in "Cyber Verification Program", "source" in "open source").
- `MASK` matches capitals only.
- Worked examples (the Model Spec's sample conversations) and headings are skipped and counted.
- Every quote is re-checked word for word against the snapshot text; `quote_verified = N` means something
  is wrong, so don't cite it until you've checked the original.

## Step 4: pilot, adjust, freeze

```
python scripts/ada_search.py pilot
```

1. Open `pilot_summary.md`. The **Matches per term** table shows, per pilot document, how many paragraphs
   each term flagged and how many matches its exclusions removed. Look for:
   - terms with many hits: read some in `pilot_hits.csv`; if most are irrelevant, tighten the pattern, add
     an exclusion, or set `"use": false`
   - terms with zero hits in both documents: keep if they belong to the construct (Step 1), since the study
     documents may still use them
   - "suggested" terms (added to your team list): keep or drop each one
2. Check recall: skim the honesty/hallucination and election sections of each pilot card, and note any
   relevant passage that was not flagged. Add a term only if it follows from your Step 1 definitions.
3. Apply each change to both providers. Don't add a term because one provider uses it unless it fits your
   definitions.
4. Rerun `pilot` after each change. Keep a short change log (date, change, reason) for the appendix.
5. **Freeze:** in `keywords.json`, set `"version": "1.0"` and `"frozen_on": "2026-11-30"` (your date), and
   commit. The summary prints the file's SHA-256, so the paper can name the exact list used.

## Step 7: search the study documents

```
python scripts/ada_search.py run
```

The script warns if the list is not frozen. It writes `hits.csv` (one row per flagged paragraph: hit ID,
document, scope, location, rules, matched terms, quote, verification) and `search_summary.md`, which has
counts per document, hits per 10,000 words, and matches per term.

The counts describe the search, not a score. A longer document produces more hits.

## Hand-off to coding

Don't copy `hits.csv` by hand. `python scripts/ada_coding.py make-sheets` builds one workbook per coder from
it (see `README_ADA.md`).

## Paragraph for ADA Method: keyword search (edit to your final numbers)

> **Candidate retrieval.** A keyword list in three groups was derived from the construct definition:
> fact-check workflow terms (Q1; e.g. *verify*, *citation*, *web search*, *knowledge cutoff*), high-impact
> claim terms (Q2; e.g. *election*, *breaking news*, *health*), and evaluation terms (Q3; e.g.
> *hallucination*, *SimpleQA*), with exclusion phrases for known false matches (Appendix X). The list was
> tuned on two pilot documents not in the study corpus (the Claude Sonnet 5 and GPT-5.5 system cards) and
> frozen as v1.0 on [date] (SHA-256 [hash]) before any study document was searched. A paragraph was flagged
> for Q1 if it contained a workflow term, for Q2 if it also contained a high-impact term, and for Q3 if an
> evaluation term appeared with a number in the same paragraph or in the following table cells on the same
> page. Worked examples were excluded. The search flagged [N] paragraphs across six documents
> ([n] per document; Table X), all of which were verified word for word against the saved snapshots. Flags
> identify candidates only; whether a passage supports a question was decided by human coders using the
> rubric.
