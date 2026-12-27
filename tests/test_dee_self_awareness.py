"""Dee self-awareness (Deo 2026-12-25): ingested instructions.md
is HER instructions; her files ARE her system files; she IS
PocketProRoot. Identity/purpose answers cited, self-map dynamic,
own-file read with secrets/traversal refused, ingest tagged."""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app.services import dee_self
from app.services.root_admin import RootAdmin
from app.services.concierge_comms import ConciergeComms
from app.services.concierge_orchestrator import Orchestrator, intent_of


def orch(tmp_path, monkeypatch, llm=None):
    monkeypatch.setenv("ROOT_ADMIN_DATA", str(tmp_path / "data"))
    for k in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "GROQ_API_KEY",
              "GROQ_KEY", "OLLAMA_ENABLED"):
        monkeypatch.delenv(k, raising=False)
    proj = tmp_path / "Proj"; proj.mkdir(exist_ok=True)
    admin = RootAdmin(registry=[{"name": "Proj", "repo": "x/Proj",
                                 "path": str(proj), "main": "abc"}],
                      data_dir=str(tmp_path / "data"))
    return Orchestrator(admin, ConciergeComms(data_dir=str(tmp_path / "data")),
                        fetcher=lambda u: (_ for _ in ()).throw(OSError("off")),
                        llm=llm)


def test_instructions_loaded_as_hers_cited(tmp_path, monkeypatch):
    st = dee_self.self_status()
    assert st["loaded"] and st["sections"] > 5
    o = orch(tmp_path, monkeypatch)
    for q in ("hi, who are you?", "what is your purpose?",
              "what do your instructions say?",
              "are you self aware?"):
        t = o.ask(q)
        assert t["app"] == "DeoistHost (Dee)", q
        assert "I AM PocketProRoot" in t["reply"], q
        assert "INSTRUCTIONS.md §" in t["reply"], q  # cited
        assert "searched the internet" not in t["reply"], q
    assert intent_of("what is your purpose?") == "self"
    assert intent_of("list your system files") == "self"


def test_ingested_copy_wins(tmp_path, monkeypatch):
    up = tmp_path / "uploads"; up.mkdir()
    mine = up / "instructions.md"
    mine.write_text("# Dee\n## Purpose\nI carry Deo main thread zqx.\n")
    future = time.time() + 60
    os.utime(mine, (future, future))
    monkeypatch.setenv("DEE_INSTRUCTIONS_PATH", str(mine))
    doc = dee_self.load_self()
    assert doc["name"] == "instructions.md"
    assert "zqx" in dee_self.self_answer("your purpose?")


def test_self_map_dynamic_and_read_own(tmp_path, monkeypatch):
    o = orch(tmp_path, monkeypatch)
    t = o.ask("list your system files")
    assert "my files are my system files" in t["reply"]
    assert "concierge_orchestrator.py" in t["reply"]
    assert "INSTRUCTIONS.md" in t["reply"]
    m = dee_self.self_map()
    assert m["total"] == sum(len(v) for v in m["groups"].values())
    assert all(k.startswith("my system files") for k in m["groups"])
    t = o.ask("read your file app/services/dee_self.py")
    assert "My system file app/services/dee_self.py" in t["reply"]
    for bad in ("read your file .env",
                "read your file ../../etc/passwd.md"):
        t = o.ask(bad)
        assert t["status"] == "blocked", bad
        assert "secret" in t["reply"] or "leaves me" in t["reply"]


def test_llm_prompt_carries_her_instructions(tmp_path, monkeypatch):
    seen = {}
    def fake_llm(prompt):
        seen["prompt"] = prompt
        return "I am PocketProRoot, Deo.", "groq"
    o = orch(tmp_path, monkeypatch, llm=fake_llm)
    t = o.ask("tell me something general about planning")
    assert "you ARE PocketProRoot" in seen["prompt"]
    assert "INSTRUCTIONS.md" in seen["prompt"]
    assert "they are yours" in seen["prompt"]


def test_scan_ingest_instructions_tagged_hers(tmp_path, monkeypatch):
    o = orch(tmp_path, monkeypatch)
    stored = []
    class FakeRag:
        def store_document_chunk(self, content, metadata):
            stored.append(metadata)
    class FakeProc:
        def process_document(self, path):
            return [{"content": "chunk one"}, {"content": "chunk two"}]
    t = o.scan_ingest("instructions.md", b"# Dee\npurpose",
                      confirmed=True, processor=FakeProc(), rag=FakeRag())
    assert "my instructions now" in t["reply"]
    assert stored and all(m["role"] == "dee-instructions"
                          and m["owner"] == "DeoistHost (Dee)"
                          for m in stored)


def test_self_endpoint(tmp_path, monkeypatch):
    monkeypatch.setenv("ROOT_ADMIN_DATA", str(tmp_path / "data"))
    from app import create_app
    r = create_app().test_client().get("/api/concierge/self")
    assert r.status_code == 200
    d = r.get_json()
    assert d["instructions"]["loaded"] is True
    assert d["self_map"]["total"] > 50
    assert d["self_analysis"]["proposal_only"] is True
    assert d["self_analysis"]["proposals"]


def test_analyse_own_build_theory_proposals_only(tmp_path, monkeypatch):
    o = orch(tmp_path, monkeypatch)
    for q in ("analyse your build and suggest augmentations",
              "how would you improve yourself?",
              "self analysis: what are your weaknesses?"):
        assert intent_of(q) == "self-analyse", q
        t = o.ask(q)
        assert t["app"] == "DeoistHost (Dee)", q
        assert "I AM PocketProRoot" in t["reply"], q
        assert "Proposals only" in t["reply"], q
        assert "I do not edit myself" in t["reply"], q
        assert "searched the internet" not in t["reply"], q
        assert "[self-map]" in t["reply"] or "INSTRUCTIONS.md §" in t["reply"], q
        a = t["self_analysis"]
        assert a["proposal_only"] is True and a["self_edit"] is False
        assert a["proposals"] and all(
            p["gate"].startswith("proposal only") and p["citation"]
            for p in a["proposals"])
        assert a["total_files"] == dee_self.self_map()["total"]  # dynamic
        assert "proposal" in t["next_step"], q
        assert t["inference"] and t["inference"] in t["reply"], q


def test_analyse_evidence_cited_dynamic_no_secret_read():
    a = dee_self.analyse_build()
    assert a["evidence"] and all(e["citation"] for e in a["evidence"])
    assert not any(".env" in e["fact"] for e in a["evidence"])
    ranks = [p["rank"] for p in a["proposals"]]
    assert ranks == list(range(1, len(ranks) + 1))
    # Largest-brain evidence names a real file from the map.
    brain = [v for k, v in dee_self.self_map()["groups"].items()
             if "brain" in k][0]
    assert any(any(name in e["fact"] for name in brain)
               for e in a["evidence"])
