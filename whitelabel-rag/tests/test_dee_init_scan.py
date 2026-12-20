import os
import pytest
from app.services.root_admin import RootAdmin
from app.services.dee_init_scan import DeeInitScan


def _scan(tmp_path):
    proj = tmp_path / "DeoShop"; proj.mkdir()
    (proj / "README.md").write_text("shop docs")
    (proj / "hero.png").write_bytes(b"x" * 64)
    (proj / "copy.png").write_bytes(b"x" * 64)
    (proj / "start.sh").write_text("./start.sh")
    (proj / ".env").write_text("SECRET=never-read")
    admin = RootAdmin(registry=[{"name": "DeoShop", "repo": "x", "path": str(proj), "main": "0"}],
                      data_dir=str(tmp_path / "data"))
    return DeeInitScan(admin), proj


def test_dee_asks_when_not_learned(tmp_path):
    scan, _ = _scan(tmp_path)
    ask = scan.prompt()
    assert ask["ask"] is True and "init Dee scan" in ask["plain"]
    assert "no C:" in ask["plain"] and ask["memory"]["learned"] is False


def test_scan_needs_yes_and_is_read_only(tmp_path):
    scan, proj = _scan(tmp_path)
    assert scan.scan()["confirm_required"] is True
    before = sorted(os.listdir(proj))
    out = scan.scan(confirmed=True)
    assert out["ok"] and out["read_only"] and out["moves"] == 0
    assert sorted(os.listdir(proj)) == before  # nothing moved or deleted
    assert out["totals"]["files"] == 4  # .env never cataloged
    assert out["projects"][0]["categories"]["docs"] == 1
    assert out["duplicates"] == [] or out["duplicates"][0]["name"] in ("hero.png", "copy.png")
    assert out["proposal"]["approval_required"] is True
    assert scan.memory_status()["learned"] is True
    assert scan.prompt()["ask"] is False


def test_no_c_drive_or_system(tmp_path):
    admin = RootAdmin(registry=[{"name": "Bad", "repo": "x", "path": "C:/Windows", "main": "0"}],
                      data_dir=str(tmp_path / "data"))
    with pytest.raises(PermissionError):
        DeeInitScan(admin).scan(confirmed=True)


def test_home_asks_and_button():
    html = open(os.path.join(os.path.dirname(__file__), "..", "app", "templates", "concierge.html")).read()
    assert "Run init Dee scan" in html and "/api/concierge/init-scan" in html
