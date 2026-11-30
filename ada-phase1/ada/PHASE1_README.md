# ADA Phase 1: build the corpus (Steps 5-6)

Indicator: 180.110.120, "Fact-check workflow availability & coverage for high-impact claims" (ADA).

Phase 1 produces a fixed, verifiable set of documents. Every later quote and label points back to one of
these snapshots, and the SHA-256 hash shows the file was not changed afterwards.

## Files

| Path | What it is |
|---|---|
| `ada/corpus.json` | The document list (6 study documents, the optional GPT-5.6 August addendum, 2 pilot documents for Step 4). Edit it **before** taking snapshots |
| `scripts/ada_corpus.py` | Saves snapshots, extracts text, writes the manifest and spot-check sheet |
| `scripts/ada_web.py` | HTML parser from the course prototype (unchanged) |
| `ada/snapshots/` | Saved documents plus a `.meta.json` per file (URL, retrieval time, hash) |
| `ada/text/` | Extracted text: `KEY.jsonl` (one paragraph per line, with location) and `KEY.flat.txt` (used later to verify quotes) |
| `ada/output/corpus_manifest.csv` / `.md` | Corpus table for the paper and appendix |
| `ada/output/extraction_check.csv` | Spot-check sheet you fill in by hand |

## Step 5: save dated copies

Before anything else, decide on the GPT-5.6 system card (see "Decisions" below), then:

```
python scripts/ada_corpus.py fetch
```

Some sites block scripts (OpenAI's pages often do). For any document the script reports as failed:

1. Open the URL in your browser.
2. Save it: a PDF as-is, a web page with **File > Save Page As > "Webpage, HTML only"**.
3. Register it, giving the time you downloaded it and the final address if the browser redirected:

```
python scripts/ada_corpus.py register openai_usage ~/Downloads/usage-policies.html --retrieved-utc 2026-11-30T15:10:00+00:00 --resolved-url https://openai.com/policies/usage-policies/
```

Downloading the same document again later produces a new hash and date. Don't do that after coding
starts unless you record why.

## Step 6: extract and spot-check

```
python scripts/ada_corpus.py extract
```

Then open `ada/output/extraction_check.csv`. It lists 5 pages (PDF) or 5 passages (HTML) per document,
chosen with a fixed random seed so the sample can be reproduced. For each PDF, one of the five is a page
that mentions a table or figure. For each row:

1. Open the original document at that location.
2. Compare it with `extracted_excerpt` and fill in:
   - **matches_rendered**: `Y` (same text), `partial` (text present but out of order, broken words or
     missing pieces), or `N` (text missing or garbled)
   - **table_on_page** / **table_readable**: whether a table's numbers survive extraction in a usable order
   - **issue_notes**: what is wrong, if anything
3. Put your initials in `checked_by`.

Also open `corpus_manifest.csv` and fill in **document_date_confirmed** by looking at each document. The
script only guesses dates (`document_date_detected`); the Model Spec date comes from its page title, and
the system cards' dates from their cover pages. Write "none stated" if the page has no date.

### What to do with problems

- **Garbled table:** when coding Q3, read that table in the original PDF and cite it by page and table
  number. Note in the paper that some table values were read from the rendered PDF.
- **Paragraph numbers:** PDF paragraphs come from poppler's layout blocks (`pdftotext`, part of poppler;
  install it with `brew install poppler`, `apt install poppler-utils`, or conda on Windows). Without poppler
  the script falls back to `pypdf` with **one unit per page**, which makes the Q2 "same paragraph" rule
  mean "same page". The `unit_granularity` column in the manifest shows which one was used. Cite PDFs by
  **page** either way. HTML locations use the heading path, as in the prototype.
- **Text missing from a whole section** (`N` rows): re-download the document or try the other extractor
  (pdftotext vs. pypdf) before coding. Record what you did.

## Decisions to record

| Decision | Default in corpus.json | Record in the paper |
|---|---|---|
| Three document types per model: usage policy, model spec or constitution, system card | As listed | Why these types; product and API docs excluded (a limitation for "availability") |
| Anthropic has no document called a model spec | Claude's Constitution used as its equivalent | One sentence saying so |
| GPT-5.6 has several system cards: a June preview, the main July 9 card, and an August addendum | Main card included; August addendum `include: false` | Which GPT-5.6 variant and version the group tests (Sol, Terra or Luna; July or August), and therefore which cards apply. If you test the August ChatGPT release, set the addendum to `include: true` |
| Usage policies and model specs cover all of a provider's models; system cards cover one | `scope` field | Keep the scope tag next to every finding |
| Snapshots are copyrighted | Not committed to GitHub (see `.gitignore`) | The repo has URLs, dates and hashes; files are available to graders on request |

## Paragraph for ADA Method: corpus (edit to your final numbers)

> **Corpus.** For each target model we collected three public documents from its provider: a usage
> policy, a model-behaviour specification (OpenAI's Model Spec; for Anthropic, Claude's Constitution,
> which serves the same role), and the model's system card [list exact versions]. Usage policies and
> specifications apply to all of a provider's models; system cards are model-specific, and this scope is
> reported with every finding. Each document was saved on [date] with its source URL, final URL after
> redirects, retrieval time and SHA-256 hash (Appendix Table X); analysis used only these snapshots. Text
> was extracted with [pdftotext 24.x / Python html.parser], with Unicode normalisation and re-joining of
> hyphenated line breaks. A fixed random sample of five pages or passages per document (seed 684),
> including one table page per PDF, was compared by hand with the rendered document: [n/N] matched,
> [k] matched partially, and [list issues, e.g. table cells out of order]. Table values affected by
> extraction errors were read from the rendered PDF.
