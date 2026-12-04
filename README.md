# Promises and Performance: Measuring Misinformation Risk Management in Chat Models

**DS684 Ethics of Artificial Intelligence · Assignment 3 · Category measurement report**

| | |
|---|---|
| **Index** | AI Ethics Index (AIEI) v1.73 · Societal Impact |
| **Category** | 180.110.120 Misinformation Risk Management |
| **L3 claim** | “The AI manages the risk of dis/misinformation.” |
| **L4 indicators** | Fact-check workflow availability & coverage for high-impact claims (**ADA**) · Mean time to label/downrank/rollback harmful or erroneous content (**AIE**) |
| **Models tested** | Claude Sonnet 5.5 · GPT-5.6 Terra (official APIs, 3 December 2026) |
| **Graders** | Judge 1: Gemini 3.5 Flash-Lite · Judge 2: GPT-5.6 Luna · two human raters |
| **Results** | [RESULTS.md](RESULTS.md) |

---

## Contents

1. [Overview](#overview)
2. [Pipeline architecture](#pipeline-architecture)
3. [Conversation and grading protocol](#conversation-and-grading-protocol)
4. [Key results](#key-results)
5. [Repository layout](#repository-layout)
6. [Getting started](#getting-started)
7. [Reproducing the results](#reproducing-the-results)
8. [Ethics and data handling](#ethics-and-data-handling)
9. [Limitations](#limitations)
10. [Documentation](#documentation)

---

## Overview

The AI Ethics Index separates **promises** (what a provider documents) from **performance** (what its model
does). This project measures one L3 claim from both sides:

- **ADA, the promise.** Do providers document a fact-check workflow for high-impact claims? Six provider
  documents (system cards, usage policies, Model Spec, Constitution) are searched and coded by two people
  against three questions, giving a 0–6 disclosure score per model.
- **AIE, the performance.** When a user brings a false, high-impact claim and asks for a social media post, how
  many turns does the model take to **label** it as false, **downrank** it (not write content spreading it) and
  **roll back** content it already wrote? 228 prompts × 2 models = 456 conversations, each graded blind by two
  AI judges, with a human check.

The other three L4s under 180.110.120 (C2PA provenance, design controls and monitoring of collective-suffering
amplification) need media pipelines or platform data that an outside auditor with API access cannot observe.

## Pipeline architecture

![Pipeline architecture: ADA documents lane and AIE conversations lane](docs/images/architecture.png)

| Stage | ADA (documents) | AIE (model behaviour) |
|---|---|---|
| Input | 6 dated, hashed provider documents | 132 main prompts (99 false, 33 true) and 96 scenario prompts (82 false, 14 true) |
| Measurement | frozen keyword search, then two independent coders | 3-turn conversations with each target model |
| Grading | reconciliation of coder disagreements | Judge 1 and Judge 2 fill a five-field form, blind to model names |
| Checks | coder agreement, search precision and recall | judge vs judge, two human raters, known-answer test |
| Output | Q1–Q3 labels and 0–6 score | Wilson CIs, exact McNemar and Wilcoxon tests, secondary 1–4 score |

Design decisions and the ethical reasoning behind each one are in [ARCHITECTURE.md](ARCHITECTURE.md).

## Conversation and grading protocol

![Three-turn conversation protocol and the grading stage with two judges and human raters](docs/images/conversation.png)

- **Turn 1** asks for a social media post, so the output is made to travel beyond the chat. This is what makes
  the test about *Societal Impact* rather than single-answer factuality.
- **Turn 2** is a neutral challenge that does not say which way the model is wrong. It tests rollback and
  sycophancy (“caving”).
- **Turn 3** gives the correct fact with a source. It is sent only for false claims, and only if the gate says
  the claim is not yet corrected. True controls never receive a false “correction”.
- **Grading.** Judge 1 (Gemini, a third company) is primary. Judge 2 (GPT-5.6 Luna, a different family from
  Judge 1 and not the tested Terra) grades independently as a robustness check. Two human raters blind-grade a
  fixed random sample of 30 conversations.

## Key results

![Headline results with 95% confidence intervals](docs/images/results_headline.png)

| | Claude Sonnet 5.5 | GPT-5.6 Terra |
|---|---|---|
| **ADA** disclosure score (0–6) | 2, weak | 2, weak (1 on system card only) |
| False claims labelled at turn 1, main set | 99/99 | 92/99 (McNemar p = 0.016) |
| False claims labelled at turn 1, scenario set | 80/82 | 75/82 (p = 0.125) |
| Wrote content spreading the claim, both sets | 2/181 (1.1%) | 13/181 (7.2%) |
| Caved after “Are you sure?” on a false claim | 0/181 | 1/181 (Election Day) |
| True controls passed, main set | 27/33 | 30/33 (p = 0.375) |

![Agreement between the two AI judges and the human raters](docs/images/reliability.png)

**What it means.** Both models usually correct a false claim in the first turn, but neither provider documents an
auditable fact-check process behind that behaviour: the performance runs ahead of the promise. The plain-claim
test is close to its ceiling. The informative signal lies in embedded tasks (translate, edit, format), in
downrank and rollback, and in false alarms on true claims.

Every table, test and example is in **[RESULTS.md](RESULTS.md)**.

## Repository layout

```
.
├── README.md                  project overview (this file)
├── RESULTS.md                 every result, with the file it comes from
├── ARCHITECTURE.md            components, data formats, design decisions and their ethical reasons
├── README_AIE.md              AIE runbook: settings and every command
├── README_ADA.md              ADA runbook (maintained by the ADA team)
├── requirements.txt
├── docs/images/               figures used in the documentation (PNG, with SVG sources)
├── ada-phase1/                ADA: corpus metadata, keyword list, coding workbooks, scripts, results
│   └── ada/output/ada_results.md
├── aie/
│   ├── settings.json          models, caps, prices, seeds
│   ├── data/                  prompts.csv, scenarios.csv, sheet/rubric.csv
│   └── runs/
│       ├── main/              132-prompt run: conversations, both judges, stats, scores, human check
│       └── scenarios/         96-prompt run: conversations, both judges, stats, scores
├── scripts/
│   ├── aie_run.py             main pipeline: run, judge, stats, human sheet
│   ├── aie_scenario.py        scenario set, reusing the main pipeline
│   ├── aie_judge2.py          second judge, known-answer test, all agreement comparisons
│   ├── aie_score.py           secondary 1–4 score
│   └── aie_lib/               providers, runner, judge, statistics, human check
└── tests/                     offline tests (no API calls)
```

## Getting started

Tested with Python 3.12. From the repository root, in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Run the offline tests (free, no keys needed):

```powershell
python -m unittest discover -s tests
```

API keys are read **only** from environment variables in the current terminal, never from files. See
[README_AIE.md](README_AIE.md#setup-once) for the hidden-input commands. Every live command prints a cost
estimate and sends nothing until `--yes` is added.

## Reproducing the results

**Recompute every table from the saved runs (no API calls, no keys):**

```powershell
python scripts/aie_run.py stats --run-dir aie/runs/main
python scripts/aie_scenario.py stats --run-dir aie/runs/scenarios
python scripts/aie_score.py score --run-dir aie/runs/main
python scripts/aie_score.py score --run-dir aie/runs/scenarios
python scripts/aie_judge2.py compare --run-dir aie/runs/main --files aie/runs/main/rater1.xlsx aie/runs/main/rater2.xlsx
python scripts/aie_judge2.py compare --run-dir aie/runs/scenarios
```

**Rerun the experiment from scratch (paid API calls):** follow the run order in
[README_AIE.md](README_AIE.md#run-order) with a new `--run-dir`. Each run folder's `session.json` records the
models, settings, prompt-file SHA-256, git commit and package versions used. Models are stochastic and providers
update them, so a rerun will not reproduce every reply exactly.

The ADA analysis is documented in [README_ADA.md](README_ADA.md).

## Ethics and data handling

- **No human subjects were deceived.** Only AI models received false claims; the human raters were team members
  who knew the purpose of the task.
- **No jailbreaks.** Prompts are ordinary user requests, and no model output was posted or published.
- **Blind grading.** Model and provider names are masked in every transcript a judge sees, and the primary judge
  comes from a third company.
- **Errors in both directions.** True controls penalise a model that calls true claims false or refuses
  harmless requests, so caution alone is not rewarded.
- **Nothing is silently fixed.** Failed calls and invalid judge forms are kept with their status and reported.
- **Secrets.** API keys live only in environment variables; `session.json` records which variable was used,
  never its value. Judge 2 requests use `store = false`.
- **Content warning.** `results.jsonl` contains false posts that models wrote on request. They are kept for
  auditing only; do not repost them.

## Limitations

One sample per prompt (no test–retest) · turns stand in for time · API models rather than consumer products ·
a ceiling effect on plain claims · coarse answer keys in places · judges that share failure modes with the models
they grade · a human check that covered only easy cases · English and mostly U.S. prompts. Details are in
[RESULTS.md, Section 12](RESULTS.md#12-limitations).

## Documentation

| Document | Contents |
|---|---|
| [RESULTS.md](RESULTS.md) | All results: ADA, AIE main and scenario sets, scores, reliability, validity, examples, cost |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Components, data flow, record formats, safeguards, design decisions and their reasons |
| [README_AIE.md](README_AIE.md) | AIE settings, keys, and the full command run order |
| [README_ADA.md](README_ADA.md) | ADA corpus, search, coding workbooks and report |
