"""Denise status + ask-before-search (Deo 2026-12-27): Root
knows where it is; status comes from RAG/self operations first,
never internet-inferred. Internet only when Deo asks to find it
online or confirms Dee's conversational ask. Local miss = ask,
wait for his word — better conversational interface."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app.services.root_admin import RootAdmin
from app.services.concierge_comms import ConciergeComms
from app.services.concierge_orchestrator import (
    Orchestrator, intent_of, wants_internet)

DDG = ('<a class="result__a" href="https://example.com/fmr">'
       'Queens fair market rent guide</a>'
       '<a class="result__snippet" href="https://example.com/fmr">'
       'Queens fair market rent for a two bedroom is listed by HUD.</a>')


def orch(tmp_path, monkeypatch, **kw):
    monkeypatch.setenv("ROOT_ADMIN_DATA", str(tmp_path / "data"))
    for k in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "GROQ_API_KEY",
              "GROQ_KEY", "OLLAMA_ENABLED"):
        monkeypatch.delenv(k, raising=False)
    proj = tmp_path / "Proj"; proj.mkdir(exist_ok=True)
    admin = RootAdmin(registry=[{"name": "Proj", "repo": "x/Proj",
                                 "path": str(proj), "main": "abc"}],
                      data_dir=str(tmp_path / "data"))
    return Orchestrator(admin,
                        ConciergeComms(data_dir=str(tmp_path / "data")),
                        **kw)


def test_status_where_from_self_ops_zero_internet(tmp_path, monkeypatch):
    calls = []
    o = orch(tmp_path, monkeypatch,
             fetcher=lambda u: calls.append(u) or DDG,
             llm=lambda t: (None, None))
    for q in ("where are you?", "what's your status", "status",
              "are you running?", "how is Root doing?",
              "where is Dee?"):
        t = o.ask(q)
        assert intent_of(q) == "status", q
        assert "I AM PocketProRoot" in t["reply"], q
        assert "main chat thread" in t["reply"], q
        assert "instructions" in t["reply"].lower(), q
        assert "system files mapped" in t["reply"], q
        assert "searched" not in t["reply"].lower(), q
        assert t["new_info"] is False and t["inference"] == "", q
        assert t["next_step"] == "", q
    assert calls == []  # zero internet for status/where


def test_local_miss_asks_then_yes_searches(tmp_path, monkeypatch):
    calls = []
    o = orch(tmp_path, monkeypatch,
             fetcher=lambda u: calls.append(u) or DDG,
             llm=lambda t: ("I don't know that.", "groq"))
    t = o.ask("queens fair market rent")
    assert calls == []  # waited for his word
    assert t["awaiting_search"] is True
    assert "Want me to find" in t["reply"]
    assert "on the internet" in t["reply"]
    assert t["new_info"] is False and t["inference"] == ""
    assert "confirm to search the internet" in t["next_step"]
    t2 = o.ask("yes")
    assert calls and t2["reply"].startswith("Here's what I found")
    assert "[1]" in t2["reply"]


def test_no_declines_and_move_on_kills_pending(tmp_path, monkeypatch):
    calls = []
    o = orch(tmp_path, monkeypatch,
             fetcher=lambda u: calls.append(u) or DDG,
             llm=lambda t: (None, None))
    o.ask("queens fair market rent")
    t = o.ask("no thanks")
    assert "no search" in t["reply"] and calls == []
    assert t["new_info"] is False and t["next_step"] == ""
    o.ask("queens fair market rent")
    o.ask("where are you?")  # moved on: pending dies
    t = o.ask("yes")
    assert calls == [] and "Nothing is waiting" in t["reply"]


def test_explicit_find_online_searches_immediately(tmp_path, monkeypatch):
    o = orch(tmp_path, monkeypatch, fetcher=lambda u: DDG,
             llm=lambda t: (None, None))
    for q in ("search queens fair market rent",
              "find queens fair market rent on the internet",
              "look up queens fair market rent online"):
        assert wants_internet(q), q
        t = o.ask(q)
        assert t["reply"].startswith("Here's what I found"), q
    assert not wants_internet("queens fair market rent")
    assert not wants_internet("why?")


def test_rag_first_settles_locally(tmp_path, monkeypatch):
    calls = []
    rag = lambda q: {"rag_response": {
        "text": "Queens two-bedroom FMR is in your HUD sheet.",
        "sources": ["hud-sheet.pdf"], "workflow": "basic"}}
    o = orch(tmp_path, monkeypatch, rag=rag,
             fetcher=lambda u: calls.append(u) or DDG,
             llm=lambda t: (None, None))
    t = o.ask("queens fair market rent")
    assert "hud-sheet.pdf" in t["reply"] and calls == []
    assert t["provider"] == "rag"


def test_followup_asks_carrying_topic(tmp_path, monkeypatch):
    calls = []
    o = orch(tmp_path, monkeypatch,
             fetcher=lambda u: calls.append(u) or DDG,
             llm=lambda t: ("Paris.", "groq"))
    o.ask("search queens fair market rent")
    calls.clear()
    t = o.ask("why?")
    assert calls == [] and t["awaiting_search"] is True
    assert "fair market rent" in t["reply"].lower()
    t2 = o.ask("confirm")
    assert calls and "fair market rent" in t2["reply"].lower()
