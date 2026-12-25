import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app.services.chain_llm import ChainLLM
from app.services.concierge_orchestrator import smalltalk_reply, Orchestrator
from app.services.root_admin import RootAdmin
from app.services.concierge_comms import ConciergeComms

ROOT = os.path.join(os.path.dirname(__file__), "..")
def read(p): return open(os.path.join(ROOT, p), encoding="utf-8").read()

def test_voice_partials_never_send_final_once():
    for p in ("app/static/js/dee-chat-shell.js", "app/templates/concierge.html"):
        s = read(p)
        assert "interimResults" in s and "isFinal" in s and "voiceSent" in s, p
        assert "partials display, never send" in s, p
    assert "send(ev.results[0][0].transcript)" not in read("app/static/js/dee-chat-shell.js")

def test_dee_hear_edit_search_md():
    assert "I hear you" in smalltalk_reply("Can you hear me")
    assert "mic" in smalltalk_reply("if you interpret via mic - then you hear me")
    r = smalltalk_reply("Can you edit your own code")
    assert "confirm" in r and "backup" in r and "PocketProRoot" in r
    assert "Search what" in smalltalk_reply("Search your uh")

def orch(tmp_path):
    proj = tmp_path / "Proj"; proj.mkdir(exist_ok=True)
    (proj / "INSTRUCTIONS.md").write_text("x")
    admin = RootAdmin(registry=[{"name": "PocketProRoot", "repo": "x/y",
                       "path": str(proj), "main": "abc"}],
                      data_dir=str(tmp_path / "data"))
    return Orchestrator(admin, ConciergeComms(data_dir=str(tmp_path / "data")))

def test_search_md_lists_instructions_no_internet(tmp_path):
    t = orch(tmp_path).ask("Search for instructions at MD")
    assert "INSTRUCTIONS.md" in t["reply"] and "read file" in t["reply"]
    assert "searching internet" not in t["reply"].lower()

def test_gemini_invalid_falls_to_groq_alias(tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "bad-key")
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.setenv("GROQ_KEY", "gsk-test")
    monkeypatch.delenv("OLLAMA_ENABLED", raising=False)
    def boom(*a, **k): raise RuntimeError("400 API key not valid. [metadata lots]")
    monkeypatch.setattr(ChainLLM, "_call_gemini", classmethod(boom))
    monkeypatch.setattr(ChainLLM, "_call_openai_compatible",
                        classmethod(lambda cls, *a, **k: "groq answered"))
    text, provider = ChainLLM.generate("hi")
    assert (text, provider) == ("groq answered", "groq")

def test_status_names_skipped_rungs_short_error(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "bad-key")
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("GROQ_KEY", raising=False)
    monkeypatch.delenv("OLLAMA_ENABLED", raising=False)
    ChainLLM.provider_errors = {"gemini": "400 API key not valid."}
    ChainLLM.last_error = "gemini: 400 API key not valid."
    setup = ChainLLM.status()["setup"]
    assert "groq not configured" in setup and "ollama not configured" in setup
    assert len(setup) < 320

def test_jarvis_conversation_goes_to_dee_talk():
    s = read("app/templates/jarvis.html")
    assert "/api/concierge/talk" in s and "can you hear" in s and "can you edit" in s
