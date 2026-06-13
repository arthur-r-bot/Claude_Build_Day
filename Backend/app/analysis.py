"""
The Claude-powered analysis layer.

All calls to the Anthropic Claude API live here, so the HTTP layer (main.py)
stays thin and this stays easy to test and mock.

How structured output works here:
  We call `client.messages.parse(output_format=<PydanticModel>)`. This tells
  Claude to return JSON matching the model's schema and the SDK validates the
  response back into a Python object (`message.parsed_output`). If Claude can't
  produce usable output (a refusal, or output cut off by the token limit),
  `parsed_output` is None and we raise AnalysisError — which main.py turns into
  a clean HTTP 502 instead of letting the server crash.
"""

import logging
from functools import lru_cache
from typing import List, Literal

import anthropic
from pydantic import BaseModel

from app import config  # noqa: F401  (importing loads .env and sets up logging)
from app.models import FactCheckResult, SynthesizeRequest, SynthesizeResponse
from app.prompts import FACTCHECK_SYSTEM, SYNTHESIZE_SYSTEM

logger = logging.getLogger("concord.analysis")

# Every call uses Opus 4.8 — the most capable Claude model.
MODEL = "claude-opus-4-8"


class AnalysisError(Exception):
    """Raised when Claude returns nothing usable (a refusal or truncated output)."""


@lru_cache(maxsize=1)
def get_client() -> anthropic.Anthropic:
    """Create the Anthropic client once and reuse it.

    The client reads the key from the ANTHROPIC_API_KEY environment variable
    automatically. We never read, pass, or print the key ourselves.
    """
    return anthropic.Anthropic()


def _log_usage(label: str, message) -> None:
    """Log token usage for one call so real cost is visible in the server log."""
    usage = message.usage
    logger.info(
        "%s call: input=%s output=%s tokens",
        label,
        usage.input_tokens,
        usage.output_tokens,
    )


def _structured_call(*, system: str, user_message: str, output_model, max_tokens: int, label: str):
    """Make a STREAMING, structured-output Claude call and return a validated model.

    Why streaming (not a single blocking request): with adaptive thinking a call
    can take long enough that a non-streaming connection is dropped mid-flight
    ("Server disconnected without sending a response"). Streaming keeps the
    connection alive and is Anthropic's recommended approach for any potentially
    long call. `output_format=<PydanticModel>` makes the SDK constrain Claude's
    JSON to the model's schema and validate it back into `message.parsed_output`.
    """
    with get_client().messages.stream(
        model=MODEL,
        max_tokens=max_tokens,
        thinking={"type": "adaptive"},
        system=system,
        messages=[{"role": "user", "content": user_message}],
        output_format=output_model,
    ) as stream:
        message = stream.get_final_message()

    _log_usage(label, message)

    result = message.parsed_output
    if result is None:
        raise AnalysisError(
            f"Claude returned no usable output (stop_reason={message.stop_reason})."
        )
    return result


# --- /synthesize ------------------------------------------------------------
def synthesize_statements(request: SynthesizeRequest) -> SynthesizeResponse:
    """One streaming Claude call: analyze the statements into a SynthesizeResponse."""
    transcript = "\n".join(
        f"- ({s.speaker or 'Unknown speaker'}) {s.text}" for s in request.statements
    )
    user_message = (
        "Analyze the following conversation and return the structured analysis.\n\n"
        f"Conversation:\n{transcript}"
    )
    return _structured_call(
        system=SYNTHESIZE_SYSTEM,
        user_message=user_message,
        output_model=SynthesizeResponse,
        max_tokens=8000,
        label="synthesize",
    )


# --- /factcheck -------------------------------------------------------------
class _ClaimVerdict(BaseModel):
    """Internal shape for one claim's verdict (not part of the public API).

    Intentionally only `status` — we do NOT ask Claude for a source URL. Without
    web access it can't confirm a URL is real, and we observed it inventing
    different URLs for the same claim. Sources will come from a future web-search
    step; until then the public FactCheckResult.source is always null.
    """

    status: Literal["verified", "unverified", "disputed"]


def factcheck_claim(claim: str) -> FactCheckResult:
    """One streaming Claude call for a single claim -> a FactCheckResult.

    `source` is forced to None for now: until a real web-search step is added we
    never surface a URL we can't verify. The status verdict is the real output.
    """
    verdict = _structured_call(
        system=FACTCHECK_SYSTEM,
        user_message=f"Claim to assess:\n{claim}",
        output_model=_ClaimVerdict,
        max_tokens=4000,
        label="factcheck",
    )
    return FactCheckResult(claim=claim, status=verdict.status, source=None)


def factcheck_claims(claims: List[str]) -> List[FactCheckResult]:
    """Assess each claim with its own Claude call (one call per claim)."""
    return [factcheck_claim(claim) for claim in claims]
