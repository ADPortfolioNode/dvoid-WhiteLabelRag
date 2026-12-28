"""Denise LLM conversation flags (2026-12-25): search turns carry
provider+llm_trace (chip/status agree), no-key knowledge answers
clean cited evidence, inference specific to the turn, search reply
boiled down for reading."""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.services.chain_llm import ChainLLM
from app.services.resource_search import render, resource_search
from app.services.root_admin import RootAdmin
from app.services.concierge_comms import ConciergeComms
from app.services.concierge_orchestrator import Orchestrator

ROOT = os.path.join(os.path.dirname(__file__), "..")

WIKI_EXTRACTS = json.dumps({"query": {"pages": {
    "1": {"index": 1, "title": "Photosynthesis",
          "fullurl": "https://en.wikipedia.org/wiki/Photosynthesis",
          "extract": "Photosynthesis is a biological process used by "
                     "plants to convert light energy into chemical "
                     "energy. It produces oxygen as a byproduct."},
    "2": {"index": 2, "title": "Paris",
          "fullurl": "https://en.wikipedia.org/wiki/Paris",
          "extract": "Paris is the capital and most populous city of "
                     "France."}}}})

def orch(tmp_path, **kw):
    proj = tmp_path / "Proj"; proj.mkdir(exist_ok=True)
    admin = RootAdmin(registry=[{"name": "Proj", "repo": "x/Proj",
                                 "path": str(proj), "main": "abc"}],
                      data_dir=str(tmp_path / "data"))
    return Orchestrator(admin, ConciergeComms(
        data_dir=str(tmp_path / "data")), **kw)

def _wiki(url):
    return WIKI_EXTRACTS if "wikipedia" in url else ""

def test_photosynthesis_instruction_phrasing_answered():
    r = resource_search("explain photosynthesis in one sentence",
                        fetcher=_wiki, env={})
    assert not r["honest_none"]
    assert "Photosynthesis is a biological process" in r["summary"]
    assert "[1]" in r["summary"]

def test_paris_clean_evidence_not_junk_snippet():
    junk = json.dumps({"query": {"search": [
        {"title": "Closed-ended question",
         "snippet": "capital of France? \"Paris\" is the answer and "
                    "the snippet keeps going mid-quote \"unfinished"}]}})
    r = resource_search("what is the capital of France?",
                        fetcher=lambda u: junk if "wikipedia" in u else "",
                        env={})
    # Whole sentences only: no dangling open quote in the summary.
    assert r["summary"].count('"') % 2 == 0
    assert "unfinished" not in r["summary"]

def test_search_reply_boiled_down():
    r = resource_search("queens fair market rent",
                        fetcher=lambda u: "", env={})
    text = render(r)
    assert "Checklist:" not in text
    assert "Quantified:" not in text and "Google catch-all" not in text
    assert r["google_url"]  # metadata, not conversation
    assert len(text.splitlines()) <= 5
    # Full data still in the dict for API consumers.
    assert r["checklist"] and r["quantified"]["sources_checked"]

def test_explicit_search_carries_trace(tmp_path):
    o = orch(tmp_path, fetcher=lambda u: "")
    t = o.ask("search queens fair market rent")
    assert t["provider"] is None
    assert t["llm_trace"] and "not attempted" in t["llm_trace"][0]["outcome"]
    # Empty fetcher = honest none: no new info, no metadata.
    assert t["new_info"] is False and t["inference"] == ""

def test_llm_unknown_search_keeps_provider_and_trace(tmp_path, monkeypatch):
    ChainLLM.last_trace = [
        {"provider": "ollama", "outcome": "not configured"},
        {"provider": "groq", "outcome": "answered"},
        {"provider": "gemini", "outcome": "not needed"}]
    o = orch(tmp_path, fetcher=_wiki,
             llm=lambda text: ("I don't know that.", "groq"))
    t = o.ask("explain photosynthesis in one sentence")
    # Ask-before-search: provider/trace ride the ask turn itself.
    assert t["awaiting_search"] is True
    assert t["provider"] == "groq"
    assert [x["outcome"] for x in t["llm_trace"]] == [
        "not configured", "answered", "not needed"]
    assert not t["reply"].lower().startswith("i don't know")

def test_no_llm_search_carries_chain_trace_slim_why(tmp_path):
    ChainLLM.last_trace = [
        {"provider": n, "outcome": "not configured"}
        for n in ("ollama", "groq", "gemini")]
    o = orch(tmp_path, fetcher=lambda u: "",
             llm=lambda text: (None, None))
    t = o.ask("what is the capital of France?")
    assert t["provider"] is None
    assert len(t["llm_trace"]) == 3
    assert t["awaiting_search"] is True
    assert "no LLM answered" in t["reply"]
    assert "products/flip" not in t["reply"]  # no route-list wall
    assert "Checklist:" not in t["reply"]

def test_llm_answer_inference_specific(tmp_path):
    ChainLLM.last_trace = [{"provider": "groq", "outcome": "answered"}]
    o = orch(tmp_path, llm=lambda text: ("Paris.", "groq"))
    t = o.ask("what is the capital of France?")
    assert t["provider"] == "groq" and t["llm_trace"]
    # Conclusion is the answer itself, in the reply — provider
    # is trace metadata, not declared inference.
    assert t["inference"] == "Paris." and t["inference"] in t["reply"]
    assert "groq" not in t["inference"]

def test_chip_renders_on_trace_without_provider():
    js = open(os.path.join(ROOT, "app/static/js/dee-chat-shell.js")).read()
    assert "data.provider || (data.llm_trace||[]).length" in js
    assert "'llm trace'" in js
