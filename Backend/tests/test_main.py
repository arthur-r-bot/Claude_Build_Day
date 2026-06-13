"""
Tests for the Concord backend.

These run the app in-process via FastAPI's TestClient. Crucially, they MOCK the
Claude calls (via pytest's `monkeypatch`) so the suite stays fast, free, and
offline — it never hits the paid API. The tests verify the HTTP wiring and the
exact JSON shapes; the real Claude integration is exercised by hand (see the
README / the live demo).

Run from the Backend/ folder:  pytest
"""

from fastapi.testclient import TestClient

import app.main as main
from app.analysis import AnalysisError
from app.models import (
    Disagreement,
    FactCheckResult,
    SidePoints,
    SynthesizeResponse,
)

client = TestClient(main.app)


def test_health_returns_ok():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_synthesize_shape(monkeypatch):
    # Replace the real Claude call with canned data so the test is offline.
    def fake_synthesize(request):
        return SynthesizeResponse(
            sideA=SidePoints(label="Side A", points=["a1", "a2"]),
            sideB=SidePoints(label="Side B", points=["b1"]),
            consensus=["c1"],
            disagreement=[Disagreement(sideA="x", sideB="y")],
        )

    monkeypatch.setattr(main, "synthesize_statements", fake_synthesize)

    payload = {
        "statements": [
            {"text": "Kids need protection online.", "speaker": "A"},
            {"text": "Broad rules slow innovation.", "speaker": "B"},
        ]
    }
    resp = client.post("/synthesize", json=payload)
    assert resp.status_code == 200

    data = resp.json()
    assert set(data.keys()) == {"sideA", "sideB", "consensus", "disagreement"}
    for side in ("sideA", "sideB"):
        assert isinstance(data[side]["label"], str)
        assert isinstance(data[side]["points"], list)
        assert all(isinstance(p, str) for p in data[side]["points"])
    assert isinstance(data["consensus"], list)
    assert all(isinstance(c, str) for c in data["consensus"])
    assert isinstance(data["disagreement"], list)
    for pair in data["disagreement"]:
        assert set(pair.keys()) == {"sideA", "sideB"}
        assert isinstance(pair["sideA"], str)
        assert isinstance(pair["sideB"], str)


def test_factcheck_shape(monkeypatch):
    def fake_factcheck(claims):
        statuses = ["verified", "unverified", "disputed"]
        return [
            FactCheckResult(
                claim=c,
                status=statuses[i % 3],
                source="https://example.org" if i % 2 == 0 else None,
            )
            for i, c in enumerate(claims)
        ]

    monkeypatch.setattr(main, "factcheck_claims", fake_factcheck)

    payload = {"claims": ["Claim one.", "Claim two.", "Claim three."]}
    resp = client.post("/factcheck", json=payload)
    assert resp.status_code == 200

    data = resp.json()
    results = data["results"]
    assert len(results) == len(payload["claims"])

    allowed_statuses = {"verified", "unverified", "disputed"}
    for result, original_claim in zip(results, payload["claims"]):
        assert result["claim"] == original_claim
        assert result["status"] in allowed_statuses
        assert result["source"] is None or isinstance(result["source"], str)


def test_synthesize_rejects_empty_statements():
    # Request validation runs before the endpoint body, so no Claude call happens.
    resp = client.post("/synthesize", json={"statements": []})
    assert resp.status_code == 422


def test_factcheck_source_always_null(monkeypatch):
    # Until a real web-search step is added, /factcheck must never surface a
    # source URL. We mock the Claude call and assert factcheck_claim nulls source.
    import app.analysis as analysis
    from app.analysis import _ClaimVerdict

    monkeypatch.setattr(
        analysis, "_structured_call", lambda **kwargs: _ClaimVerdict(status="verified")
    )
    result = analysis.factcheck_claim("Some claim.")
    assert result.status == "verified"
    assert result.source is None


def test_synthesize_returns_502_on_analysis_error(monkeypatch):
    # If the analysis layer fails (e.g. Claude returns unparseable output),
    # the endpoint should respond with a clean 502 rather than crash.
    def boom(request):
        raise AnalysisError("Claude returned no usable analysis.")

    monkeypatch.setattr(main, "synthesize_statements", boom)

    resp = client.post("/synthesize", json={"statements": [{"text": "hi"}]})
    assert resp.status_code == 502
