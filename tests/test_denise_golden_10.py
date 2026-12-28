"""Denise golden 10-question contract (2026-12-25): her exact walk
asserted every build — identity, always_infers, intent per question,
inference matches intent and is never duplicated in the reply,
next_step specific and consistent with the reply body, goal count
unchanged by talking. Isolated state per run."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app.services.root_admin import RootAdmin
from app.services.concierge_comms import ConciergeComms
from app.services.concierge_orchestrator import Orchestrator, intent_of
from app.services import focus
from app.services.chain_llm import ChainLLM

QUESTIONS = [
    "hi, who are you?",
    "where am i",
    "what can you do, and which apps can you reach?",
    "flip status",
    "search queens fair market rent",
    "and in Brooklyn?",
    "continue",
    "park: call CubeSmart tomorrow",
    "what was i doing",
    "confirm",
]
# Q6 fragment is NOT a search order (2026-12-27): topical
# ask-before-search, intent general until he confirms.
INTENTS = ["smalltalk", "where", "capabilities", "routed", "search",
           "general", "where", "park", "where", "confirm"]

def orch(tmp_path, monkeypatch):
    monkeypatch.setenv("ROOT_ADMIN_DATA", str(tmp_path / "data"))
    for k in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "GROQ_API_KEY",
              "GROQ_KEY", "OLLAMA_ENABLED"):
        monkeypatch.delenv(k, raising=False)
    proj = tmp_path / "Proj"; proj.mkdir(exist_ok=True)
    admin = RootAdmin(registry=[{"name": "Proj", "repo": "x/Proj",
                                 "path": str(proj), "main": "abc"}],
                      data_dir=str(tmp_path / "data"))
    return Orchestrator(admin, ConciergeComms(data_dir=str(tmp_path / "data")),
                        fetcher=lambda u: (_ for _ in ()).throw(OSError("off")))

def test_golden_10_questions(tmp_path, monkeypatch):
    o = orch(tmp_path, monkeypatch)
    # Dirty where-state from Denise Q2 must never surface.
    focus.save({**focus.blank(), "goal": "s",
                "last_action": "Trends cardinal dump quantified",
                "goals_started": 668, "goals_completed": 17})
    before = focus.load()["goals_started"]
    replies = [o.ask(q) for q in QUESTIONS]
    for q, want, t in zip(QUESTIONS, INTENTS, replies):
        assert intent_of(q) == want, q
        assert t["app"] == "DeoistHost (Dee)", q
        # Real inference only: conclusion in reply, or no
        # metadata at all when no new info (Deo 2026-12-27).
        assert t["always_infers"] is bool(t["inference"]), q
        if t["inference"]:
            assert t["inference"] in t["reply"], q
        else:
            assert t["new_info"] is False, q
            # No metadata wall — except the one real next step
            # on an ask-before-search turn (confirm = search).
            if t.get("awaiting_search"):
                assert "confirm to search the internet" in t["next_step"], q
            else:
                assert t["next_step"] == "", q
        assert not t["reply"].lower().startswith("i don't know"), q
        assert t["next_step"] != "tell me the follow-up", q
        if "Next, just this:" in t["reply"]:
            assert t["next_step"] in t["reply"], q  # field == body
    # Q2/Q9 where-state clean, inference is a where inference.
    assert "You were on: s" not in replies[1]["reply"]
    assert "Trends" not in replies[1]["reply"]
    assert replies[8]["inference"] == ""  # where = no new info
    assert replies[8]["new_info"] is False
    # Q3 capabilities answered from registry, never searched.
    assert "DeoShop" in replies[2]["reply"]
    assert "searched the internet" not in replies[2]["reply"]
    # Q6 topic carried into the ASK, zero unasked internet;
    # Q7 continue resumes without searching the word.
    assert replies[5]["awaiting_search"] is True
    assert "queens fair market rent" in replies[5]["reply"]
    assert "Continuing" in replies[6]["reply"]
    assert "searched the internet" not in replies[6]["reply"]
    # Talking never mints goals.
    assert focus.load()["goals_started"] == before

def test_compound_intents_beat_search():
    assert intent_of("where am i and what's next?") == "where"
    assert intent_of("what can you do and which apps can you reach?") == "capabilities"

def test_api_validation_400(tmp_path, monkeypatch):
    monkeypatch.setenv("ROOT_ADMIN_DATA", str(tmp_path / "data"))
    from app import create_app
    client = create_app().test_client()
    for path, payload in (("/api/concierge/talk", {"message": "hi"}),
                          ("/api/concierge/talk", {"text": "  "}),
                          ("/api/concierge/ask", {}),
                          ("/api/concierge/task", {"text": ""}),
                          ("/api/concierge/report", {"reports": []})):
        r = client.post(path, json=payload)
        assert r.status_code == 400, (path, payload)
        assert "required" in r.get_json()["error"]

def test_free_llm_preferred_honest_paid_fallback(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "dummy-gemini")
    monkeypatch.setenv("GROQ_API_KEY", "dummy-groq")
    monkeypatch.setenv("OLLAMA_ENABLED", "1")
    calls = []
    def fake(name, *a):
        calls.append(name)
        if name == "ollama":
            raise RuntimeError("local down")
        return f"{name} answer"
    monkeypatch.setattr(ChainLLM, "_call_rung",
                        classmethod(lambda cls, name, *a: fake(name)))
    text, provider = ChainLLM.generate("hi")
    assert (text, provider) == ("groq answer", "groq")  # free before paid
    assert calls == ["ollama", "groq"]  # gemini never tried
    st = ChainLLM.status()
    assert st["chain"] == ["ollama", "groq", "gemini"]
    assert [p["cost"] for p in st["providers"]] == [
        "free (local)", "free tier", "paid-capable fallback"]
    assert "free inference preferred" in st["cost_policy"]
