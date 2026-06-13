"""
Tests for the Concord backend.

These use FastAPI's TestClient, which runs the app in-process (no real running
server required) and lets us make HTTP-style requests against it and inspect
the responses. Run them from the Backend/ folder with:

    pytest
"""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_returns_ok():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_synthesize_shape():
    payload = {
        "statements": [
            {"text": "Platforms must protect kids.", "speaker": "Advocates"},
            {"text": "Rules shouldn't block useful features.", "speaker": "Developers"},
        ]
    }
    resp = client.post("/synthesize", json=payload)
    assert resp.status_code == 200

    data = resp.json()
    # Exact set of top-level keys.
    assert set(data.keys()) == {"sideA", "sideB", "consensus", "disagreement"}

    # Each side has a string label and a list of string points.
    for side in ("sideA", "sideB"):
        assert isinstance(data[side]["label"], str)
        assert isinstance(data[side]["points"], list)
        assert all(isinstance(p, str) for p in data[side]["points"])

    # consensus is a list of strings.
    assert isinstance(data["consensus"], list)
    assert all(isinstance(c, str) for c in data["consensus"])

    # disagreement is a list of {sideA, sideB} pairs.
    assert isinstance(data["disagreement"], list)
    for pair in data["disagreement"]:
        assert set(pair.keys()) == {"sideA", "sideB"}
        assert isinstance(pair["sideA"], str)
        assert isinstance(pair["sideB"], str)


def test_factcheck_shape():
    payload = {"claims": ["Claim one.", "Claim two.", "Claim three."]}
    resp = client.post("/factcheck", json=payload)
    assert resp.status_code == 200

    data = resp.json()
    assert "results" in data
    results = data["results"]
    # One result per claim, in the same order.
    assert len(results) == len(payload["claims"])

    allowed_statuses = {"verified", "unverified", "disputed"}
    for result, original_claim in zip(results, payload["claims"]):
        assert result["claim"] == original_claim
        assert result["status"] in allowed_statuses
        # source is optional: either null or a string.
        assert result["source"] is None or isinstance(result["source"], str)


def test_synthesize_rejects_empty_statements():
    # statements has min_length=1, so an empty list is invalid input.
    # FastAPI/Pydantic should reject it with a 422 (Unprocessable Entity),
    # proving the request validation works.
    resp = client.post("/synthesize", json={"statements": []})
    assert resp.status_code == 422
