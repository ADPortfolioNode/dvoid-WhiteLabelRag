"""LLM inference verification trace + chat UI attribution (Deo 2026-12-25)."""
import pathlib
from app.services.chain_llm import ChainLLM

ROOT = pathlib.Path(__file__).resolve().parents[1]

def _reset():
    ChainLLM.last_provider = None; ChainLLM.last_error = None
    ChainLLM.provider_errors = {}; ChainLLM.last_trace = []

def test_trace_gemini_fails_groq_answers(monkeypatch):
    _reset()
    monkeypatch.setenv("GEMINI_API_KEY", "dummy-gemini")
    monkeypatch.setenv("GROQ_KEY", "dummy-groq")  # alias rung
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("OLLAMA_ENABLED", raising=False)
    def fake(name, *a):
        if name == "gemini": raise RuntimeError("400 API key not valid")
        return "groq answer"
    monkeypatch.setattr(ChainLLM, "_call_rung", classmethod(lambda cls, name, *a: fake(name)))
    text, provider = ChainLLM.generate("what can you do?")
    assert (text, provider) == ("groq answer", "groq")
    # Free first: groq answers before paid-capable gemini is tried.
    assert [(t["provider"], t["outcome"]) for t in ChainLLM.last_trace] == [
        ("ollama", "not configured"), ("groq", "answered"), ("gemini", "not needed")]
    st = ChainLLM.status()
    assert st["verify"] == "ollama: not configured → groq: answered → gemini: not needed"
    assert st["providers"][1]["key_source"] == "GROQ_KEY"

def test_trace_no_key_honest(monkeypatch):
    _reset()
    for k in ("GEMINI_API_KEY","GOOGLE_API_KEY","GROQ_API_KEY","GROQ_KEY","OLLAMA_ENABLED"):
        monkeypatch.delenv(k, raising=False)
    assert ChainLLM.generate("hi") == (None, None)
    assert [t["outcome"] for t in ChainLLM.last_trace] == ["not configured"]*3
    assert "No LLM key configured" in ChainLLM.status()["setup"]

def test_chat_ui_bubbles_chip_space():
    js = (ROOT/"app/static/js/dee-chat-shell.js").read_text()
    for marker in ("deeYou", "deeHer", "deeChip", "answered via", "46vh", "llm_trace"):
        assert marker in js
    routes = (ROOT/"app/main/routes.py").read_text()
    assert routes.count("'provider': task.get('provider')") == 2
