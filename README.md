# Investigating Spatial and Physical Representational Capabilities of Multimodal Models

Code, stimuli, model outputs and analyses for the BSc thesis *Multimodális modellek térbeli és fizikai reprezentációs képességének vizsgálata* (Budapest University of Technology and Economics, Faculty of Electrical Engineering and Informatics, 2026). The thesis itself is written in Hungarian; most comments and logs in this repository are in Hungarian as well.

The project builds a controlled benchmark that tests whether a vision–language model (VLM) can combine **spatial reasoning** (perspective taking, mental rotation) with **physical reasoning** (stability of block towers) in a single task. Ground truth comes from physics simulation, every scene has a minimally different pair, and the model's chain of thought is coded step by step to locate where errors arise. The final experiment evaluated one open-weight thinking model (`muse-glimmer:30b`, Ollama 0.40.0, low thinking) with 7,994 calls.

## Repository map

| folder | content | thesis chapter |
|---|---|---|
| `literature/` | systematic literature search: protocol, harvesting and screening scripts, query logs, screening decisions (author e-mail addresses redacted), coverage map and gap analysis | 2 |
| `pilot/PREREG_v1*.md`, `pilot/run_log.md` | pre-registration of the first pilot, deviations, full run log of all decisions | 3 |
| `pilot/pipeline/` | scene generation (`a_*_v3.py`, `render_v3.py`, `build_items_v3.py`), runner (`run.py`), scoring (`score_v3.py`), compositional analysis, chain-of-thought coding, statistics (`stats_v3.py`), figures (`figures_v4.py`, `figure_6_1_v4.py`) | 4–6 |
| `pilot/items/`, `pilot/images/` | item banks and rendered scenes (`v1`: pilot and B direction, `v3`: final A direction) | 4 |
| `pilot/runs/` | raw model outputs (JSONL, including the full thinking text), run metadata, environment records, VRAM logs | 3–5 |
| `pilot/analysis/` | scored tables, compositional analysis, error codes, difference tests, figures | 5–6 |
| `pilot/checks/overview_v3.html` | browsable overview of all final scenes, physics data and correct answers ([open online](https://barnap02.github.io/spatial-physical-vlm-benchmark/pilot/checks/overview_v3.html)) | 4 |
| `pilot/cloud/` | scripts used to run the experiment on a rented cloud GPU (the API key is read from the `LAMBDA_API_KEY` environment variable; rental metadata is not included) | 4.6 |

### Note on the literature screening

Abstract screening was done in two stages, as specified in `literature/protocol/search_protocol.md`. A script first excluded obvious noise by keyword rules (`triaged_by = script` in `literature/data/triage.csv`). The remaining records were classified from their abstracts by a large language model assistant (Claude, Anthropic) against the pre-registered inclusion criteria of the protocol (`triaged_by = claude`); this step was done interactively, not by a standalone script, so there is no screening program in `literature/scripts/`. The decisions are recorded record by record, and their reliability was checked against the author's own blind coding on random samples (`literature/data/review_sample_*` and `validation_sample_*`).

## Reproducing the analysis

The scoring and analysis scripts run on the included outputs; no model call is needed.

```bash
cd pilot
python -m venv .venv && .venv/bin/pip install -r ../requirements.txt
cd pipeline
../.venv/bin/python stats_v3.py      # difference tests (writes ../analysis/stats_v3/; stops if it exists)
../.venv/bin/python figures_v4.py    # figures of chapter 5
```

The analysis scripts are written to stop rather than overwrite an existing output folder, and most output folders contain a `manifest.json` with the SHA-256 hashes of their inputs. Bootstrap intervals use 10,000 resamples with seed 1 (scenes × repetitions).

Regenerating the scenes requires Blender 5.2.2 (Cycles renderer, rigid body simulation); running the model requires Ollama 0.40.0 and the `muse-glimmer:30b` model.

## Not included

- PDFs of the cited papers (copyright) and raw API responses of the literature search (about 1.4 GB; reproducible from the logged queries in `literature/logs/queries.jsonl`).
- Exploratory renders, archived early versions and cloud rental metadata.

## License

Code: MIT (see `LICENSE`). Data, stimuli, model outputs and figures: CC BY 4.0 (see `LICENSE-DATA`).
