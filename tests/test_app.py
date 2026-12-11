"""Run with:  python -m pytest -q   (from the career-guidance folder)"""
import json
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app as pathfinder  # noqa: E402
from careers import match_careers  # noqa: E402

client = TestClient(pathfinder.app)

PROFILE = {
    "name": "Asha",
    "education": "B.Tech AI & ML, 3rd year",
    "interests": "machine learning, python, building apps",
    "strengths": "problem solving, maths",
    "goals": "get an AI internship",
    "time_available": "7–12 hours per week",
}


@pytest.fixture(autouse=True)
def no_cloud(monkeypatch):
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)


def test_matching_is_relevant():
    matches = match_careers(PROFILE["interests"], PROFILE["strengths"], PROFILE["goals"], PROFILE["education"])
    assert matches[0]["id"] == "ai_ml"
    assert all(50 <= m["score"] <= 96 for m in matches)
    assert matches[0]["score"] >= matches[1]["score"]


def test_offline_mode_always_works():
    response = client.post("/api/guide", json={**PROFILE, "mode": "offline"})
    assert response.status_code == 200
    body = response.json()
    assert body["source"] == "offline"
    assert 3 <= len(body["best_fit_roles"]) <= 4
    assert body["career_matches"][0]["resources"]


def test_hindi_offline_plan():
    body = client.post("/api/guide", json={**PROFILE, "mode": "offline", "language": "hi"}).json()
    assert any("ऀ" <= ch <= "ॿ" for ch in body["headline"])


def test_falls_back_when_ollama_down(monkeypatch):
    def down(*_args, **_kwargs):
        raise pathfinder.ProviderError("Ollama is not running.")
    monkeypatch.setattr(pathfinder, "call_ollama", down)
    body = client.post("/api/guide", json={**PROFILE, "mode": "fast"}).json()
    assert body["source"] == "offline"
    assert "Ollama is not running" in body["notice"]


def test_repairs_messy_model_output(monkeypatch):
    messy = "Sure! Here is your plan:\n```json\n" + json.dumps({
        "headline": "Asha, AI is a great fit",
        "profile_summary": "You enjoy ML.",
        "best_fit_roles": ["ML Intern", "Data Analyst", "AI Developer", "Researcher", "Extra Role"],
        "first_30_days": "Learn pandas; Build a model",
        "skills_to_build": ["Python"],
    }) + "\n```"
    monkeypatch.setattr(pathfinder, "call_ollama", lambda *a, **k: messy)
    body = client.post("/api/guide", json={**PROFILE, "mode": "fast"}).json()
    assert body["source"] == "local"
    assert body["headline"] == "Asha, AI is a great fit"
    assert len(body["best_fit_roles"]) == 4
    assert len(body["first_30_days"]) >= 3
    assert len(body["skills_to_build"]) >= 3
    assert body["next_step"]


def test_validation_rejects_blank_fields():
    response = client.post("/api/guide", json={**PROFILE, "name": "   "})
    assert response.status_code == 422


def test_health_and_careers():
    assert client.get("/health").json()["offline_engine"] is True
    careers = client.get("/api/careers").json()
    assert len(careers) >= 10


def test_hosted_mode_skips_local_models(monkeypatch):
    monkeypatch.setattr(pathfinder, "HOSTED", True)
    monkeypatch.setenv("DEEPSEEK_API_KEY", "test")
    assert pathfinder.provider_chain("fast") == ["deepseek", "offline"]
    monkeypatch.delenv("DEEPSEEK_API_KEY")
    assert pathfinder.provider_chain("thoughtful") == ["offline"]


def test_cloud_rate_limit(monkeypatch):
    monkeypatch.setattr(pathfinder, "CLOUD_LIMIT_PER_HOUR", 2)
    pathfinder._cloud_usage.clear()
    assert pathfinder.cloud_allowed("1.2.3.4") and pathfinder.cloud_allowed("1.2.3.4")
    assert not pathfinder.cloud_allowed("1.2.3.4")
    assert pathfinder.cloud_allowed("5.6.7.8")
