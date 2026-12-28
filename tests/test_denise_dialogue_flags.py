"""Denise dialogue+chat flags 2026-12-25: 9 dialogue + 6 chat boxes."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from pathlib import Path
from app.services.root_admin import RootAdmin
from app.services.concierge_comms import ConciergeComms
from app.services.concierge_orchestrator import Orchestrator, infer_next, next_step_for
from app.services import focus
from app.services.dee_emotion import DeeEmotion

HTML = (Path(__file__).parent.parent / "app/templates/concierge.html").read_text()

def orch(tmp_path, monkeypatch, **kw):
    monkeypatch.setenv("ROOT_ADMIN_DATA", str(tmp_path / "data"))
    proj = tmp_path / "Proj"; proj.mkdir(exist_ok=True)
    admin = RootAdmin(registry=[{"name": "Proj", "repo": "x/Proj",
                                 "path": str(proj), "main": "abc"}],
                      data_dir=str(tmp_path / "data"))
    return Orchestrator(admin, ConciergeComms(data_dir=str(tmp_path / "data")), **kw)

def test_inference_said_once_and_matches_search(tmp_path, monkeypatch):
    o = orch(tmp_path, monkeypatch, fetcher=lambda u: (_ for _ in ()).throw(OSError("off")))
    t = o.ask("search queens fair market rent")
    assert not t["reply"].startswith("I infer")
    # Honest-none: no new info, no declared inference metadata.
    assert t["new_info"] is False and t["inference"] == ""
    assert infer_next("search x", reply=t["reply"]) == "" or \
        infer_next("search x", reply=t["reply"]) in t["reply"]
    t2 = o.ask("hi")
    assert t2["new_info"] is False and t2["inference"] == ""

def test_continue_next_resume_never_search(tmp_path, monkeypatch):
    o = orch(tmp_path, monkeypatch)
    focus.record("build the thing", "plan shown", "say confirm")
    for word in ("continue", "next"):
        t = o.ask(word)
        assert "Continuing" in t["reply"] and "build the thing" in t["reply"]
        assert "searched the internet" not in t["reply"]

def test_followup_carries_topic(tmp_path, monkeypatch):
    seen = []
    def fetch(u):
        seen.append(u); raise OSError("off")
    o = orch(tmp_path, monkeypatch, fetcher=fetch)
    o.ask("search queens fair market rent")
    seen.clear()
    t = o.ask("and in Brooklyn?")
    # Ask-before-search (2026-12-27): topic carried into the
    # ask, zero internet until he confirms.
    assert seen == [] and t["awaiting_search"] is True
    assert "carried the topic forward" in t["reply"]
    assert "queens fair market rent" in t["reply"] and "Brooklyn" in t["reply"]

def test_where_park_specific_no_nesting_no_goal_inflation(tmp_path, monkeypatch):
    o = orch(tmp_path, monkeypatch)
    focus.record("start DeoShop", "Welcome back. Last thing: old reply quoted", "say confirm")
    before = focus.load()["goals_started"]
    for text in ("where am i", "what was i doing", "hi", "who are you"):
        o.ask(text)
    assert focus.load()["goals_started"] == before  # talking is not a goal
    w = o.ask("where am i")["reply"]
    assert "Chat with Dee" in w and "start DeoShop" in w
    assert w.count("Welcome back") == 1 and "Last thing: old reply" in w
    p = o.ask("park: call CubeSmart tomorrow")["reply"]
    assert p.startswith("Parked:") and "Welcome back" not in p
    assert "call CubeSmart" in o.ask("parked")["reply"]

def test_next_step_specific_and_emotion_opener(tmp_path, monkeypatch):
    steps = {next_step_for(x) for x in
             ("search rent", "where am i", "park: x", "confirm", "hi")}
    assert len(steps) == 5 and "tell me the follow-up" not in steps
    e = DeeEmotion(type("A", (), {"data_dir": str(tmp_path)})())
    assert e.adapt("what can you do?", "Plenty.")[0] == "Plenty."
    assert e.adapt("and in Brooklyn?", "Searching.")[0] == "Searching."
    assert "Steady" in e.adapt("broken?!?!", "Fixing.")[0]

def test_board_latest_only_with_total(tmp_path):
    c = ConciergeComms(data_dir=str(tmp_path))
    for i in range(20):
        c.open_thread(f"t{i}")
    b = c.board()
    assert b["thread_count"] == 20 and len(b["threads"]) == 12
    assert b["threads"][0]["title"] == "t19"

def test_chat_face_flags():
    assert "flex-wrap:wrap" in HTML and "overflow-x:auto" not in HTML.split("#chips{")[1].split("}")[0]
    assert "#thread{flex:1;min-height:0" in HTML
    assert "position:sticky;bottom:0" in HTML  # composer never clipped
    assert "add('Inference: '" not in HTML  # inference metadata only
    assert "if(!r||!r.next_step)return" in HTML  # no choice-row wall
    assert "speakText" in HTML and "slice(0,600)" not in HTML
    assert "thread_count" in HTML and "showing latest" in HTML
    assert "type the thought after park:" in HTML
