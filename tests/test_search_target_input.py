"""Deo 2026-12-25: root search target input — dedicated field/chip in
the composer; typed, tapped and voice run the same handler into the
inference-first cited search. No fixed/guessed topic."""
import os, sys
from pathlib import Path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app.services.root_admin import RootAdmin
from app.services.concierge_comms import ConciergeComms
from app.services.concierge_orchestrator import Orchestrator

HTML = (Path(__file__).parent.parent / "app/templates/concierge.html").read_text()
DDG = ('<a class="result__a" href="https://example.com/fmr">Queens fair market rent guide</a>'
       '<a class="result__snippet" href="https://example.com/fmr">Queens fair market rent for a two bedroom is listed by HUD.</a>')


def test_dedicated_target_field_in_composer():
    assert 'id="searchTargetRow"' in HTML and 'id="searchTarget"' in HTML
    assert 'id="searchChip"' in HTML and 'aria-controls="searchTargetRow"' in HTML
    assert 'aria-expanded="false"' in HTML
    # row sits with the composer, above the talk pill
    assert HTML.index('id="chips"') < HTML.index('id="searchTargetRow"') < HTML.index('id="composer"')


def test_no_fixed_or_guessed_search_topic():
    assert "search internet for PocketPro" not in HTML
    assert 'data-say="search' not in HTML
    assert "I will not guess a topic" in HTML  # empty target asks, never fakes


def test_typed_tap_voice_same_handler():
    assert HTML.count("sendSearchTarget") >= 4  # def + Go + Enter + voice
    assert "document.getElementById('searchTargetGo').onclick=()=>sendSearchTarget()" in HTML
    assert "if(!searchRow.hidden){sendSearchTarget(v)}" in HTML  # voice final
    assert "partials display, never send" in HTML  # voice partials still display-only
    # handler goes through the normal talk send (inference-first cited path)
    assert "talkEl.value='search '+target" in HTML


def test_target_search_inference_cited(tmp_path):
    proj = tmp_path / "Proj"; proj.mkdir()
    admin = RootAdmin(registry=[{"name": "Proj", "repo": "x/Proj",
                                 "path": str(proj), "main": "abc"}],
                      data_dir=str(tmp_path / "data"))
    o = Orchestrator(admin, ConciergeComms(data_dir=str(tmp_path / "data")),
                     llm=lambda t: ("unused", "groq"), fetcher=lambda u: DDG)
    for ask in ("search queens fair market rent",
                "search for queens fair market rent"):  # typed + spoken phrasing
        t = o.ask(ask)
        assert t["reply"].startswith("Here's what I found")
        assert "[1]" in t["reply"] and "https://example.com/fmr" in t["reply"]
        assert t["resource_search"]["query"] == "queens fair market rent"
