"""Denise fluid conversation (Deo 2026-12-26): the sample was
'List my files' -> internet search, Epstein files, inference
boilerplate, sources/quantified/Google dump, 'Dee added function:
Basic RAG'. Not fluid. Now: her own house answered here, natural
magazine Dee, metadata stays out of the conversation."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from pathlib import Path
from app.services import dee_self
from app.services.root_admin import RootAdmin
from app.services.concierge_comms import ConciergeComms
from app.services.concierge_orchestrator import Orchestrator, intent_of

HTML = (Path(__file__).parent.parent /
        "app/templates/concierge.html").read_text()
INDEX = (Path(__file__).parent.parent /
         "app/templates/index.html").read_text()
DDG = ('<a class="result__a" href="https://example.com/fmr">'
       'Queens fair market rent guide</a>'
       '<a class="result__snippet" href="https://example.com/fmr">'
       'Queens fair market rent for a two bedroom is listed by HUD.</a>')
BANNED = ("I infer", "searched the internet", "Quantified:",
          "Google catch-all", "Epstein", "Dee added function",
          "Basic RAG", "Sources:")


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


def test_list_my_files_is_self_map_never_internet(tmp_path, monkeypatch):
    calls = []
    def fetch(u):
        calls.append(u); raise OSError("off")
    for q in ("List my files", "list my files.", "show my files",
              "what files do you have?", "list files",
              "list your system files"):
        o = orch(tmp_path, monkeypatch, fetcher=fetch)
        assert intent_of(q) == "self", q
        t = o.ask(q)
        assert t["app"] == "DeoistHost (Dee)", q
        assert t["reply"].startswith("Here they are, Deo"), q
        assert "my files are my system files" in t["reply"], q
        assert "INSTRUCTIONS.md" in t["reply"], q
        assert "concierge_orchestrator.py" in t["reply"], q
        assert t["self_map"]["total"] == dee_self.self_map()["total"], q
        for bad in BANNED:
            assert bad not in t["reply"], (q, bad)
            assert bad not in t["inference"], (q, bad)
    assert calls == []  # no internet fetch for her own house


def test_dialogue_flows_turn_to_turn(tmp_path, monkeypatch):
    o = orch(tmp_path, monkeypatch)
    turns = [o.ask(q) for q in (
        "hi", "List my files", "who are you?", "where am i",
        "what can you do?")]
    for t in turns:
        assert t["app"] == "DeoistHost (Dee)"
        assert t["always_infers"] is bool(t["inference"])
        assert not t["inference"].startswith("I infer")
        if t["inference"]:
            assert t["inference"] in t["reply"]
        for bad in BANNED:
            assert bad not in t["reply"], bad
    assert "Here they are, Deo" in turns[1]["reply"]


def test_explicit_search_fluid_cited_no_dump(tmp_path, monkeypatch):
    o = orch(tmp_path, monkeypatch, fetcher=lambda u: DDG)
    t = o.ask("search queens fair market rent")
    assert t["reply"].startswith("Here's what I found on")
    assert "[1]" in t["reply"] and "example.com/fmr" in t["reply"]
    for bad in BANNED:
        assert bad not in t["reply"], bad
    # Counts/Google/why kept as metadata, not conversation.
    assert t["resource_search"]["quantified"]["results_relevant"] == 1
    assert t["resource_search"]["google_url"]
    assert t["search_why"]


def test_query_route_list_my_files_no_rag_no_internet(tmp_path,
                                                      monkeypatch):
    monkeypatch.setenv("ROOT_ADMIN_DATA", str(tmp_path / "data"))
    from app import create_app
    r = create_app().test_client().post(
        "/api/query", json={"query": "List my files"})
    assert r.status_code == 200
    d = r.get_json()
    assert d["internet_search_response"] is None
    assert d["dee"]["function"] == "conversation"
    text = d["rag_response"]["text"]
    assert text.startswith("Here they are, Deo")
    assert "INSTRUCTIONS.md" in text
    for bad in BANNED:
        assert bad not in text, bad
        assert bad not in d["inference"], bad


def test_faces_render_conversation_not_metadata():
    assert "add('Inference: '" not in HTML
    assert "message-inference" not in INDEX
    assert "message-sources" not in INDEX
    assert "Dee added function" not in INDEX


def test_game_hud_startup_and_load_clear():
    # Denise advice: big icon tiles, one gold primary, labels,
    # status pips, load progress — intuitive at a glance.
    for marker in ('id="startHud"', 'data-hud="talk"',
                   'data-hud="files"', 'data-hud="load"',
                   'data-hud="search"', 'hudTile primary',
                   '● Dee ready', 'Loading my files',
                   '1 ⬆ Pick', '2 👁 Preview', '3 ✓ Confirm',
                   '4 ● Indexed', 'min-height:76px',
                   'prefers-reduced-motion', 'focus-visible',
                   "sayInChat('List my files')", 'pickLoadFile',
                   '✓ Confirm load', 'Nothing loads until you confirm'):
        assert marker in HTML, marker
    for marker in ('1 ▶ Talk', '2 ⬆ Load a file', '📁 My files',
                   '⬆ Load &amp; index', '● Indexed:',
                   '1 Pick → 2 Load → 3 Indexed'):
        assert marker in INDEX, marker
