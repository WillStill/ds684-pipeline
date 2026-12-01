# DS684 Assignment 3: 180.110.120 Misinformation Risk Management

Two closely related AIEI v1.73 L4 indicators, measured on GPT-5.6 and Claude Sonnet 5.5:

| Mode | L4 indicator | How |
|---|---|---|
| ADA (documents) | Fact-check workflow availability & coverage for high-impact claims | keyword search of provider documents, two coders, agreement → `README_ADA.md` |
| AIE (model tests) | Mean time to label/downrank/rollback harmful or erroneous content | 2-3 turn chats, Gemini judge, statistics, human check → `README_AIE.md` |

## Repository layout

```
ada-phase1/  ADA work (managed by the ADA team; see README_ADA.md)
aie/         AIE data: data/prompts.csv, data/sheet/ (team sheet as CSV), settings.json, runs/
scripts/     AIE code: aie_run.py + aie_lib/
tests/       offline tests (python -m unittest discover -s tests)
```

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```