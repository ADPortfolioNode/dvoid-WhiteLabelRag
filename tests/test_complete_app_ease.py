"""Complete-the-app batch (Deo 2026-12-23): ease of use priority,
less is more, form follows function. ADD-proof embedded, Dee memory
persisted, broken doors deleted, one next step."""
import os
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent

def test_add_proof_pillar_and_focus_recovery(tmp_path, monkeypatch):
    monkeypatch.setenv("ROOT_ADMIN_DATA", str(tmp_path))
    from app.services import focus
    from app.services.design_pillars import pillar_ids
    assert "add-proof" in pillar_ids()
    focus.record("start DeoShop", "plan shown", "say confirm")
    assert "start DeoShop" in focus.where_am_i()
    assert "say confirm" in focus.where_am_i()
    focus.park("check the game score")
    assert focus.load()["parked"] == ["check the game score"]
    assert focus.goal_completion()["percent"] == 0

def test_confirm_resumes_and_where_park(tmp_path, monkeypatch):
    monkeypatch.setenv("ROOT_ADMIN_DATA", str(tmp_path))
    from app.services.concierge_orchestrator import Orchestrator
    from app.services.concierge_comms import ConciergeComms
    from app.services.root_admin import RootAdmin
    proj = tmp_path / "PocketProRoot"; proj.mkdir()
    admin = RootAdmin(data_dir=str(tmp_path / "data"), registry=[
        {"name": "PocketProRoot", "repo": "x", "path": str(proj), "main": "x"},
        {"name": "DeoShop", "repo": "x", "path": str(tmp_path / "nope"), "main": "x"}])
    o = Orchestrator(admin, ConciergeComms(data_dir=str(tmp_path / "data")))
    r = o.ask("start DeoShop")
    assert r["status"] == "awaiting-confirm" and r["next_step"]
    r = o.ask("yes")  # typed confirm resumes; missing folder = plain
    assert "not found" in r["reply"] or "Plain" in r["reply"]
    assert o.ask("park: call the bank")["reply"].startswith("Parked:")
    assert "call the bank" in o.ask("parked")["reply"]
    assert "Welcome back" in o.ask("where am i")["reply"] or "main thread" in o.ask("where am i")["reply"]
    assert "Here they are, Deo" in o.ask("list files")["reply"]  # fluid self-map

def test_persist_one_worker_no_key_boot_broken_doors_gone():
    compose = (ROOT / "docker-compose.yml").read_text()
    assert "root_admin_data:/app/data/root-admin" in compose
    assert "WORKERS=${WORKERS:-1}" in compose and "nginx" not in compose.lower()
    assert "ENV WORKERS=1" in (ROOT / "Dockerfile").read_text()
    start = (ROOT / "start.sh").read_text()
    assert "Dee boots no-key and says so plainly" in start  # rollback boot wording 2026-12-24
    assert "--nginx" not in start
    assert not (ROOT / "run_stable.py").exists()
    assert not (ROOT / "docker-compose.dev.yml").exists()
    assert (ROOT / "README.md").exists() and (ROOT / ".gitignore").exists()
    assert "data/" in (ROOT / ".gitignore").read_text()

def test_home_less_is_more_goal_sends_thinking_clears(client):
    home = client.get("/").get_data(as_text=True)
    assert "card secondary" in home and "tap to open" in home
    assert "thinking.remove()" in home
    assert "document.getElementById('send').click()" in home
    assert "where am i" in home and "park:" in home
    assert ":focus-visible" in home and "Skip to Chat with Dee" in home

def test_api_404_is_dee_plain_with_inference(client):
    r = client.get("/api/nope")
    assert r.status_code == 404
    body = r.get_json()
    assert body["new_info"] is False and body["inference"] == ""  # no declared inference
    assert r.headers.get("X-Content-Type-Options") == "nosniff"
