"""Simple boot path guards (rollback rebuild 2026-12-24).

The old boot layer blocked Deo repeatedly: dockerignore whitelist
gate, compileall preflight, source-hash cache-bust, diverged-copy
hard fail. These tests pin the go-around: warn-only local state,
Docker Compose builds, /health identity proves boot, network link
first. Dynamic counts only.
"""
import pathlib, re, subprocess

ROOT = pathlib.Path(__file__).resolve().parents[1]
START = (ROOT / "start.sh").read_text(encoding="utf-8")

def test_start_sh_parses_and_shebang_exact():
    assert START.splitlines()[0] == "#!/usr/bin/env bash"
    assert subprocess.run(["bash", "-n", str(ROOT / "start.sh")]).returncode == 0

def test_no_blocking_gates():
    for banned in ("whitelist exact", "is not the PocketProRoot whitelist",
                   "APP_SOURCE_HASH", "compileall -f", "diverged (ahead"):
        assert banned not in START, banned
    assert "warning only, boot continues" in START

def test_network_link_before_local_and_never_localhost():
    assert START.index("Network (WiFi") < START.index("Local:")
    assert "localhost" not in START
    assert "127.0.0.1" in START

def test_health_identity_proves_boot():
    assert "/health" in START and "answered as PocketProRoot" in START
    assert "logs --tail" in START  # failure names why, plainly

def test_verbose_steps_and_options():
    for opt in ("--build", "--fresh", "--test", "--down"):
        assert opt in START
    assert "[step ${STEP}/${TOTAL}]" in START

def test_venv_ignored_and_boot_files_lf():
    gi = (ROOT / ".gitignore").read_text()
    assert "venv/" in gi
    ga = (ROOT / ".gitattributes").read_text()
    for name in ("start.sh", ".dockerignore", "Dockerfile"):
        assert f"{name} text eol=lf" in ga

def test_compose_and_dockerfile_have_no_cache_bust_gate():
    assert "APP_SOURCE_HASH" not in (ROOT / "docker-compose.yml").read_text()
    assert "compileall" not in (ROOT / "Dockerfile").read_text().replace(
        "# No compileall gate", "")

def test_boot_is_simple():
    # Rolled back from 643 lines; keep it small enough to read whole.
    assert len(START.splitlines()) < 200
