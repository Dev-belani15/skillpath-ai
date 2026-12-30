# SkillPath AI

[**Live demo**](https://skillpath-ai.embarko.app/) · [Model card](ml/MODEL_CARD.md)

**A personalized mathematics learning studio powered by a trained knowledge-tracing model.**

SkillPath adapts practice to the learner's estimated knowledge rather than sending every learner through the same fixed sequence. It uses a real statistical machine-learning model, a transactional API and an original question bank. No cloud AI key or hosted LLM is necessary.

## What it does

- Creates a pseudonymous practice session, builds a six-topic mathematics skill map, and recommends a next step based on prerequisites and observed answers.
- Serves a curated lesson and question bank; grades attempts in the backend, updates mastery with Bayesian Knowledge Tracing, and recommends practice, progression or review.
- Prevents duplicate answer updates, isolates learners with opaque session cookies, persists progress, and supports session erasure.
- Runs a lightweight server-side inference engine from fitted model parameters, with reproducible offline training and separate held-out-learner evaluation.
- Provides authored hints and worked solutions. Optional local [Ollama integration](docs/local-llm.md) can supplement answers with explanatory text after submission. It is off by default and always falls back to authored content.

## Architecture

```text
Browser (accessible learning workspace)
   │ same-origin HTTP + opaque session
FastAPI — session, curriculum, attempts, dashboard, recommendations
   ├── SQLite transactions — learner, progress, question issuance
   ├── BKT inference — compact fitted parameters (no external service)
   └── optional local Ollama — explanations only

Offline: ASSISTments dataset → learner-separated fitting/evaluation → model artifact
```

**Tech:** Python 3.12, FastAPI, Uvicorn, SQLite, NumPy/SciPy (training only), browser-native HTML/CSS/JavaScript, optional Ollama. Single-process demo; no managed database or Redis is required. The design can be expanded to PostgreSQL and workers later, but those services are not part of this version.

## Start locally

**Windows PowerShell**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe start.py
```

**Linux/macOS**

```sh
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python start.py
```

Open http://127.0.0.1:8000. API docs are at http://127.0.0.1:8000/docs; health is `/api/health`. This starts the complete learning application with the supplied model, no permissions to a third-party service, no account credentials, and no additional data download.

Optional Docker local run: `docker compose up --build`. The named volume retains demo progress. Training is intentionally separate from runtime.

## Train and evaluate

The artifact in `ml/parameters.json` was fitted using the corrected ASSISTments 2009–2010 Skill Builder dataset. [Model card](ml/MODEL_CARD.md) documents the exact release, selected math tags, learner-held-out splitting, evaluation, calibration tradeoffs, limitations and reproduction steps. Raw student-level records are not included. The model's estimates are not a grade, disability diagnosis or proof that an educational intervention improves learning.

```sh
pip install -r requirements-train.txt
python ml/train.py /path/to/corrected-assistments.csv
```

The source question bank is new authored educational material, not copied from the training dataset. Broad topic mapping is an educational demonstration; validate locally before applying it to real learners.

## Deploy

The single process can be hosted on a Python/FastAPI-compatible platform, such as Embarko or Render. Use `pip install -r requirements.txt` and `python start.py`, with the platform-assigned `PORT`. Set `SKILLPATH_DB_PATH` to a persistent writable volume if supported; local disk may not persist across restarts on free plans. Set `SKILLPATH_SECURE_COOKIE=1` for HTTPS. Keep `SKILLPATH_LOCAL_LLM=0` for a public CPU-only demo. Do not expose a home Ollama instance to the internet. Public deployment needs platform authorization and appropriate storage/access policies; use anonymous demonstration sessions, not real school records.

## Verification

```sh
pip install -r requirements-test.txt
python data/verify_curriculum.py
python -m unittest discover -s tests -v
python -m unittest discover -s ml -p 'test_*.py' -v
node --check web/app.mjs
node --check web/ui.mjs
```

Development checks exercise API workflow, isolation, persistence, model inference, fallback tutor and input errors. The integrated desktop browser test verified a hint, a correct answer, an incorrect answer, changing mastery, an adaptive next question, the updated workspace, and model provenance. Mobile layout is implemented responsively but has not been checked on physical devices. The optional local LLM path was tested with simulated responses, not a running Ollama model. A model's predictive evaluation is separate from evidence of educational improvement; the latter requires a real learner study. See `docs/` for local tutor configuration and design notes.

## Scope and privacy

The current application covers arithmetic, fractions, decimals, percentages, algebra and geometry. It uses pseudonymous browser sessions; no student names or email addresses are required. It is an educational prototype, not school production software or a formal assessment service. A deployed production service would require retention policies, abuse controls, backups, consent/access controls appropriate to the learner population and an independently evaluated curriculum.
