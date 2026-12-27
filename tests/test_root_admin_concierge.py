import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import pytest
from app.services.root_admin import RootAdmin
from app.services.concierge_comms import ConciergeComms

def admin(tmp_path):
    proj = tmp_path / "Proj"; proj.mkdir()
    return RootAdmin(registry=[{"name": "Proj", "repo": "x/Proj", "path": str(proj), "main": "abc"}],
                     data_dir=str(tmp_path / "data")), proj

def test_allowlist_escape_refused(tmp_path):
    a, _ = admin(tmp_path)
    with pytest.raises(PermissionError):
        a.resolve("Proj", "../outside.txt")
    with pytest.raises(PermissionError):
        a.resolve("Nope", "x.txt")
    with pytest.raises(PermissionError):
        a.resolve("Proj", ".env")

def test_write_backup_ledger_undo(tmp_path):
    a, proj = admin(tmp_path)
    (proj / "f.txt").write_text("old")
    plan = a.plan_write("Proj", "f.txt", "new")
    assert plan["confirm_required"] and plan["hash_before"] != plan["hash_after"]
    assert a.write("Proj", "f.txt", "new")["ok"] is False  # no confirm, no write
    assert (proj / "f.txt").read_text() == "old"
    r = a.write("Proj", "f.txt", "new", confirmed=True)
    assert r["ok"] and (proj / "f.txt").read_text() == "new"
    assert os.path.exists(a.ledger_path)
    a.undo(r["backup_id"], "Proj", "f.txt")
    assert (proj / "f.txt").read_text() == "old"

def test_elevation_never_silent(tmp_path):
    a, _ = admin(tmp_path)
    assert a.elevation("install")["silent_admin"] is False
    assert a.elevation("whatever")["ok"] is False

def test_snapshot_pm(tmp_path):
    a, _ = admin(tmp_path)
    s = a.snapshot()
    assert s["projects"][0]["repo"] == "x/Proj" and "denise" in s["projects"][0]

def test_comms_thread_steps_handoff(tmp_path):
    c = ConciergeComms(data_dir=str(tmp_path))
    c.register("DeoShop", port=3009); c.heartbeat("DeoShop")
    t = c.open_thread("Flip check")
    s = c.step(t["thread_id"], "DeoShop concierge", "checked products", "done")
    assert "Step 1" in s["plain"]
    c.message(t["thread_id"], "DeoShop concierge", "ready", to="DeoistHost (Dee)")
    c.handoff(t["thread_id"], "DeoShop concierge", "DeoistHost (Dee)", "your turn")
    b = c.board()
    assert b["concierges"][0]["status"] == "online"
    assert b["threads"][0]["steps"] == 2

def test_concierge_home_is_main_io():
    html = open(os.path.join(os.path.dirname(__file__), "..", "app", "templates", "concierge.html")).read()
    for needle in ("DeoistHost (Dee) thread", "Dojo builds PM snapshot", "Confirm write", "Undo last write", "no hidden"):
        assert needle in html
    routes = open(os.path.join(os.path.dirname(__file__), "..", "app", "main", "routes.py")).read()
    assert "render_template('concierge.html')" in routes and "/classic" in routes


def test_deoisthost_dee_identity_everywhere(tmp_path):
    from app.services.concierge_comms import HOST_NAME, HOST_SHORT, HOST_LABEL
    assert (HOST_NAME, HOST_SHORT, HOST_LABEL) == ("DeoistHost", "Dee", "DeoistHost (Dee)")
    b = ConciergeComms(data_dir=str(tmp_path)).board()
    assert b["host"] == "DeoistHost" and b["host_short"] == "Dee" and b["app"] == "PocketProRoot"
    base = os.path.join(os.path.dirname(__file__), "..")
    html = open(os.path.join(base, "app", "templates", "concierge.html")).read()
    for needle in ("<title>PocketProRoot — DeoistHost (Dee)</title>", "<h1>DeoistHost (Dee)</h1>",
                   "Talk to Dee", "Dee board", "Hey Deo — I'm Dee, DeoistHost, and I AM PocketProRoot",
                   "Dee listening", "Dee here. Pick a document"):
        assert needle in html, needle
    assert "Root concierge:" not in html and "Step: Root concierge" not in html
    for rel in ("app/main/routes.py", "app/services/concierge_orchestrator.py",
                "docs/CONCIERGE_COMMS.md", "docs/CONCIERGE_ADAPTER.md",
                "scripts/concierge_comms_port.py"):
        text = open(os.path.join(base, rel)).read()
        assert "DeoistHost (Dee)" in text and "Root concierge" not in text.replace("PocketProRoot concierge",""), rel
