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
    c.message(t["thread_id"], "DeoShop concierge", "ready", to="Root concierge")
    c.handoff(t["thread_id"], "DeoShop concierge", "Root concierge", "your turn")
    b = c.board()
    assert b["concierges"][0]["status"] == "online"
    assert b["threads"][0]["steps"] == 2

def test_concierge_home_is_main_io():
    html = open(os.path.join(os.path.dirname(__file__), "..", "app", "templates", "concierge.html")).read()
    for needle in ("Concierge thread", "Dojo builds PM snapshot", "Confirm write", "Undo last write", "no hidden"):
        assert needle in html
    routes = open(os.path.join(os.path.dirname(__file__), "..", "app", "main", "routes.py")).read()
    assert "render_template('concierge.html')" in routes and "/classic" in routes
