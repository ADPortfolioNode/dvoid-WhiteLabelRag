"""Guard: every Python file in the app must compile.

2026-12-23: Deo's live build died at runtime with
``SyntaxError: unterminated string literal`` in app/main/routes.py
line 329 (local merge corruption; main blob was clean). Text-only
tests never compiled the tree, and the Docker build copied the
broken file straight into the image. This guard compiles every
*.py under the app dynamically (count from the real tree, never a
hardcoded literal), and the Dockerfile runs compileall at build
time so a broken file fails the build plainly instead of the
worker exiting after start.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {"__pycache__", ".venv", "venv", "node_modules", ".git"}


def _python_files():
    return sorted(
        p for p in ROOT.rglob("*.py")
        if not (set(p.relative_to(ROOT).parts) & SKIP_DIRS)
    )


def test_every_python_file_compiles():
    files = _python_files()
    assert files, "no Python files found — guard would prove nothing"
    broken = []
    for path in files:
        try:
            compile(path.read_text(encoding="utf-8"), str(path), "exec")
        except SyntaxError as exc:  # collect all, name every file
            broken.append(f"{path.relative_to(ROOT)}:{exc.lineno} {exc.msg}")
    assert not broken, "Python syntax errors:\n" + "\n".join(broken)


def test_routes_progress_line_intact():
    # The exact line from Deo's photo: the SSE progress yield must be
    # one intact f-string, not split across lines inside the literal.
    src = (ROOT / "app" / "main" / "routes.py").read_text(encoding="utf-8")
    assert "yield f\"event: progress\\ndata:" in src
    compile(src, "routes.py", "exec")


def test_dockerfile_compiles_at_build_time():
    dockerfile = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert "compileall" in dockerfile
    # compile check must run after the app code is copied in
    assert dockerfile.index("COPY app") < dockerfile.index("compileall")
    # -f forces recompilation: a stale .pyc must never be trusted
    # (Deo live 2026-12-23: preflight compileall without -f skipped
    # corrupted routes.py via matching pyc mtime+size, Docker
    # compileall fresh failed the same file, COPY app CACHED
    # because the corrupted app was unchanged since last build).
    assert "compileall -f" in dockerfile


def test_start_preflight_forces_compile_and_names_dirty_files():
    start = (ROOT / "start.sh").read_text(encoding="utf-8")
    assert "compileall -f -q app run.py" in start
    assert "stale .pyc never trusted" in start
    # "1 file changed" hid that the changed file WAS routes.py
    assert 'say "  changed: ${line}"' in start
