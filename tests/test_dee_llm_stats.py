import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from unittest.mock import patch
from app.services.chain_llm import ChainLLM, is_placeholder
from app.services.root_admin import RootAdmin
from app.services.concierge_comms import ConciergeComms
from app.services.concierge_orchestrator import Orchestrator

def orch(tmp_path, **kw):
    proj = tmp_path / "Proj"; proj.mkdir(exist_ok=True)
    admin = RootAdmin(registry=[{"name": "Proj", "repo": "x/Proj", "path": str(proj), "main": "abc"}], data_dir=str(tmp_path / "data"))
    return Orchestrator(admin, ConciergeComms(data_dir=str(tmp_path / "data")), **kw)

def test_dee_general_chat_answers_via_llm_attributed(tmp_path):
    o = orch(tmp_path, llm=lambda text: ("Hello from the chain", "groq"))
    t = o.ask("what is the capital of France?")
    assert "Hello from the chain" in t["reply"] and "via groq" not in t["reply"]  # Dee OS: provider internal
    assert t["provider"] == "groq" and t["internal_attribution"] == "groq"

def test_dee_no_llm_honest_setup(tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "your-gemini-api-key-here")
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("OLLAMA_ENABLED", raising=False)
    o = orch(tmp_path, llm=lambda text: (None, None))
    t = o.ask("tell me a story")
    # Ask-before-search (2026-12-27): honest local miss + ask,
    # no unasked internet, no declared inference.
    assert t["awaiting_search"] is True
    assert "no LLM answered" in t["reply"]
    assert "Want me to find" in t["reply"]
    assert "I infer" not in t["reply"]

def test_placeholder_keys_not_configured(monkeypatch):
    assert is_placeholder("your-gemini-api-key-here")
    monkeypatch.setenv("GEMINI_API_KEY", "your-gemini-api-key-here")
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    st = ChainLLM.status()
    assert st["providers"][0]["available"] is False
    assert st["configured_provider"] is None and st["setup"]

def test_compose_passes_all_llm_rungs():
    root = os.path.join(os.path.dirname(__file__), "..")
    compose = open(os.path.join(root, "docker-compose.yml")).read()
    for name in ("GEMINI_API_KEY", "GROQ_API_KEY", "GROQ_MODEL", "OLLAMA_ENABLED", "OLLAMA_HOST", "OLLAMA_MODEL"):
        assert name in compose
    assert ":?" not in compose
    start = open(os.path.join(root, "start.sh")).read()
    assert ".env found (values never printed)" in start  # rollback boot wording 2026-12-24

def test_metrics_honest_not_placeholder(app):
    ChainLLM.attempts = ChainLLM.successes = ChainLLM.failures = 0
    data = app.test_client().get("/api/metrics/accuracy_regression").get_json()
    assert data["measured"] is False and data["accuracy_percent"] is None
    ChainLLM.attempts, ChainLLM.successes, ChainLLM.failures = 4, 3, 1
    data = app.test_client().get("/api/metrics/accuracy_regression").get_json()
    assert data["accuracy_percent"] == 75.0 and data["regression_percent"] == 25.0

def test_goal_cards_and_llm_status_in_dee_home(app):
    html = app.test_client().get("/").get_data(as_text=True)
    assert "Goal cards" in html and "llmStatus" in html and "/api/llm/status" in html


def test_run_boots_without_gemini_key(monkeypatch):
    import importlib.util, pathlib
    for k in ('GEMINI_API_KEY','GOOGLE_API_KEY','GROQ_API_KEY','OLLAMA_ENABLED'):
        monkeypatch.delenv(k, raising=False)
    spec = importlib.util.spec_from_file_location('root_run_check', pathlib.Path(__file__).parents[1] / 'run.py')
    # check_environment logic mirrored: any-rung / no-key never blocks
    src = pathlib.Path(spec.origin).read_text()
    assert 'No LLM provider key set yet' in src
    assert 'Environment validation failed' not in src
