# Concord — Backend

A minimal FastAPI backend for **Concord**. Right now it's a skeleton: the
endpoints return realistic-looking **placeholder data** so the frontend can be
built against a stable contract. A later session will wire in the Claude API.

## Layout

```
Backend/
  app/
    __init__.py     # marks app/ as a package
    main.py         # the FastAPI app: 3 endpoints + CORS
    models.py       # Pydantic request/response models (the JSON contract)
  tests/
    test_main.py    # pytest tests for all 3 endpoints
  pytest.ini        # pytest config (sets import path)
  requirements.txt  # dependencies
  .env.example      # template for env vars (copy to .env later)
  .venv/            # virtual environment (gitignored)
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

From the `Backend/` folder, with the venv activated:

```bash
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
