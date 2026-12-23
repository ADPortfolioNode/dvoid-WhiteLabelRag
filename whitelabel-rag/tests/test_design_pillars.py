"""Design pillars: industry agentic/structural patterns mapped to
Root/Dee/timeline (Deo 2026-12-22)."""
from app.services.design_pillars import (PILLARS, pillar_ids,
                                         pillars_for_action,
                                         pillars_payload, plain_summary)

REQUIRED = {"orchestrator-workers", "routing", "prompt-chaining",
            "parallelization", "evaluator-optimizer", "planning",
            "tool-use", "memory", "rag-grounding",
            "human-in-the-loop", "guardrails", "observability",
            "state-machine", "event-driven", "adapter", "facade",
            "strategy-chain", "command-memento", "composite",
            "circuit-breaker", "separation-of-concerns", "add-proof"}


def test_pillars_cover_standard_patterns_with_real_homes():
    assert REQUIRED <= set(pillar_ids())
    for p in PILLARS:
        assert p["family"] in ("agentic", "structural", "reliability", "ease")
        assert p["where"] and p["timeline"] and p["guardrail"]
    payload = pillars_payload()
    assert payload["count"] == len(PILLARS)  # dynamic, never hardcoded
    assert "brain" in payload["architecture"]
    assert "Orchestrator-Workers" in plain_summary()


def test_timeline_steps_tagged_with_pillars():
    assert "routing" in pillars_for_action("route to DeoShop concierge")
    assert "rag-grounding" in pillars_for_action("search internet: queens")
    assert "command-memento" in pillars_for_action("delete file x.md")
    assert "circuit-breaker" in pillars_for_action("hit a snag: boom")
    assert "observability" in pillars_for_action("anything")


def test_dee_answers_pillars_and_home_shows_them(client):
    r = client.get("/api/concierge/pillars")
    assert r.status_code == 200
    assert r.get_json()["count"] == len(PILLARS)
    r = client.post("/api/concierge/ask", json={"text": "pillars"})
    body = r.get_json()
    assert "Orchestrator-Workers" in body["reply"]
    assert body["always_infers"] is True and body["inference"]
    assert body["design_pillars"]["count"] == len(PILLARS)
    assert any("orchestrator-workers" in (s.get("pillars") or [])
               or "observability" in (s.get("pillars") or [])
               for s in body["steps"])
    home = client.get("/").get_data(as_text=True)
    assert "Design pillars" in home and "pillarsList" in home
    assert "Task timeline" in home and "Chat with Dee" in home
