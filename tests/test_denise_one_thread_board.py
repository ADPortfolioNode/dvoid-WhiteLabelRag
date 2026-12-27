"""Denise one concierge one thread (Deo 2026-12-27): sample was
board 'opened above', Deo: 'i dont se them' -> internet search,
inference/quantified/Google dump, clone checklist step walls.
Now: board in thread, follow-up refers to shown context, timeline
quantified over time, metadata out of conversation."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from pathlib import Path
from app.services.root_admin import RootAdmin
from app.services.concierge_comms import ConciergeComms
from app.services.concierge_orchestrator import Orchestrator, intent_of

HTML = (Path(__file__).parent.parent /
        "app/templates/concierge.html").read_text()
BANNED = ("I infer", "searched the internet", "Quantified:",
          "Google catch-all", "clone checklist", "resources reclaimed",
          "No LLM answered")


def orch(tmp_path, monkeypatch):
    monkeypatch.setenv("ROOT_ADMIN_DATA", str(tmp_path / "data"))
    for k in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "GROQ_API_KEY",
              "GROQ_KEY", "OLLAMA_ENABLED"):
        monkeypatch.delenv(k, raising=False)
    proj = tmp_path / "Proj"; proj.mkdir(exist_ok=True)
    admin = RootAdmin(registry=[{"name": "Proj", "repo": "x/Proj",
                                 "path": str(proj), "main": "abc"}],
                      data_dir=str(tmp_path / "data"))
    calls = []
    def fetch(u):
        calls.append(u); raise OSError("off")
    o = Orchestrator(admin, ConciergeComms(data_dir=str(tmp_path / "data")),
                     fetcher=fetch)
    return o, calls


def test_dont_see_them_refers_to_board_no_internet(tmp_path, monkeypatch):
    o, calls = orch(tmp_path, monkeypatch)
    snap = o.ask("snapshot")
    assert "Proj" in snap["reply"] and "• Proj" in snap["reply"]
    for q in ("i dont se them", "i don't see them", "where are they?",
              "show them", "show the board"):
        assert intent_of(q) == "board", q
        t = o.ask(q)
        assert t["app"] == "DeoistHost (Dee)", q
        assert "Proj" in t["reply"], q
        assert "one concierge" in t["reply"].lower(), q
        assert "thread" in t["reply"].lower(), q
        for bad in BANNED:
            assert bad not in t["reply"], (q, bad)
            assert all(bad not in s["plain"] for s in t["steps"]), (q, bad)
    assert calls == []


def test_timeline_quantified_over_time_one_thread(tmp_path, monkeypatch):
    o, _ = orch(tmp_path, monkeypatch)
    t = o.ask("show the board")
    tl = t["timeline"]
    assert tl["steps"] == len(t["steps"]) >= 2
    assert tl["done"] == tl["steps"] and tl["percent"] == 100
    assert tl["elapsed_s"] >= 0 and "T+" in tl["plain"]
    assert "one concierge (Dee), one thread" in tl["plain"]
    for s in t["steps"]:
        assert s["plain"].startswith("◉ Dee · Step"), s["plain"]
        assert "%" in s["plain"] and "T+" in s["plain"]
        assert s["clone_id"] and s["checklist"]  # metadata kept


def test_board_visible_in_thread_frontend():
    assert "{label:'▦ Dee board',fn:()=>loadBoard()}" in HTML
    assert "switchView('board')" not in HTML.split("Dee board',fn:")[1][:60]
    assert "add(t.timeline.plain" not in HTML  # timeline view only
    assert "one concierge (Dee), one thread" in HTML


def test_one_dee_only_aliases_deduplicated(tmp_path):
    """Why two entries: Dee / DeoistHost / localhost Dee registered
    under different names. All are one Dee, one board entry."""
    c = ConciergeComms(data_dir=str(tmp_path / "data"))
    for alias in ("Dee", "DeoistHost", "DeoistHost (Dee)",
                  "localhost Dee", "PocketProRoot"):
        c.register(alias, port=5001)
        c.heartbeat(alias)
    b = c.board()
    assert [x["name"] for x in b["concierges"]] == ["DeoistHost (Dee)"]
    assert b["concierges"][0]["app"] == "PocketProRoot"
    # Persisted duplicates from before the fix collapse too.
    c.state["concierges"]["Dee"] = {"name": "Dee", "last_seen": 1}
    c.state["concierges"]["localhost Dee"] = {
        "name": "localhost Dee", "last_seen": 2}
    assert len(c.board()["concierges"]) == 1
    # Other PocketPro concierges stay their own entries.
    c.register("DeoShop", port=3009)
    assert sorted(x["name"] for x in c.board()["concierges"]) == [
        "DeoShop", "DeoistHost (Dee)"]
    t = c.open_thread("x", owner="localhost Dee")
    assert t["owner"] == "DeoistHost (Dee)"
    assert c.message(t["thread_id"], "Dee", "hi")["sender"] == \
        "DeoistHost (Dee)"


def test_one_greeting_entry_only():
    """Static greeting + JS add() greeting rendered two Dee entries;
    now exactly one greeting in the thread."""
    assert HTML.count("Hey Deo") == 1
    assert "face on, main thread running" in HTML
    # Dee self-identifies as the Root app in greeting and board.
    assert "I AM PocketProRoot, the Root app itself" in HTML


def test_dee_self_identifies_as_root_app(tmp_path, monkeypatch):
    o, _ = orch(tmp_path, monkeypatch)
    for q in ("hi", "show the board", "who are you"):
        assert "I AM PocketProRoot" in o.ask(q)["reply"], q
