"""Denise dialogue flow (Deo 2026-12-27): dialogue must flow,
topically relevant. A data response must BE inferred — conclusion
in the reply from its evidence — not declared inferred by a
template. No new info -> no metadata. No regressive conversation:
no step/timeline/next-step wall after every turn, repeats do not
re-search."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from pathlib import Path
from app.services.root_admin import RootAdmin
from app.services.concierge_comms import ConciergeComms
from app.services.concierge_orchestrator import Orchestrator, conclusion_of

HTML = (Path(__file__).parent.parent /
        "app/templates/concierge.html").read_text()
DDG = ('<a class="result__a" href="https://example.com/fmr">'
       'Queens fair market rent guide</a>'
       '<a class="result__snippet" href="https://example.com/fmr">'
       'Queens fair market rent for a two bedroom is listed by HUD '
       'and updated every year for voucher payment standards.</a>')
DECLARED = ("I infer", "needed a cited search", "place back",
            "answered that directly", "carried forward",
            "Quantified:", "Google catch-all", "searched the internet")


def orch(tmp_path, monkeypatch, **kw):
    monkeypatch.setenv("ROOT_ADMIN_DATA", str(tmp_path / "data"))
    for k in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "GROQ_API_KEY",
              "GROQ_KEY", "OLLAMA_ENABLED"):
        monkeypatch.delenv(k, raising=False)
    proj = tmp_path / "Proj"; proj.mkdir(exist_ok=True)
    admin = RootAdmin(registry=[{"name": "Proj", "repo": "x/Proj",
                                 "path": str(proj), "main": "abc"}],
                      data_dir=str(tmp_path / "data"))
    kw.setdefault("fetcher",
                  lambda u: (_ for _ in ()).throw(OSError("off")))
    return Orchestrator(admin,
                        ConciergeComms(data_dir=str(tmp_path / "data")),
                        **kw)


def test_search_conclusion_is_in_reply_topical_not_declared(
        tmp_path, monkeypatch):
    o = orch(tmp_path, monkeypatch, fetcher=lambda u: DDG)
    t = o.ask("search queens fair market rent")
    assert t["new_info"] is True
    assert t["inference"] and t["inference"] in t["reply"]
    assert "fair market rent" in t["inference"].lower()
    for bad in DECLARED:
        assert bad not in t["reply"] and bad not in t["inference"], bad


def test_no_new_info_no_metadata(tmp_path, monkeypatch):
    o = orch(tmp_path, monkeypatch)
    for q in ("hi", "where am i", "what can you do?", "confirm",
              "park: call Dawn"):
        t = o.ask(q)
        assert t["reply"], q
        assert t["new_info"] is False, q
        assert t["inference"] == "" and t["always_infers"] is False, q
        assert t["next_step"] == "", q


def test_honest_none_no_metadata_wall(tmp_path, monkeypatch):
    o = orch(tmp_path, monkeypatch)  # fetcher off -> honest none
    t = o.ask("search zqxjkvb nonexistent topic")
    assert t["new_info"] is False
    assert t["inference"] == "" and t["next_step"] == ""
    for bad in DECLARED:
        assert bad not in t["reply"], bad


def test_repeat_same_question_no_research_no_metadata(
        tmp_path, monkeypatch):
    calls = []
    def fetch(u):
        calls.append(u); return DDG
    o = orch(tmp_path, monkeypatch, fetcher=fetch)
    t1 = o.ask("search queens fair market rent")
    n = len(calls)
    t2 = o.ask("search queens fair market rent")
    assert len(calls) == n  # repeat did not re-search
    assert t2["new_info"] is False and t2["inference"] == ""
    assert t2["next_step"] == ""
    assert "Same answer stands" in t2["reply"]
    assert conclusion_of("queens fair market rent", t1["reply"]) \
        in t2["reply"]


def test_topical_followup_carries_topic(tmp_path, monkeypatch):
    queries = []
    def fetch(u):
        queries.append(u); return DDG
    o = orch(tmp_path, monkeypatch, fetcher=fetch)
    o.ask("search queens fair market rent")
    queries.clear()
    t = o.ask("why?")
    # Ask-before-search (2026-12-27): follow-up carries the rent
    # topic into the ASK, zero internet until he says yes.
    assert queries == []
    assert t["awaiting_search"] is True
    assert "fair market rent" in t["reply"].lower()
    t = o.ask("yes")
    assert queries and any("fair" in q or "rent" in q
                           for q in queries), queries
    assert "fair market rent" in t["reply"].lower()


def test_multi_turn_dialogue_flows(tmp_path, monkeypatch):
    o = orch(tmp_path, monkeypatch, fetcher=lambda u: DDG)
    turns = [o.ask(q) for q in (
        "hi", "search queens fair market rent", "tell me more",
        "no thanks", "where am i", "thanks")]
    assert turns[0]["new_info"] is False
    assert turns[1]["new_info"] is True
    # tell-me-more asks first, carrying the topic (2026-12-27)
    assert turns[2]["awaiting_search"] is True
    assert "fair market rent" in turns[2]["reply"].lower()
    turns = turns[:3] + turns[4:]
    assert turns[3]["new_info"] is False
    assert turns[4]["new_info"] is False
    for t in turns:
        for bad in DECLARED:
            assert bad not in t["reply"], bad


def test_frontend_no_metadata_dump_in_thread():
    # Steps/timeline live in Timeline view, not added to thread.
    assert "tl.appendChild(b);add(s.plain" not in HTML
    assert "add(t.timeline.plain" not in HTML
    # Choice row gated on a real next step, no Where/Confirm wall.
    assert "if(!r||!r.next_step)return" in HTML
    assert "mk('Where am I?','where am i');mk('✓ Confirm'" not in HTML
