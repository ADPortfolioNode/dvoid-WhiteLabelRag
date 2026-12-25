"""Denise no-key flags (2026-12-25): boot free-first, capital of
France answered cited no-key, report next_step/attribution, where
useful with parked/topic, capabilities registered honesty, no
deprecated google.generativeai SDK."""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.services.dee_os import boil_down
from app.services.focus import park, where_am_i
from app.services.resource_search import render, resource_search
from app.services.root_admin import RootAdmin
from app.services.concierge_comms import ConciergeComms
from app.services.concierge_orchestrator import Orchestrator

ROOT = os.path.join(os.path.dirname(__file__), "..")

WIKI = json.dumps({"query": {"search": [
    {"title": "Paris", "snippet": "Paris is the capital and most "
     "populous city of France."},
    {"title": "France", "snippet": "France, officially the French "
     "Republic, is a country in Western Europe. Its capital is Paris."}]}})

def _fetcher(url):
    return WIKI if "wikipedia" in url else ""

def orch(tmp_path, **kw):
    proj = tmp_path / "Proj"; proj.mkdir(exist_ok=True)
    admin = RootAdmin(registry=[{"name": "Proj", "repo": "x/Proj",
                                 "path": str(proj), "main": "abc"}],
                      data_dir=str(tmp_path / "data"))
    return Orchestrator(admin, ConciergeComms(
        data_dir=str(tmp_path / "data")), **kw)

def test_boot_warning_free_first():
    src = open(os.path.join(ROOT, "app/config.py")).read()
    line = next(l for l in src.splitlines() if "No LLM configured" in l)
    assert line.index("OLLAMA_ENABLED") < line.index("GROQ_API_KEY") \
        < line.index("GEMINI_API_KEY")
    assert "free" in line and "paid-capable fallback" in line

def test_no_deprecated_generativeai_sdk():
    for rel in ("app/services/llm_factory.py", "app/services/chain_llm.py",
                "requirements.txt"):
        src = open(os.path.join(ROOT, rel)).read()
        assert "import google.generativeai" not in src
        assert "google-generativeai>=" not in src
    assert "google-genai" in open(os.path.join(ROOT, "requirements.txt")).read()
    # Lazy import: importing the factory no-key must not need the SDK.
    import app.services.llm_factory  # noqa: F401

def test_capital_of_france_answered_cited_no_key():
    r = resource_search("what is the capital of France?",
                        fetcher=_fetcher, env={})
    assert not r["honest_none"]
    assert "Paris" in r["summary"] and "[1]" in r["summary"]
    wiki = next(c for c in r["sources_checked"] if c["key"] == "wikipedia")
    assert wiki["status"] == "searched" and wiki["found"] == 2
    assert "Paris" in render(r)

def test_report_from_attribution_and_specific_next(tmp_path):
    boiled = boil_down([{"from": "Merge agent", "text": "PR merged."},
                        {"from": "QA agent", "text": "PR merged. Tests green."}])
    assert boiled["internal"]["sources"] == ["Merge agent", "QA agent"]
    o = orch(tmp_path)
    t = o.report_to_dee([{"from": "Merge agent", "text": "PR merged."},
                         {"from": "QA agent", "text": "PR merged. Tests green."}])
    assert t["next_step"] != "tell me the follow-up"
    assert "one answer" in t["next_step"]
    assert t["dee_os"]["sources"] == ["Merge agent", "QA agent"]
    assert "Merge agent" not in t["reply"]

def test_where_useful_with_parked_and_topic(tmp_path, monkeypatch):
    monkeypatch.setenv("ROOT_ADMIN_DATA", str(tmp_path / "focus"))
    park("call CubeSmart tomorrow")
    reply = where_am_i(last_topic="queens fair market rent in Brooklyn")
    assert "Nothing is half-finished" not in reply
    assert "Last topic: queens fair market rent in Brooklyn" in reply
    assert "call CubeSmart tomorrow" in reply
    assert "Next, just this: say continue" in reply
    assert "tell me one goal" not in reply

def test_capabilities_says_none_registered(tmp_path):
    o = orch(tmp_path, llm=lambda text: (None, None))
    t = o.ask("what can you do, and which apps can you reach?")
    assert "no PocketPro app is registered" in t["reply"]
    assert "DeoShop" in t["reply"]  # routes still named


def test_wikipedia_noise_never_answers_fmr():
    noise = json.dumps({"query": {"search": [
        {"title": "Queens", "snippet": "The New York World's Fair was "
         "in Queens."}]}})
    r = resource_search("queens fair market rent",
                        fetcher=lambda url: noise if "wikipedia" in url else "",
                        env={})
    assert r["honest_none"] and "World" not in r["summary"]
