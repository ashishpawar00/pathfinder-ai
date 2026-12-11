# Pathfinder AI — Hybrid, Local-First AI Career Guidance

Pathfinder AI turns a student's education, interests, strengths and goals into a practical career starting plan: matched career paths with explainable scores, good-fit roles, a 30-day action plan, skills to build and free learning resources. It runs on your own computer with local AI models (Ollama), so personal details stay private, and it still works with no AI model at all.

## Key features

| Feature | What it does |
|---|---|
| Explainable career matching | Scores the profile against a curated knowledge base of 14 career paths and shows a match % and *why* for the top 3 |
| Grounded AI generation (RAG) | The top matches are injected into the LLM prompt so even a 0.5B-parameter local model gives relevant, India-specific advice |
| Three AI providers | Fast local model (`qwen2.5:0.5b`), Thoughtful local model (`phi4-mini`), optional DeepSeek cloud |
| Automatic fallback | If the chosen model fails (Ollama off, bad output, no internet), the next provider answers, ending with a built-in offline engine, so the user always gets a plan |
| Output repair | Tolerates messy model output (code fences, extra text, wrong list sizes) and repairs it instead of failing |
| Bilingual | English and Hindi (Devanagari) guidance |
| Free resources | Links to NPTEL, SWAYAM, Kaggle, freeCodeCamp, Skill India and more, chosen per career |
| Export | Copy, download as .txt, or print / save as PDF |
| Privacy | No account, no database; form is saved only in the browser's local storage |
| Tested | 7 automated tests (`pytest`) cover matching, fallback, output repair, Hindi and validation |

## Architecture

```
Browser (static/index.html + app.js)
        │  POST /api/guide
        ▼
FastAPI backend (app.py)
  1. Validate input (Pydantic)
  2. match_careers()  ──►  careers.py knowledge base  ──► top-3 matches + reasons
  3. Build grounded prompt (profile + matched careers)
  4. Provider chain:  Ollama (local) → DeepSeek (cloud, optional) → Offline engine
  5. extract_json() + repair_guidance()  → validated GuidanceResponse
        ▼
JSON plan → rendered as match bars, roles, 30-day plan, skills, resources
```

**Endpoints:** `GET /` (app), `GET /health` (status of models), `GET /api/careers` (knowledge base), `POST /api/guide` (create plan), `GET /docs` (interactive API docs).

## Tech stack

Python 3.12, FastAPI, Pydantic v2, Uvicorn, Ollama (local LLMs), DeepSeek API (optional), vanilla HTML/CSS/JavaScript (no framework), pytest.

## How to run

1. Install [Ollama](https://ollama.com) and pull the models (optional; the offline engine works without them):
   ```
   ollama pull qwen2.5:0.5b
   ollama pull phi4-mini
   ```
2. Double-click `start-pathfinder.cmd`. It finds Python, installs requirements if needed, starts the server and opens http://localhost:8001.
   Or manually: `pip install -r requirements.txt` then `python -m uvicorn app:app --port 8001`.
3. Optional cloud mode: copy `.env.example` to `.env` and set `DEEPSEEK_API_KEY`.

Run the tests: `python -m pytest -q`

## Project structure

```
career-guidance/
├── app.py               FastAPI app: validation, prompt, providers, fallback, repair
├── careers.py           Career knowledge base, matching, offline engine, RAG context
├── static/              index.html, app.js, styles.css, favicon.svg
├── tests/test_app.py    Automated tests
├── requirements.txt
├── .env.example         Config template (real .env is git-ignored)
└── start-pathfinder.cmd One-click launcher for Windows
```

## Limitations and future scope

- Match scoring is keyword-based; future versions could use sentence embeddings for semantic matching.
- The knowledge base covers 14 career paths; it can be extended with salary bands from verified sources, more regional languages, and job-portal integration.
- Guidance is exploratory and is not a guarantee of job outcomes.

## Live deployment (Render)

The repo includes `render.yaml`. On Render: **New → Blueprint** (or Web Service) → connect this GitHub repo → set the secret `DEEPSEEK_API_KEY` → Deploy.
Hosted mode (`PATHFINDER_HOSTED=1`) skips local Ollama models (a free cloud server cannot run them) and uses DeepSeek cloud with the offline engine as fallback. Each visitor gets at most `PATHFINDER_CLOUD_LIMIT` (default 15) cloud plans per hour, to protect the API budget. Free Render services sleep after inactivity, so the first visit can take about a minute.
