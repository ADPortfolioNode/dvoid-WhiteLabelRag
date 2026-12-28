"""Explicit-ask internet (Deo 2026-12-27, supersedes 12-25
auto-search): local/RAG first, local miss -> Dee ASKS, waits for
his word; asked/confirmed -> fluid cited search, never an
"I don't know" opening."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app.services.resource_search import OPENING_LINE, render, resource_search
from app.services.root_admin import RootAdmin
from app.services.concierge_comms import ConciergeComms
from app.services.concierge_orchestrator import Orchestrator

DDG = ('<a class="result__a" href="https://example.com/fmr">Queens fair market rent guide</a>'
       '<a class="result__snippet" href="https://example.com/fmr">Queens fair market rent for a two bedroom is listed by HUD.</a>')


def orch(tmp_path, **kw):
    proj = tmp_path / "Proj"; proj.mkdir(exist_ok=True)
    admin = RootAdmin(registry=[{"name": "Proj", "repo": "x/Proj",
                                 "path": str(proj), "main": "abc"}],
                      data_dir=str(tmp_path / "data"))
    return Orchestrator(admin, ConciergeComms(data_dir=str(tmp_path / "data")), **kw)


def test_opening_is_fluid_never_i_dont_know():
    assert not OPENING_LINE.startswith("I infer")
    text = render(resource_search("queens fair market rent",
                                  fetcher=lambda u: DDG, env={}))
    assert text.startswith("Here's what I found")
    assert "i don't know" not in text.lower()
    assert "I infer" not in text and "Quantified:" not in text
    assert "[1]" in text and "https://example.com/fmr" in text


def test_honest_none_still_fluid():
    text = render(resource_search("zzqx wobble", fetcher=lambda u: "", env={}))
    assert text.startswith("I looked, Deo")
    assert "do not settle this yet" in text
    assert "i don't know" not in text.lower()


def test_explicit_search_asked_goes_internet_cited(tmp_path):
    o = orch(tmp_path, llm=lambda t: ("unused", "groq"), fetcher=lambda u: DDG)
    t = o.ask("search queens fair market rent")
    assert t["reply"].startswith("Here's what I found")
    assert "You asked me to find it on the internet" in t["search_why"]
    assert "[1]" in t["reply"]
    assert t["resource_search"]["quantified"]["results_relevant"] == 1


def test_llm_unknown_asks_then_yes_searches_fluid(tmp_path):
    calls = []
    o = orch(tmp_path, llm=lambda t: ("I don't know that.", "groq"),
             fetcher=lambda u: calls.append(u) or DDG)
    t = o.ask("queens fair market rent")
    assert calls == [] and t["awaiting_search"] is True
    assert "Want me to find" in t["reply"]
    assert "don't settle" in t["reply"]
    t = o.ask("yes")
    assert t["reply"].startswith("Here's what I found")
    assert "You said yes" in t["search_why"]
