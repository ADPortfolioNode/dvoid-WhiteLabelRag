import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import pytest
from app.services.root_admin import RootAdmin
from app.services.concierge_comms import ConciergeComms
from app.services.concierge_orchestrator import Orchestrator, route_app

def orch(tmp_path, **kw):
    proj = tmp_path / "Proj"; proj.mkdir(exist_ok=True)
    (proj / "f.txt").write_text("hello")
    admin = RootAdmin(registry=[{"name": "Proj", "repo": "x/Proj", "path": str(proj), "main": "abc"}],
                      data_dir=str(tmp_path / "data"))
    return Orchestrator(admin, ConciergeComms(data_dir=str(tmp_path / "data")), **kw), proj

def test_routing_by_capability():
    assert route_app("flip products status") == "DeoShop"
    assert route_app("lottery picks today") == "PocketProNYGames"
    assert route_app("rss video feeds") == "PocketProMedia"
    assert route_app("hello there") is None

def test_app_down_plain_fallback_never_faked(tmp_path):
    o, _ = orch(tmp_path)
    t = o.ask("flip products status")
    assert t["status"] == "blocked" and "not registered" in t["reply"]
    assert "won't fake" in t["reply"] and t["app"] == "DeoistHost (Dee)"
    assert t["steps"] and all("progress" in s for s in t["steps"])

def test_app_answer_attributed_identity_checked(tmp_path):
    def http(url, payload=None, timeout=4):
        if url.endswith("/health"):
            return {"status": "ok", "app": "DeoShop"}
        return {"app": "DeoShop", "reply": "53 products loaded",
                "steps": [{"agent": "DeoShop", "action": "checked store", "status": "done", "progress": 80}]}
    o, _ = orch(tmp_path, http=http)
    o.comms.register("DeoShop", port=5009, base_url="http://127.0.0.1:5009",
                     capabilities=["flip"])
    t = o.ask("ask DeoShop: flip status")
    assert t["status"] == "done" and t["app"] == "DeoistHost (Dee)"  # Dee OS sole identity
    assert t["internal_attribution"] == "DeoShop"
    assert "53 products" in t["reply"] and t["progress"] == 100

def test_wrong_identity_refused(tmp_path):
    o, _ = orch(tmp_path, http=lambda url, payload=None, timeout=4: {"status": "ok", "app": "PocketProSBA"})
    o.comms.register("DeoShop", port=3000, base_url="http://127.0.0.1:3000")
    t = o.ask("flip products")
    assert t["status"] == "blocked" and "wrong app" in t["reply"]

def test_file_read_list_allowlist(tmp_path):
    o, _ = orch(tmp_path)
    assert o.read_file("Proj", "f.txt")["content"] == "hello"
    assert "f.txt" in o.list_files("Proj")["files"]
    with pytest.raises(PermissionError):
        o.read_file("Proj", "../outside.txt")
    with pytest.raises(PermissionError):
        o.read_file("Proj", ".env")

def test_run_allowlist_only(tmp_path):
    o, _ = orch(tmp_path)
    t = o.run(o.new_task("x"), "Proj", ["rm", "-rf", "/"])
    assert t["status"] == "blocked" and "allowlist" in t["reply"]
    t2 = o.run(o.new_task("y"), "Proj", ["git", "status", "--short"])
    assert t2["status"] in ("done", "blocked")  # git may refuse non-repo; never shell

def test_search_honest_failure_and_success(tmp_path):
    o, _ = orch(tmp_path, fetcher=lambda url: (_ for _ in ()).throw(OSError("blocked")))
    t = o.search(o.new_task("s"), "pocketpro")
    assert t["status"] == "blocked" and "no results faked" in t["reply"]
    html = '<a class="result__a" href="https://example.com">Example Title</a>'
    o2, _ = orch(tmp_path, fetcher=lambda url: html)
    t2 = o2.search(o2.new_task("s"), "example")
    assert t2["status"] == "done" and "Example Title" in t2["reply"]

def test_timeline_progress_monotonic(tmp_path):
    o, _ = orch(tmp_path)
    t = o.ask("snapshot")
    prog = [s["progress"] for s in t["steps"]]
    assert prog == sorted(prog) and t["progress"] == 100

def test_ui_timeline_progress_bars():
    html = open(os.path.join(os.path.dirname(__file__), "..", "app", "templates", "concierge.html")).read()
    for needle in ("Task timeline", "progress bar between", "Search internet",
                   "List files", "Read file", "Run git status", "Ask app", "progressbar"):
        assert needle in html
    doc = open(os.path.join(os.path.dirname(__file__), "..", "docs", "CONCIERGE_ADAPTER.md")).read()
    assert "/api/concierge/ask" in doc and "5099" in doc

def test_voice_start_needs_confirm(tmp_path):
    o, _ = orch(tmp_path)
    t = o.ask("start DeoShop")
    assert t["status"] == "awaiting-confirm" and t["confirm"]["app"] == "DeoShop"
    assert "nothing runs without your confirm" in t["reply"]
    t2 = o.start_app("DeoShop", confirmed=False)
    assert t2["status"] == "awaiting-confirm"

def test_voice_scan_prompt_and_ingest_confirm(tmp_path):
    o, _ = orch(tmp_path)
    t = o.ask("scan document into RAG")
    assert "Confirm scan into RAG" in t["reply"]
    stored = []
    class Rag:
        def store_document_chunk(self, content, metadata):
            stored.append((content, metadata))
    class Proc:
        def process_document(self, path):
            return [{"content": "chunk one"}, {"content": "chunk two"}]
    t2 = o.scan_ingest("note.txt", b"hello", confirmed=False, processor=Proc(), rag=Rag())
    assert t2["status"] == "awaiting-confirm" and not stored
    t3 = o.scan_ingest("note.txt", b"hello", confirmed=True, processor=Proc(), rag=Rag())
    assert t3["status"] == "done" and len(stored) == 2 and "2 chunks" in t3["reply"]

def test_scan_image_ocr_honest(tmp_path):
    o, _ = orch(tmp_path)
    stored = []
    class Rag:
        def store_document_chunk(self, content, metadata):
            stored.append(content)
    t = o.scan_ingest("page.jpg", b"img", confirmed=True, rag=Rag(),
                      ocr=lambda data: "scanned words here")
    assert t["status"] == "done" and stored == ["scanned words here"]
    t2 = o.scan_ingest("page.jpg", b"img", confirmed=True, rag=Rag(), ocr=lambda data: "")
    assert t2["status"] == "blocked" and "nothing ingested" in t2["reply"]

def test_voice_ui_fallback_plain():
    html = open(os.path.join(os.path.dirname(__file__), "..", "app", "templates", "concierge.html")).read()
    for needle in ("SpeechRecognition", "typed fallback", "Confirm start",
                   "Scan document", "Confirm scan into RAG", 'capture="environment"'):
        assert needle in html


def test_lan_discovery_opt_in_only(tmp_path, monkeypatch):
    calls = []
    def http(url, payload=None, timeout=4):
        calls.append(url)
        if "192.168.1.169" in url:
            return {"status": "ok", "app": "DeoShop"}
        raise OSError("down")
    o, _ = orch(tmp_path, http=http)
    monkeypatch.delenv("ROOT_LAN_DISCOVERY", raising=False)
    base, _ = o.probe("DeoShop")
    assert base is None and not any("192.168" in c for c in calls)
    monkeypatch.setenv("ROOT_LAN_DISCOVERY", "1")
    base, why = o.probe("DeoShop")
    assert base == "http://192.168.1.169:5009" and why == "ok"


def test_dee_clones_per_step_reclaim_and_rearrange(tmp_path):
    o, _ = orch(tmp_path)
    task = o.new_task('demo')
    a = o.step(task, 'DeoShop', 'find flip', 'running', 30)
    b = o.step(task, 'PocketProRE', 'check home', 'done', 100)
    assert a['clone_id'] != b['clone_id']
    assert a['resources'] == 'active' and not a['reclaimed']
    assert b['resources'] == 'reclaimed' and b['reclaimed']
    assert 'clone' not in b['plain'] and 'checklist' not in b['plain']  # metadata, not thread dump (2026-12-27)
    assert '◉ Dee' in b['plain'] and '%' in b['plain'] and 'T+' in b['plain']
    o.finish(task, 'done')
    # Finished task: no clone left running/active, all reclaimed.
    assert all(s['reclaimed'] and s['resources'] == 'reclaimed'
               and s['status'] == 'done' for s in task['steps'])
    assert all(c['resources'] == 'reclaimed' for c in task['clones'])
    assert task['resources_reclaimed'] == 2

def test_talk_general_chat_reaches_orchestrator_not_canned():
    # Denise conversation regression: UI Send -> /talk general text
    # must reach Dee orchestrator/LLM chain, never canned snapshot.
    from app import create_app
    client = create_app().test_client()
    j = client.post('/api/concierge/talk',
                    json={'text': 'What can you do?'}).get_json()
    assert 'Say snapshot for dojo builds' not in j['reply']
    assert j['emotion']['emotion'] == 'curious'
    assert all(s.get('reclaimed', True) for s in j['steps'])
