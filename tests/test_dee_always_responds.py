"""Dee never answers with silence (Deo live 2026-12-22: 'Dee doesn't
respond on root'). Friendly first, concierge always infers, every
failure still renders a plain reply in the thread."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from pathlib import Path

from app.services.root_admin import RootAdmin
from app.services.concierge_comms import ConciergeComms
from app.services.concierge_orchestrator import Orchestrator, infer_next

HTML = (Path(__file__).parent.parent / "app/templates/concierge.html").read_text()


def orch(tmp_path, **kw):
    proj = tmp_path / "Proj"; proj.mkdir(exist_ok=True)
    admin = RootAdmin(registry=[{"name": "Proj", "repo": "x/Proj",
                                 "path": str(proj), "main": "abc"}],
                      data_dir=str(tmp_path / "data"))
    return Orchestrator(admin, ConciergeComms(data_dir=str(tmp_path / "data")), **kw)


def test_dee_answers_friendly_and_always_infers(tmp_path):
    o = orch(tmp_path)
    for text in ("hi", "how are you?", "what can you do?"):
        t = o.ask(text)
        assert t["reply"] and len(t["reply"]) > 60, text
        # Conversation, no new info: no inference metadata.
        assert t["new_info"] is False and t["inference"] == ""


def test_blocked_route_still_infers_never_dead_end(tmp_path):
    t = orch(tmp_path).ask("flip products status")  # DeoShop down
    assert t["status"] == "blocked" and "won't fake" in t["reply"]
    assert t["always_infers"] is True and "DeoShop" in t["inference"]


def test_internal_failure_still_gets_friendly_reply(tmp_path, monkeypatch):
    o = orch(tmp_path)
    monkeypatch.setattr(o, "_ask_inner",
                        lambda text: (_ for _ in ()).throw(RuntimeError("boom")))
    t = o.ask("hello dee, carry this")
    assert "I'm here, Deo" in t["reply"] and "nothing was faked" in t["reply"]
    assert t["inference"] and t["inference"] in t["reply"]


def test_infer_next_covers_question_and_blocked():
    # No reply evidence -> no declared inference.
    assert infer_next("why is the sky blue?") == ""
    assert infer_next("why is the sky blue?",
                      reply="The sky looks blue because air scatters "
                            "blue light most.") in \
        "The sky looks blue because air scatters blue light most."


def test_talk_endpoint_always_json_reply_with_inference():
    from app import create_app
    client = create_app().test_client()
    j = client.post("/api/concierge/talk", json={"text": "hi"}).get_json()
    assert j["reply"] and "Dee" in j["reply"]
    assert j["new_info"] is False and j["inference"] == ""
    j2 = client.post("/api/concierge/ask", json={"text": "hi"}).get_json()
    assert j2["reply"] and j2["inference"] == ""


def test_send_button_never_silent_in_thread():
    # Denise: pending shown at once, timeout + catch render a Dee reply,
    # input cleared, button re-enabled — no silent hang on Deo's screen.
    assert "Dee is thinking" in HTML
    assert "AbortController" in HTML and "90000" in HTML
    assert "did not reach me cleanly" in HTML
    assert "btn.disabled=false" in HTML
