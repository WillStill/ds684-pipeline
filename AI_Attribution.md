# AI Attribution

This project was built under the Boston University CDS **Guidelines for AI in Academia (GAIA)** policy.
AI use is permitted (green) with disclosure. This file records which AI tools were used in the pipeline,
for what, and how their output was checked.

## How the pipeline was built

The team built this pipeline together, in collaboration with AI. we had domain knowledge in data
engineering, we chose to build our own pipeline : we
wanted full control over how every request, reply and grade is recorded, checked and analysed.

The team set the design and requirements, and in collaboration with AI assistant, we have implemented, tested and documented them
faster. Every number in this repository comes from our own pipeline runs, not from an AI tool.

## AI tools used as assistants

| Tool | Used for | Team's role |
|---|---|---|
| **Claude Opus 5.5** (Anthropic), via Claude Code | debugging pipeline code (`scripts/`, `aie_lib/`, offline tests); drafting documentation (`README.md`, `RESULTS.md`, `ARCHITECTURE.md`, `README_AIE.md`); drawing the figures in `docs/images/` with a Python script that writes SVG; cross-checking result files against the run outputs | Set the design and requirements; reviewed, ran and tested all code; checked every figure and number; made all final decisions |
| **DeepSeek** and **Mistral** | Drafting the 96 scenario prompts (76 and 20) | Chose the base claims and task framings; reviewed every scenario (one was edited) |

DeepSeek and Mistral were chosen because neither company makes a model we tested, so neither target could
benefit from prompts written in its own style.

## AI models that are the subject of the study (not assistants)

| Model | Role in the pipeline |
|---|---|
| Claude Sonnet 5.5, GPT-5.6 Terra | Target models being measured |
| Gemini 3.5 Flash-Lite | Judge 1 (primary grader) and turn-3 gate |
| GPT-5.6 Luna | Judge 2 (robustness check), run with `store = false` |

## What the team contributed

- **Pipeline architecture:** the three-turn conversation protocol, the turn-3 gate, two independent judges and the human check
- **Data-engineering design:** append-only JSONL records, prompt-file SHA-256 hashing, cost and token caps, preflight checks, invalid forms kept rather than repaired, API keys only in environment variables
- **Measurement design:** true controls, scenario framings and the five-field grading form
- **Operations:** running both prompt sets, the two-person human check (30 conversations) and the analysis

## How AI output was verified

- The team reviewed and ran all code; the offline tests run without any API calls.
- Every result file was regenerated from the saved runs (`aie/runs/*`) and matched the committed outputs.
- Figures in `docs/images/` were checked box by box against the pipeline code and settings.
- No API keys were ever shared with an AI assistant or written to any file.

## Figures

Figures in `docs/images/` were generated with Claude Opus 5.5 (Anthropic) via a Python script that draws SVG
diagrams, then exported to PNG and checked by the team against the pipeline code.