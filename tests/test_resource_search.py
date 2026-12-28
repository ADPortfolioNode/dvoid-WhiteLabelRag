import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app.services.resource_search import (
    OPENING_LINE, google_search_url, looks_like_unknown,
    matching_sources, relevance, render, resource_search)
from app.services.root_admin import RootAdmin
from app.services.concierge_comms import ConciergeComms
from app.services.concierge_orchestrator import Orchestrator, ROOT_CAPABILITIES

DDG = (
    '<a class="result__a" href="https://example.com/fmr">Queens fair market rent guide</a>'
    '<a class="result__snippet" href="https://example.com/fmr">Queens fair market rent for a two bedroom is listed by HUD.</a>'
    '<a class="result__a" href="https://example.com/cats">Cute cats compilation</a>'
    '<a class="result__snippet" href="https://example.com/cats">Cats being cats.</a>')

def orch(tmp_path, **kw):
    proj = tmp_path / "Proj"; proj.mkdir(exist_ok=True)
    admin = RootAdmin(registry=[{"name": "Proj", "repo": "x/Proj",
                                 "path": str(proj), "main": "abc"}],
                      data_dir=str(tmp_path / "data"))
    return Orchestrator(admin, ConciergeComms(data_dir=str(tmp_path / "data")), **kw)

def test_opening_line_and_google_catchall_never_faked():
    r = resource_search("queens fair market rent", fetcher=lambda url: DDG, env={})
    text = render(r)
    assert text.startswith("Here's what I found")
    assert google_search_url("queens fair market rent") not in text
    assert r["google_url"] == google_search_url("queens fair market rent")
    google = next(c for c in r["sources_checked"] if c["key"] == "google")
    assert google["status"] == "open-by-hand" and google["found"] == 0

def test_quantified_relevance_cited_summary():
    r = resource_search("queens fair market rent", fetcher=lambda url: DDG, env={})
    q = r["quantified"]
    assert q["results_found"] >= 2 and q["results_relevant"] == 1
    assert q["accuracy_percent"] == round(100 * 1 / q["results_found"])
    assert q["citation_coverage_percent"] == 100
    assert "[1]" in r["summary"] and "cats" not in r["summary"].lower()
    assert r["citations"][0]["url"] == "https://example.com/fmr"
    assert r["checklist_percent"] == 100 and r["checklist_complete"]
    assert all(c["evidence"] for c in r["checklist"])

def test_free_re_apis_matched_and_needs_key_honest():
    keys = {s["key"] for s in matching_sources(
        "hud fair market rent, rentcast estimate, census demographics, "
        "nyc acris deed, pluto lot, tax lien, government auction surplus")}
    assert {"google", "duckduckgo", "cellect-fmr", "rentcast", "hud",
            "census", "nyc-acris", "nyc-pluto", "nyc-tax-lien",
            "govauctions"} <= keys
    r = resource_search("rentcast rent estimate", fetcher=lambda url: DDG, env={})
    rc = next(c for c in r["sources_checked"] if c["key"] == "rentcast")
    assert rc["status"] == "needs-key" and "RENTCAST_API_KEY" in rc["detail"]
    assert "50" in rc["detail"] and "needs-key" not in render(r)

def test_honest_none_no_accuracy_claimed():
    r = resource_search("zzqx wobble", fetcher=lambda url: "", env={})
    assert r["honest_none"] and r["summary"] == ""
    assert r["quantified"]["accuracy_percent"] is None
    assert "nothing relevant" in render(r)
    assert r["checklist_percent"] == 100  # actions done, none said plainly

def test_unavailable_source_plain():
    def boom(url):
        raise OSError("blocked")
    r = resource_search("anything at all", fetcher=boom, env={})
    ddg = next(c for c in r["sources_checked"] if c["key"] == "duckduckgo")
    assert ddg["status"] == "unavailable" and "Nothing was guessed" in ddg["detail"]

def test_relevance_and_unknown_detection():
    assert relevance("fair market rent", "fair market rent guide")["score"] == 1.0
    assert relevance("fair market rent", "cats")["hits"] == 0
    assert looks_like_unknown("I don't know the answer to that.")
    assert looks_like_unknown("I'm not sure about that one.")
    assert not looks_like_unknown("Queens FMR is published by HUD.")

def test_dee_no_llm_asks_then_yes_searches(tmp_path):
    calls = []
    o = orch(tmp_path, llm=lambda text: (None, None),
             fetcher=lambda url: calls.append(url) or DDG)
    t = o.ask("queens fair market rent")
    assert calls == [] and "Want me to find" in t["reply"]
    assert "no LLM answered" in t["reply"]
    t = o.ask("yes")
    assert t["reply"].startswith("Here's what I found")
    assert "You said yes" in t["search_why"]
    assert t["resource_search"]["quantified"]["results_relevant"] == 1
    assert "resource.search" in ROOT_CAPABILITIES

def test_dee_llm_unknown_asks_before_search(tmp_path):
    calls = []
    o = orch(tmp_path, llm=lambda text: ("I don't know that.", "groq"),
             fetcher=lambda url: calls.append(url) or DDG)
    t = o.ask("queens fair market rent")
    assert calls == [] and t["awaiting_search"] is True
    t = o.ask("confirm")
    assert t["reply"].startswith("Here's what I found")
    assert "You said yes" in t["search_why"]
    assert not t["reply"].lower().startswith("i don't know")
    assert "[1]" in t["reply"]

def test_clone_checklist_metadata_populated_100_on_finish(tmp_path):
    o = orch(tmp_path, llm=lambda text: ("Hello from the chain", "groq"))
    t = o.ask("what is the capital of France?")
    assert t["steps"] and all(s.get("checklist") for s in t["steps"])
    assert all(s["checklist_instruction"] for s in t["steps"])
    assert all(s["checklist_percent"] == 100 for s in t["steps"])
    html = open(os.path.join(os.path.dirname(__file__), "..",
                             "app", "templates", "concierge.html")).read()
    assert "Clone checklist" in html and "checklist_percent" in html
