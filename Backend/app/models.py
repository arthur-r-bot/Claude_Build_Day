"""
Pydantic models for the Concord backend.

Every request and response body is defined here as a Pydantic model. These
models ARE the contract between this backend and the frontend: they

  * document the exact JSON shapes (visible in the /docs page),
  * validate incoming requests automatically (bad input -> a clear 422 error),
  * and shape outgoing responses.

Naming note: JSON keys are camelCase (e.g. "sideA") because the frontend is
JavaScript, where camelCase is conventional. Pydantic serializes a field named
`sideA` to the JSON key "sideA" exactly as written, so we just name the fields
that way directly.
"""

from typing import List, Literal, Optional

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# GET /health
# ---------------------------------------------------------------------------
class HealthResponse(BaseModel):
    """Returned by GET /health to confirm the server is alive."""

    status: str = Field(default="ok", examples=["ok"])


# ---------------------------------------------------------------------------
# POST /synthesize  — find common ground across a set of statements
# ---------------------------------------------------------------------------
class Statement(BaseModel):
    """A single thing someone said in the conversation."""

    text: str = Field(
        ...,
        description="The statement itself.",
        examples=["We must prioritize child safety online."],
    )
    speaker: Optional[str] = Field(
        default=None,
        description="Optional label for who said it (a name or which side).",
        examples=["Youth advocates"],
    )


class SynthesizeRequest(BaseModel):
    """Request body for POST /synthesize."""

    statements: List[Statement] = Field(
        ...,
        description="The conversation, as a list of statements to analyze.",
        min_length=1,
    )


class SidePoints(BaseModel):
    """One side of the debate and the main points attributed to it."""

    label: str = Field(..., description="Human-readable name for this side.")
    points: List[str] = Field(..., description="This side's main points.")


class Disagreement(BaseModel):
    """A point of conflict: what each side claims, in opposition."""

    sideA: str = Field(..., description="Side A's position on this point.")
    sideB: str = Field(..., description="Side B's opposing position.")


class SynthesizeResponse(BaseModel):
    """
    Response body for POST /synthesize.

      sideA / sideB : each side and its main points
      consensus     : points where the two sides actually agree / overlap
      disagreement  : paired points where the two sides directly conflict
    """

    sideA: SidePoints
    sideB: SidePoints
    consensus: List[str] = Field(..., description="Where the two sides overlap.")
    disagreement: List[Disagreement] = Field(
        ..., description="Where the two sides directly conflict, paired."
    )


# ---------------------------------------------------------------------------
# POST /factcheck — assess a list of claims
# ---------------------------------------------------------------------------
# A Literal restricts the value to exactly these strings. Anything else in a
# response is a bug we'll catch; in a request it's rejected with a 422.
FactCheckStatus = Literal["verified", "unverified", "disputed"]


class FactCheckRequest(BaseModel):
    """Request body for POST /factcheck."""

    claims: List[str] = Field(
        ...,
        description="The factual claims to check.",
        min_length=1,
        examples=[["The earth orbits the sun.", "Coffee cures cancer."]],
    )


class FactCheckResult(BaseModel):
    """The verdict on a single claim."""

    claim: str = Field(..., description="The claim that was checked (echoed back).")
    status: FactCheckStatus = Field(
        ..., description='One of: "verified", "unverified", "disputed".'
    )
    source: Optional[str] = Field(
        default=None,
        description="Optional URL backing up the verdict; null if none.",
        examples=["https://www.congress.gov/"],
    )


class FactCheckResponse(BaseModel):
    """Response body for POST /factcheck."""

    results: List[FactCheckResult] = Field(
        ...,
        description="One result per claim, in the same order as the request.",
    )
