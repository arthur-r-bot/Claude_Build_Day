"""
Concord backend — FastAPI application.

Start the dev server from the Backend/ folder with:

    uvicorn app.main:app --reload --port 8000

Then open the interactive docs at http://127.0.0.1:8000/docs

Endpoints:
    GET  /health      — liveness check
    POST /synthesize  — find common ground across statements (placeholder data)
    POST /factcheck   — assess a list of claims          (placeholder data)

The /synthesize and /factcheck endpoints currently return hardcoded,
realistic-looking placeholder data. They will later call the Claude API.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.models import (
    Disagreement,
    FactCheckRequest,
    FactCheckResponse,
    FactCheckResult,
    HealthResponse,
    SidePoints,
    SynthesizeRequest,
    SynthesizeResponse,
)

app = FastAPI(
    title="Concord API",
    description=(
        "Backend for Concord — an objective tool for finding common ground in "
        "a conversation. Endpoints currently return placeholder data."
    ),
    version="0.1.0",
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


@app.get("/health", response_model=HealthResponse, tags=["meta"])
def health() -> HealthResponse:
    """Confirm the server is running."""
    return HealthResponse(status="ok")


@app.post("/synthesize", response_model=SynthesizeResponse, tags=["analysis"])
def synthesize(request: SynthesizeRequest) -> SynthesizeResponse:
    """
    Find where two sides of a conversation agree and disagree.

    PLACEHOLDER: returns hardcoded data for now. Later this will pass
    `request.statements` to the Claude API and return a real synthesis.
    """
    return SynthesizeResponse(
        sideA=SidePoints(
            label="Youth advocates",
            points=[
                "Platforms should default to the safest settings for minors.",
                "Independent audits of recommendation algorithms are necessary.",
            ],
        ),
        sideB=SidePoints(
            label="AI developers",
            points=[
                "Overly broad rules slow useful, age-appropriate features.",
                "Age verification carries real privacy trade-offs.",
            ],
        ),
        consensus=[
            "Children deserve a higher standard of protection online.",
            "Transparency about how systems use minors' data matters.",
        ],
        disagreement=[
            Disagreement(
                sideA="Safety features should be mandated by law.",
                sideB="Safety features should be encouraged but stay voluntary.",
            ),
            Disagreement(
                sideA="Strict age verification is worth the privacy cost.",
                sideB="Strict age verification creates new privacy risks.",
            ),
        ],
    )


@app.post("/factcheck", response_model=FactCheckResponse, tags=["analysis"])
def factcheck(request: FactCheckRequest) -> FactCheckResponse:
    """
    Assess each claim and return a verdict.

    PLACEHOLDER: returns hardcoded data for now. Later this will pass
    `request.claims` to the Claude API (likely with web search) to assess
    each claim for real.
    """
    # Cycle through sample verdicts/sources so the placeholder output looks varied.
    sample_statuses = ["verified", "unverified", "disputed"]
    sample_sources = ["https://www.congress.gov/", None, "https://oag.ca.gov/"]

    results = [
        FactCheckResult(
            claim=claim,
            status=sample_statuses[i % len(sample_statuses)],
            source=sample_sources[i % len(sample_sources)],
        )
        for i, claim in enumerate(request.claims)
    ]
    return FactCheckResponse(results=results)
