# Concord — Backend

A FastAPI backend for **Concord**. The `/synthesize` and `/factcheck` endpoints
call the Claude API (`claude-opus-4-8`); `/health` is a liveness check. The API
key is read from `ANTHROPIC_API_KEY` (loaded from `.env` in local dev).

## Layout

```
Backend/
  app/
    __init__.py     # marks app/ as a package
    main.py         # the FastAPI app: 3 endpoints + CORS
    models.py       # Pydantic request/response models (the JSON contract)
    analysis.py     # all Claude API calls (streaming structured output)
    prompts.py      # system prompts for the Claude calls
    config.py       # loads .env + sets up logging
  tests/
    test_main.py    # pytest tests for all 3 endpoints
  pytest.ini            # pytest config (sets import path)
  requirements.txt      # runtime dependencies (what Render installs)
  requirements-dev.txt  # runtime + test tools (for running pytest locally)
  .python-version       # pins Python 3.11.9
  .env.example          # template for env vars (copy to .env)
  .venv/                # virtual environment (gitignored)
```

## Setup

```bash
cd Backend
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Run the dev server

From the `Backend/` folder, with the venv activated:

```bash
uvicorn app.main:app --reload --port 8000
```

- `app.main:app` = "in the `app/main.py` module, use the variable named `app`".
- `--reload` auto-restarts the server when you edit a file.
- Stop the server with **Ctrl+C**.

Then visit:

- Liveness check: <http://127.0.0.1:8000/health>
- Interactive API docs (try the endpoints in the browser): <http://127.0.0.1:8000/docs>
- Alternative docs: <http://127.0.0.1:8000/redoc>

## Run the tests

From the `Backend/` folder, with the venv activated. Tests need the dev tools
(pytest, httpx), so install those first:

```bash
pip install -r requirements-dev.txt
pytest
```

## Endpoints

### `GET /health`
Returns `{"status": "ok"}`. Use it to confirm the server is alive.

### `POST /synthesize`
Find where two sides agree and disagree.

Request:
```json
{
  "statements": [
    { "text": "We must prioritize child safety online.", "speaker": "Advocates" },
    { "text": "Broad rules slow useful features.",        "speaker": "Developers" }
  ]
}
```
`speaker` is optional. Response:
```json
{
  "sideA": { "label": "Youth advocates", "points": ["...", "..."] },
  "sideB": { "label": "AI developers",   "points": ["...", "..."] },
  "consensus": ["...", "..."],
  "disagreement": [ { "sideA": "...", "sideB": "..." } ]
}
```

### `POST /factcheck`
Assess a list of claims.

Request:
```json
{ "claims": ["The earth orbits the sun.", "Coffee cures cancer."] }
```
Response (one result per claim, same order):
```json
{
  "results": [
    { "claim": "The earth orbits the sun.", "status": "verified",   "source": null },
    { "claim": "Coffee cures cancer.",       "status": "unverified", "source": null }
  ]
}
```
`status` is one of `"verified"`, `"unverified"`, `"disputed"`. `source` is
currently **always `null`**: Claude is not asked for URLs it cannot verify
without web access. Real sources will be added later via a web-search step —
the field stays in the response shape so nothing breaks when that lands.

## Deploy (Render)

A `render.yaml` Blueprint at the **repo root** lets Render auto-configure this
service. If you set it up by hand in the dashboard instead, use these values:

| Setting | Value |
|---|---|
| Root directory | `Backend` |
| Build command | `pip install -r requirements.txt` |
| Start command | `uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
| Runtime | Python 3.11.9 (via `PYTHON_VERSION` env var / `.python-version`) |

Render assigns the port via `$PORT` and requires binding to `0.0.0.0` — that's
only used on Render. **Local dev is unchanged:** you still run
`uvicorn app.main:app --reload --port 8000`.

**API key:** set `ANTHROPIC_API_KEY` in the Render dashboard → **Environment**
tab. It's a `sync: false` placeholder in `render.yaml`, so the real key is never
committed.

**CORS:** currently open to all origins — see `app/main.py`,
`app.add_middleware(CORSMiddleware, allow_origins=["*"], ...)`. Tighten
`allow_origins` to your deployed frontend's URL once you know it.
