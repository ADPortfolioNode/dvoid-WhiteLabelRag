"""PocketPro port-conflict standard tests for start.sh.

Plain-words contract: bind-tested ports, busy bumps +1 and stops
nothing else, invalid/untestable refused plainly, identity check
names PocketProRoot, compose project pinned, .env parsed not run.
"""
import json
import os
import socket
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RESOLVER = ROOT / "scripts" / "resolve_host_ports.sh"
START = ROOT / "start.sh"
COMPOSE = ROOT / "docker-compose.yml"


def run_resolver(script, env_extra=None, path=None):
    env = dict(os.environ)
    # Keep docker out of the way: a stub that reports no containers.
    env.pop("PORT", None)
    env.pop("COMPOSE_PROFILES", None)
    if env_extra:
        env.update(env_extra)
    if path is not None:
        env["PATH"] = path
    return subprocess.run(
        ["/bin/bash", "-c", f'. "{RESOLVER}"; {script}'],
        capture_output=True, text=True, env=env, timeout=60,
    )


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def test_free_preset_port_is_kept():
    port = free_port()
    r = run_resolver(
        'resolve_compose_host_port PORT 5000 "the app" && echo "GOT=$PORT"',
        {"PORT": str(port)},
    )
    assert r.returncode == 0, r.stderr
    assert f"GOT={port}" in r.stdout


def test_busy_port_bumps_and_stops_nothing():
    holder = socket.socket()
    holder.bind(("0.0.0.0", 0))
    holder.listen(1)
    port = holder.getsockname()[1]
    try:
        r = run_resolver(
            'resolve_compose_host_port PORT 5000 "the app" && echo "GOT=$PORT"',
            {"PORT": str(port)},
        )
        assert r.returncode == 0, r.stderr
        assert f"GOT={port + 1}" in r.stdout
        assert "is busy" in r.stderr
        assert "Nothing else was stopped" in r.stderr
        # The foreign holder is untouched and still listening.
        holder.settimeout(2)
        assert holder.getsockname()[1] == port
    finally:
        holder.close()


def test_invalid_preset_port_refused_plainly():
    for bad in ("abc", "0", "70000", "-1"):
        r = run_resolver(
            'resolve_compose_host_port PORT 5000 "the app"',
            {"PORT": bad},
        )
        assert r.returncode != 0
        assert "not a usable port number" in r.stderr


def test_untestable_port_refused_not_guessed(tmp_path):
    # PATH with no python/ss/netstat/docker: resolver must refuse.
    empty = tmp_path / "emptybin"
    empty.mkdir()
    r = run_resolver(
        'resolve_compose_host_port PORT 5000 "the app"',
        {"PORT": str(free_port())},
        path=str(empty),
    )
    assert r.returncode != 0
    assert "Refusing to guess" in r.stderr


def _serve(body):
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            data = body.encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *a):
            pass

    srv = HTTPServer(("127.0.0.1", 0), H)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv, srv.server_address[1]


def test_identity_check_names_pocketproroot():
    srv, port = _serve(json.dumps({"status": "ok", "app": "PocketProRoot"}))
    try:
        r = run_resolver(f"check_app_identity {port}")
        assert r.returncode == 0, r.stderr
    finally:
        srv.shutdown()


def test_identity_check_rejects_foreign_app():
    srv, port = _serve(json.dumps({"status": "ok", "app": "SomeOtherApp"}))
    try:
        r = run_resolver(f"check_app_identity {port}")
        assert r.returncode != 0
        assert "did not identify itself as PocketProRoot" in r.stderr
    finally:
        srv.shutdown()


def test_health_endpoint_identifies_app(app):
    client = app.test_client()
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["status"] == "ok"
    assert data["app"] == "PocketProRoot"


def test_compose_project_pinned_no_broken_nginx_door():
    # Complete-app batch: nginx profile mounted missing nginx/ conf —
    # a broken door. Deleted; loopback-only single service remains.
    text = COMPOSE.read_text()
    assert text.startswith("name: pocketproroot")
    assert "nginx" not in text.lower()
    assert "root_admin_data:/app/data/root-admin" in text


def test_start_sh_never_removes_orphans_or_sources_env():
    text = START.read_text()
    assert "--remove-orphans" not in text
    assert ". ./.env" not in text
    assert 'COMPOSE_PROJECT="pocketproroot"' in text
    assert "check_app_identity" in text


def test_loopback_only_holder_bumps():
    # Compose publishes 0.0.0.0; a holder on 127.0.0.1 only must
    # still read busy (both wildcard and loopback are bind-tested).
    holder = socket.socket()
    holder.bind(("127.0.0.1", 0))
    holder.listen(1)
    port = holder.getsockname()[1]
    try:
        r = run_resolver(
            'resolve_compose_host_port PORT 5000 "the app" && echo "GOT=$PORT"',
            {"PORT": str(port)},
        )
        assert r.returncode == 0, r.stderr
        assert f"GOT={port + 1}" in r.stdout
        assert "is busy" in r.stderr
    finally:
        holder.close()


def test_windows_python_stub_is_skipped(tmp_path):
    # A python3 that hangs/fails (Microsoft Store stub) must never be
    # trusted: candidates are proven with a bounded real run, py/python
    # before python3.
    import shutil, stat
    bindir = tmp_path / "bin"
    bindir.mkdir()
    stub = bindir / "python3"
    stub.write_text("#!/bin/sh\nsleep 30\n")
    stub.chmod(stub.stat().st_mode | stat.S_IEXEC)
    real = shutil.which("python3")
    (bindir / "python").symlink_to(real)
    port = free_port()
    r = run_resolver(
        'resolve_compose_host_port PORT 5000 "the app" && echo "GOT=$PORT"',
        {"PORT": str(port)},
        path=f"{bindir}:{os.environ['PATH']}",
    )
    assert r.returncode == 0, r.stderr
    assert f"GOT={port}" in r.stdout


def test_start_sh_port_standard_shape():
    start = START.read_text()
    resolver = RESOLVER.read_text()
    # Both binds probed; stub-safe proven Python; bounded waits.
    assert 'for host in ("0.0.0.0", "127.0.0.1", "::1")' in resolver
    assert "for cand in py python python3" in resolver
    assert "wlr_run_bounded" in resolver and "wlr_run_bounded" in start
    # Build separate, before the final resolve; re-resolve before up.
    assert start.index("compose_cmd build") < start.index("resolve_compose_host_ports")
    # Compose-up +1 retry on port-allocated, bounded, plain busy words.
    assert "port is already allocated" in start
    assert "attempt" in start and "is busy — using" in start


def test_network_wifi_link_primary_local_second():
    # Deo 2026-12-23: "Links should always be for network as we
    # share via wifi" — supersedes the 2026-12-19 localhost-only
    # removal for Root's own start (next-touch standard, all builds).
    start = START.read_text()
    compose = COMPOSE.read_text()
    assert '"0.0.0.0:${PORT:-5000}:5000"' in compose
    assert "network link (share via WiFi)" in start
    assert "detect_lan_ip" in start and "LAN_IP" in start
    # Network printed before local; never localhost, never fake.
    assert start.index("Dee network link") < start.index("Dee local link")
    assert "not available (no LAN address found" in start
    assert "Anyone on this WiFi can open Dee" in start
    assert "http://localhost" not in start
    assert not (ROOT / "docker-compose.dev.yml").exists()
    assert not (ROOT / "run_stable.py").exists()
    assert not (ROOT / "scripts" / "wifi_link.sh").exists()


def test_start_sh_is_verbose_every_step():
    # Deo 2026-12-22: "Make start verbose so we know whats going on"
    # after PowerShell ./start.sh silently did nothing and an old
    # server kept answering on 5001.
    text = START.read_text()
    for phrase in (
        "verbose, every step printed",
        "[step ${STEP_NO}/${TOTAL_STEPS}]",
        "Checking pull state",
        "BEHIND origin/main",
        "Checking for an old server already answering",
        "OLD PocketProRoot already answering",
        "Checking Docker",
        "Checking settings (.env) — values are never printed",
        "Building the image (cached layers reused",
        "Building the image from scratch (--fresh/--no-cache",
        "✓ Build finished in",
        "Stopping our own old containers",
        "Choosing a free port and starting the server",
        "Waiting for the server to start",
        "Health check ${i}/${max_checks}",
        "identity checked",
        "Checking this copy parses (shebang + Python compile)",
        "git restore --source=origin/main -- start.sh app/main/routes.py",
        "Ready — open these links",
        "Dee network link (share via WiFi)",
        "Dee local link (this computer)",
        "http://127.0.0.1:${port}/classic",
        "hard-refresh (Ctrl+F5)",
        "FAILED at step",
        "PowerShell cannot run ./start.sh",
    ):
        assert phrase in text, phrase
    resolver = RESOLVER.read_text()
    assert "Checking port ${port}" in resolver
    assert "is free — using it" in resolver
    assert "holder identity" in resolver


def test_start_ps1_wrapper_for_powershell():
    ps1 = (ROOT / "start.ps1").read_text()
    assert "does not run in PowerShell" in ps1
    assert "Git Bash" in ps1
    assert "./start.sh" in ps1
    assert "FAILED" in ps1


def test_build_is_cached_fast_fresh_is_opt_in_slow():
    # Deo 2026-12-22 photo: ./start.sh --build forced --no-cache,
    # apt-get alone 448s, step 6/10 timed out at 30 minutes.
    # --build must be the FAST cached path; --no-cache only on
    # explicit --fresh/--no-cache.
    text = START.read_text()
    assert "--build|--rebuild) BUILD=true" in text
    assert "--fresh|--no-cache) FRESH=true" in text
    cached = text.index('step "Building the image (cached layers reused')
    fresh = text.index('step "Building the image from scratch')
    assert "compose_cmd build --no-cache" in text[fresh:cached]
    assert "--no-cache" not in text[cached:text.index("step \"Stopping our own", cached)]
    assert "DOCKER_BUILDKIT=1" in text
    assert "rebuild only if" in text and "SLOW" in text


def test_dockerfile_cache_mounts_and_dockerignore():
    dockerfile = (ROOT / "Dockerfile").read_text()
    assert dockerfile.startswith("# syntax=docker/dockerfile:1")
    assert "--mount=type=cache,target=/var/cache/apt" in dockerfile
    assert "--mount=type=cache,target=/root/.cache/pip" in dockerfile
    assert "pip install --no-cache-dir" not in dockerfile
    ignore = (ROOT / ".dockerignore").read_text()
    # Whitelist (2026-12-23 photo: 1.63GB context, 17504s transfer
    # under the old blacklist): ignore everything, allow app code.
    lines = ignore.splitlines()
    assert lines.index("*") < lines.index("!app/**")
    # Canonical whitelist: parent dir re-included itself (!app)
    # and contents (!app/**); pyc excluded after, last line wins.
    for entry in ("!app", "!app/**", "!scripts", "!scripts/**",
                  "!docs", "!docs/**", "!run.py", "!requirements.txt",
                  "**/*.pyc"):
        assert entry in lines, entry
    assert lines.index("!app/**") < lines.index("**/*.pyc")
    assert not any(l.startswith("COPY . .") for l in dockerfile.splitlines())
    assert "COPY app ./app" in dockerfile


def test_boot_fast_no_torch_smart_skip_no_rebuild_default():
    # Deo 2026-12-23: hours to boot — context 1.63GB/17504s,
    # apt 1483s, pip 3702s downloading torch 547MB.
    req = (ROOT / "requirements.txt").read_text()
    code = [l.split("#")[0].strip() for l in req.splitlines()]
    for heavy in ("sentence-transformers", "pytest", "factory-boy", "redis"):
        assert not any(l.startswith(heavy) for l in code), heavy
    dev = (ROOT / "requirements-dev.txt").read_text()
    assert "pytest" in dev and "factory-boy" in dev
    text = START.read_text()
    assert "start WITHOUT rebuilding" in text
    assert "image already built from this exact copy" in text
    assert "org.opencontainers.image.revision" in text
    dockerfile = (ROOT / "Dockerfile").read_text()
    assert "ARG GIT_SHA" in dockerfile
    assert "ENV WORKERS=1" in dockerfile
    assert "--no-install-recommends" in dockerfile
    compose = (ROOT / "docker-compose.yml").read_text()
    assert "GIT_SHA: ${GIT_SHA:-unknown}" in compose
    assert "WORKERS=${WORKERS:-1}" in compose


def test_every_shell_script_parses_and_start_has_clean_shebang():
    # Regression 2026-12-23: complete-app batch deleted the nginx
    # profile but left an empty `if ...; then fi` in start.sh — bash
    # syntax error on Deo's machine, yet text-only tests passed.
    # Every shell script must parse; start.sh line 1 exact shebang.
    import shutil
    bash = shutil.which("bash") or "/bin/bash"
    scripts = sorted(
        p for p in ROOT.rglob("*.sh")
        if ".venv" not in p.parts and "node_modules" not in p.parts
    )
    assert scripts, "no shell scripts found"
    for script in scripts:
        r = subprocess.run([bash, "-n", str(script)],
                           capture_output=True, text=True, timeout=30)
        assert r.returncode == 0, f"{script}: {r.stderr}"
    first = START.read_text().splitlines()[0]
    assert first == "#!/usr/bin/env bash"
    assert "nginx" not in START.read_text().lower()


def test_identity_check_rejects_health_ok_home_foreign():
    # Health names PocketProRoot but home is a foreign page: refuse.
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            body = (json.dumps({"status": "ok", "app": "PocketProRoot"})
                    if self.path == "/health" else "<html>Other</html>")
            data = body.encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        def log_message(self, *a):
            pass
    srv = HTTPServer(("127.0.0.1", 0), H)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        r = run_resolver(f"check_app_identity {srv.server_address[1]}")
        assert r.returncode != 0
        assert "home page did not" in r.stderr
    finally:
        srv.shutdown()


def test_diverged_copy_refused_and_network_links_complete():
    # Deo live: local copy ahead 14 + behind main booted corrupted
    # files. Diverged must fail plainly before build; ahead warns.
    text = START.read_text()
    assert "diverged (ahead ${ahead}, behind ${behind})" in text
    assert "starting local commits, not main" in text
    assert 'print_pull_state "${DOWN}"' in text
    assert "Classic network: http://${lan_ip}:${port}/classic" in text
    assert "Health network:  http://${lan_ip}:${port}/health" in text
    assert "ipconfig.exe" in text and "WSL" in text
    readme = (ROOT / "README.md").read_text()
    assert readme.index("network WiFi link first") < readme.index("127.0.0.1 local link is")
    assert "Diverged / corrupted copy" in readme
    ps1 = (ROOT / "start.ps1").read_text()
    assert 'cd "$1" && shift' in ps1 and './start.sh "$@"' in ps1


def test_dockerignore_validated_and_copy_cache_busted_by_source_hash():
    # Deo live 2026-12-23 23:51: clean routes, preflight passed,
    # .dockerignore locally modified, context 741B, COPY app CACHED
    # poisoned corrupted layer, Docker compileall routes.py:329.
    text = START.read_text()
    assert ".dockerignore whitelist exact" in text
    assert "git restore --source=origin/main -- .dockerignore" in text
    assert "APP_SOURCE_HASH" in text and "hashlib.sha256" in text
    dockerfile = (ROOT / "Dockerfile").read_text()
    # ARG+LABEL must come BEFORE COPY app or it cannot bust it.
    assert dockerfile.index("ARG APP_SOURCE_HASH") < dockerfile.index("COPY app ./app")
    assert "pocketproroot.app.source.hash=$APP_SOURCE_HASH" in dockerfile
    compose = (ROOT / "docker-compose.yml").read_text()
    assert "APP_SOURCE_HASH: ${APP_SOURCE_HASH:-unknown}" in compose



def test_dockerignore_crlf_bom_windows_checkout_passes_preflight(tmp_path):
    # Deo live 2026-12-24: restored .dockerignore + pulled main
    # 9118714, step 6 still failed "' is not the PocketProRoot
    # whitelist" — Windows checkout CRLF endings kept a trailing CR
    # on every line read, and the CR overwrote the error prefix.
    # A clean file with CRLF/BOM must pass; only content fails.
    import shutil
    import sys
    app = tmp_path / "app"
    shutil.copytree(
        ROOT, app,
        ignore=shutil.ignore_patterns(
            ".env", "venv", "chromadb_data", "uploads", "data",
            "__pycache__", ".pytest_cache"),
    )
    ignore = app / ".dockerignore"
    ignore.write_bytes(
        b"\xef\xbb\xbf" + ignore.read_bytes().replace(b"\n", b"\r\n"))
    stub = tmp_path / "bin"
    stub.mkdir()
    server = tmp_path / "stub_server.py"
    server.write_text(
        "import os, threading\n"
        "from http.server import BaseHTTPRequestHandler, HTTPServer\n"
        "class H(BaseHTTPRequestHandler):\n"
        "    def do_GET(self):\n"
        "        self.send_response(200); self.end_headers()\n"
        "        self.wfile.write(b'{\"app\": \"PocketProRoot\"} PocketProRoot')\n"
        "    def log_message(self, *a): pass\n"
        "srv = HTTPServer(('0.0.0.0', int(os.environ.get('PORT', '5000'))), H)\n"
        "threading.Timer(25, srv.shutdown).start()\n"
        "srv.serve_forever()\n"
    )
    docker = stub / "docker"
    docker.write_text(
        f"#!{sys.executable}\n"
        "import os, subprocess, sys\n"
        "args = sys.argv[1:]\n"
        "if args[:1] == ['ps']:\n    print('Up 1 minute')\n"
        "elif args[:1] == ['inspect']:\n    print('healthy')\n"
        "elif 'up' in args:\n"
        f"    subprocess.Popen([sys.executable, {str(server)!r}],"
        " stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)\n"
    )
    docker.chmod(0o755)
    env = dict(os.environ)
    env["PATH"] = f"{stub}:{env['PATH']}"
    out = subprocess.run(
        ["/bin/bash", "./start.sh", "--build"], cwd=app, env=env,
        capture_output=True, text=True, timeout=180,
    )
    combined = out.stdout + out.stderr
    assert ".dockerignore whitelist exact" in combined, combined
    assert "Every Python file compiles" in combined, combined
    assert "is not the PocketProRoot whitelist" not in combined
    assert "PocketProRoot Started Successfully" in combined, combined
