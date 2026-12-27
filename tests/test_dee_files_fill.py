"""Dee search-online-fill-document + add/edit/delete local files
(Deo 2026-12-22), transparent IO: D: allowlist only, never Windows
system, plan first, confirm before change, backup + ledger + undo,
inference on every reply."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.services.root_admin import RootAdmin
from app.services.concierge_comms import ConciergeComms
from app.services.concierge_orchestrator import Orchestrator


def orch(tmp_path, fetcher=None):
    proj = tmp_path / "Proj"; proj.mkdir(exist_ok=True)
    admin = RootAdmin(registry=[{"name": "Proj", "repo": "x/Proj",
                                 "path": str(proj), "main": "abc"}],
                      data_dir=str(tmp_path / "data"))
    return Orchestrator(admin, ConciergeComms(data_dir=str(tmp_path / "data")),
                        fetcher=fetcher), proj


def test_add_edit_delete_via_chat_confirm_backup_ledger_undo(tmp_path):
    o, proj = orch(tmp_path)
    # add: plan first, nothing touched without confirm
    t = o.ask("add file notes.md in Proj: hello dee")
    assert t["status"] == "awaiting-confirm" and t["always_infers"]
    assert not (proj / "notes.md").exists()
    t = o.ask("confirm add file notes.md in Proj: hello dee")
    assert t["status"] == "done" and (proj / "notes.md").read_text() == "hello dee"
    assert t["backup_id"] and t["inference"] and not t["inference"].startswith("I infer")
    # edit
    t = o.ask("confirm edit file notes.md in Proj: edited by dee")
    assert (proj / "notes.md").read_text() == "edited by dee"
    edit_backup = t["backup_id"]
    # undo edit restores prior content
    t = o.ask(f"undo {edit_backup} notes.md in Proj")
    assert (proj / "notes.md").read_text() == "hello dee"
    # delete: plan, confirm, gone, undo restores
    t = o.ask("delete file notes.md in Proj")
    assert t["status"] == "awaiting-confirm" and (proj / "notes.md").exists()
    t = o.ask("confirm delete file notes.md in Proj")
    assert t["status"] == "done" and not (proj / "notes.md").exists()
    t = o.ask(f"undo {t['backup_id']} notes.md in Proj")
    assert (proj / "notes.md").read_text() == "hello dee"
    # ledger recorded every change with chain
    lines = open(o.admin.ledger_path).read().strip().splitlines()
    assert len(lines) >= 5 and all('"chain"' in ln for ln in lines)


def test_windows_system_and_escape_refused_nothing_touched(tmp_path):
    o, proj = orch(tmp_path)
    for text in ("confirm add file C:/Windows/System32/evil.txt in Proj: x",
                 "confirm delete file ../../etc/passwd in Proj",
                 "confirm edit file .env in Proj: SECRET=1"):
        t = o.ask(text)
        assert t["status"] == "blocked", text
        assert "Nothing touched" in t["reply"] or "refused" in t["reply"].lower()
        assert t["always_infers"] is True
    # folder delete refused
    (proj / "subdir").mkdir()
    t = o.ask("confirm delete file subdir in Proj")
    assert t["status"] == "blocked" and (proj / "subdir").exists()


def _fake_fetch(url):
    if "trending/rss" in url:
        return "<rss><channel><item><title>Queens housing</title></item></channel></rss>"
    return ('<a class="result__a" href="https://example.org/queens">'
            "Queens housing guide</a>")


def test_search_online_fill_document_preview_then_confirm(tmp_path):
    o, proj = orch(tmp_path, fetcher=_fake_fetch)
    t = o.ask("search online for queens housing and fill document "
              "research.md in Proj")
    assert t["status"] == "awaiting-confirm"
    assert "Preview" in t["reply"] and "Queens housing guide" in t["reply"]
    assert not (proj / "research.md").exists()  # nothing touched yet
    t = o.ask("confirm search online for queens housing and fill "
              "document research.md in Proj")
    assert t["status"] == "done" and t["always_infers"]
    body = (proj / "research.md").read_text()
    assert "Queens housing guide" in body and "example.org" in body
    assert "nothing invented" in body
    # undo restores pre-fill (empty) backup
    t2 = o.ask(f"undo {t['backup_id']} research.md in Proj")
    assert (proj / "research.md").read_text() == ""


def test_fill_honest_none_never_faked(tmp_path):
    def dead(url):
        raise OSError("no internet")
    o, proj = orch(tmp_path, fetcher=dead)
    t = o.ask("confirm fill notes2.md in Proj from online search "
              "obscure topic xyz")
    body = (proj / "notes2.md").read_text()
    assert "nothing usable" in body and "no results faked" in body
    assert t["always_infers"] is True
