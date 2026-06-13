"""
Concord backend — FastAPI application.

Start the dev server from the Backend/ folder with:

    uvicorn app.main:app --reload --port 8000

Then open the interactive docs at http://127.0.0.1:8000/docs

Endpoints:
    GET  /health      — liveness check
    POST /synthesize  — find common ground across statements (calls Claude)
    POST /factcheck   — assess a list of claims              (calls Claude)

The /synthesize and /factcheck endpoints call the Claude API via app.analysis.
This module is the thin HTTP layer: it validates input (via the Pydantic models),
delegates to the analysis layer, and turns any Claude/parse failure into a clean
HTTP error instead of a crash.
"""

import logging

import anthropic
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app import config  # noqa: F401  (loads .env + logging before anything needs the key)
from app.analysis import AnalysisError, factcheck_claims, synthesize_statements
from app.models import (
    FactCheckRequest,
    FactCheckResponse,
    HealthResponse,
    SynthesizeRequest,
    SynthesizeResponse,
)

logger = logging.getLogger("concord")

app = FastAPI(
    title="Concord API",
    description=(
        "Backend for Concord — an objective tool for finding common ground in "
        "a conversation. /synthesize and /factcheck are powered by Claude."
    ),
    version="0.2.0",
)

# --- CORS (Cross-Origin Resource Sharing) ----------------------------------
# The frontend runs as a SEPARATE app on a different origin during development
# (e.g. http://localhost:8080). By default, browsers block a page on one origin
# from calling an API on another. CORS is the server saying "these origins are
# allowed to call me." For local dev we allow any origin; before production,
# replace ["*"] with your real frontend URL(s).
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],      # DEV ONLY — restrict to your frontend URL for prod
    allow_credentials=False,  # must be False while allow_origins is ["*"]
    allow_methods=["*"],
    allow_headers=["*"],
)


def _to_http_error(exc: Exception) -> HTTPException:
    """Translate a Claude/parse failure into a clean HTTP response.

    Never includes the API key or raw internals in the message returned to the
    client. (The full traceback is logged server-side for debugging.)
    """
    if isinstance(exc, anthropic.AuthenticationError):
        return HTTPException(
            status_code=500,
            detail="Claude API authentication failed. Check ANTHROPIC_API_KEY in Backend/.env.",
        )
    if isinstance(exc, anthropic.RateLimitError):
        return HTTPException(
            status_code=429,
            detail="Claude API rate limit reached. Please retry in a moment.",
        )
    if isinstance(exc, anthropic.APIConnectionError):
        return HTTPException(
            status_code=502,
            detail="Could not reach the Claude API (network error).",
        )
    if isinstance(exc, anthropic.APIStatusError):
        return HTTPException(
            status_code=502,
            detail=f"Claude API returned an error (HTTP {exc.status_code}).",
        )
    if isinstance(exc, AnalysisError):
        return HTTPException(status_code=502, detail=str(exc))
    return HTTPException(status_code=500, detail="Unexpected error while analyzing the input.")


@app.get("/health", response_model=HealthResponse, tags=["meta"])
def health() -> HealthResponse:
    """Confirm the server is running."""
    return HealthResponse(status="ok")


@app.post("/synthesize", response_model=SynthesizeResponse, tags=["analysis"])
def synthesize(request: SynthesizeRequest) -> SynthesizeResponse:
    """Find where two sides of a conversation agree and disagree, using Claude."""
    try:
        return synthesize_statements(request)
    except Exception as exc:  # noqa: BLE001 — mapped to a clean HTTP error below
        logger.exception("synthesize failed")
        raise _to_http_error(exc) from exc


@app.post("/factcheck", response_model=FactCheckResponse, tags=["analysis"])
def factcheck(request: FactCheckRequest) -> FactCheckResponse:
    """Assess each claim with Claude and return a verdict for each (one call per claim)."""
    try:
        return FactCheckResponse(results=factcheck_claims(request.claims))
    except Exception as exc:  # noqa: BLE001 — mapped to a clean HTTP error below
        logger.exception("factcheck failed")
        raise _to_http_error(exc) from exc
