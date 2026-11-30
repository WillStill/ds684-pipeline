# INSTRUCTION
## For `extraction_check.csv`

Here's how to fill in the spot-check sheet, `extraction_check.csv`. It's a quick check, about 30 to 45 minutes for all 40 rows, and one person can do it all or you can split the rows between you.

**For each row:**

1. Open the original document. For PDFs, go to the page number in the `location` column. For web pages, open the page and use Ctrl+F to search for a few words from the excerpt.
2. Compare the `extracted_excerpt` column with what you see on the original.
3. Fill in the five empty columns:

| Column | What to enter |
|---|---|
| **checked_by** | Your initials |
| **matches_rendered** | **Y** if it's the same words in the same order. **partial** if the words are there but jumbled, merged or split. **N** if text is missing or wrong |
| **table_on_page** | **Y** if that page or passage has a table, otherwise **N** |
| **table_readable** | **Y** if you could still read the table's numbers correctly from the excerpt, **N** if not, **NA** if there's no table |
| **issue_notes** | A few words on what's wrong, if anything. Leave blank if nothing is |

**Examples from your sheet:**

- **anthropic_aup, page 10** (the human-in-the-loop passage): it should read the same as the PDF → `Y`, `N`, `NA`, blank note.
- **anthropic_sonnet55_card, page 13** (the biology evaluation table): the cells run together into one line → `partial`, `Y`, `N`, "table cells flattened into one line."
- **pilot_openai_gpt55_card, page 3** (table of contents): it's jumbled, but there's nothing to code there → `partial`, `N`, `NA`, "contents page, dot leaders and numbers mixed in."
- **openai_model_spec** rows: these are web text, so they'll almost always be `Y`, `N`, `NA`.

**When you're done:**

1. Save the file as CSV. If Excel asks, keep the CSV format.
2. In `corpus_manifest.csv`, fill in the `document_date_confirmed` column by checking the date printed on each document. Write "none stated" for the Constitution.
3. Count the results for the paper, e.g. "36 of 40 matched, 4 partial (all tables)." That sentence goes in the Corpus paragraph of your ADA Method section.

Then move on to the pilot search: `python scripts\ada_search.py pilot`.

# NEXT STEPS 
## Only AFTER `extraction_check.csv` manual review: **Pilot Search**

The pilot search is a practice run of your keyword list on two documents you aren't studying: the older Claude Sonnet 5 and GPT-5.5 system cards. It lets you test and fix the list of keywords before using it on the real six documents.

**What it does**: it runs every keyword on the two pilot cards and writes two files:

`pilot_hits.csv`: every flagged passage, with the keywords that triggered it.
`pilot_summary.md`: how many passages each keyword flagged in each card.

**What you do with it**:

1. Look at the summary. If a keyword flags dozens of passages, read a few of them in `pilot_hits.csv`. If most are irrelevant, cut or narrow that keyword in `keywords.json`.
2. Skim the hallucination and election sections of the two pilot cards. If you spot a relevant passage the search missed, consider adding a keyword.
3. Rerun the pilot after each change, and keep a short note of what you changed and why.
4. When you're happy, freeze the list: in `keywords.json`, set `"version": "1.0"` and `"frozen_on"` to today's date.

Only then do you run `python scripts\ada_search.py run` on the six study documents.