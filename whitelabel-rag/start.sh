#!/usr/bin/env bash
set -euo pipefail

# WhiteLabelRAG one-command startup (Docker Compose).
# Same pattern as the other projects: one command, persistent data
# (named volumes are never wiped by this script), silo-safe ports.
#
# Usage: ./start.sh [--build] [--fresh] [--no-build] [--test] [--down]
#   (default)  start WITHOUT rebuilding — seconds, not hours. This is
#              the normal command once the image exists.
#   --build    rebuild only if the code changed since the image was
#              built (image label vs this copy); otherwise skip and
#              start. Cached layers reused when it does build.
#   --fresh    SLOW from-scratch --no-cache rebuild (apt+pip all over,
#              can take 30+ minutes), then start. Only when the cached
#              image itself is suspected broken. --no-cache = same.
#   --rebuild  same as --build (cached)
#   --no-build start without building (same as the default, explicit)
#   --test     monitored startup: wait for /health and report PASS/FAIL
#   --down     stop the stack (data is kept in the named volumes)
#
# Run from the whitelabel-rag folder (where this file lives) in Git Bash.
# Needs Docker Desktop running and a .env file with GEMINI_API_KEY set.
# If port 5000 is held by another app, the host port bumps to 5001..5010
# and the app still starts; a stale WhiteLabelRAG container is stopped
# instead and the port is kept.
# The app is published on 0.0.0.0 and the network WiFi link is
# printed FIRST (Deo 2026-12-23: "Links should always be for
# network as we share via wifi"); the 127.0.0.1 local link is
# second. Anyone on the same WiFi can open Dee — share the link
# only on a network you trust.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Verbose by design (Deo 2026-12-22: "Make start verbose so we know
# whats going on"). Every step prints plainly BEFORE it runs and
# again when it finishes or fails, so a silent screen always means
# this script never ran (e.g. ./start.sh typed in PowerShell, which
# does not run shell scripts — use Git Bash, or .\start.ps1 there).
CURRENT_STEP="starting up"
START_SECONDS=${SECONDS}
STEP_NO=0
TOTAL_STEPS=11
step() {
    STEP_NO=$((STEP_NO + 1)); CURRENT_STEP="$1"
    echo ""
    echo "[step ${STEP_NO}/${TOTAL_STEPS}] $1"
}
say() { echo "  $1"; }
fail() {
    echo "" >&2
    echo "✗ FAILED at step ${STEP_NO}/${TOTAL_STEPS}: ${CURRENT_STEP}" >&2
    echo "  $1" >&2
    echo "  Nothing else was stopped. Fix the line above, then run ./start.sh --build (cached, fast) again in Git Bash." >&2
    exit 1
}
trap 'echo "" >&2; echo "✗ FAILED at step ${STEP_NO}/${TOTAL_STEPS}: ${CURRENT_STEP} (exit $?)" >&2; echo "  Nothing else was stopped. Run ./start.sh --build again in Git Bash and read the last step printed." >&2' ERR

echo "================================================="
echo "PocketProRoot start — verbose, every step printed"
echo "================================================="
echo "  Folder:  ${SCRIPT_DIR}"
echo "  Command: ./start.sh $*"
echo "  Shell:   ${SHELL:-bash} (Git Bash on Windows)"
echo "  If you see NO output at all, this script did not run:"
echo "  PowerShell cannot run ./start.sh — use Git Bash, or .\start.ps1 in PowerShell."

# shellcheck source=scripts/resolve_host_ports.sh
. "${SCRIPT_DIR}/scripts/resolve_host_ports.sh"

COMPOSE_FILE="docker-compose.yml"
COMPOSE_PROJECT="pocketproroot"
APP_CONTAINER="whitelabel-rag-app"
COMPOSE_CMD_ARRAY=()
COMPOSE_CMD=""

print_pull_state() {
    local allow_diverged="${1:-false}"
    step "Checking pull state (this script never pulls for you)"
    if ! command -v git >/dev/null 2>&1; then
        say "git not found — cannot tell whether this copy is up to date."
        say "In Git Bash run: git pull origin main   then ./start.sh --build"
        return 0
    fi
    local branch head origin counts behind ahead dirty
    branch="$(wlr_run_bounded 10 git rev-parse --abbrev-ref HEAD 2>/dev/null || true)"; [ -n "${branch}" ] || branch="unknown (not a git copy here)"
    head="$(wlr_run_bounded 10 git rev-parse --short HEAD 2>/dev/null || true)"; [ -n "${head}" ] || head="unknown"
    say "Branch: ${branch}   This copy: ${head}"
    dirty="$(wlr_run_bounded 10 git status --porcelain 2>/dev/null | wc -l | tr -d ' ' || true)"; [ -n "${dirty}" ] || dirty=0
    if [ "${dirty:-0}" -gt 0 ] 2>/dev/null; then
        say "Local changes: ${dirty} file(s) changed here (not pulled/pushed by start)."
        # Name them (Deo live 2026-12-23: "1 file changed" hid that
        # the changed file was the corrupted routes.py itself).
        wlr_run_bounded 10 git status --porcelain 2>/dev/null | head -n 20 | while IFS= read -r line; do
            say "  changed: ${line}"
        done || true
    else
        say "Local changes: none."
    fi
    origin="$(wlr_run_bounded 10 git rev-parse --short origin/main 2>/dev/null || true)"
    if [ -z "${origin}" ]; then
        say "origin/main: not fetched yet — run: git pull origin main"
        return 0
    fi
    say "origin/main (last fetched): ${origin}"
    counts="$(wlr_run_bounded 10 git rev-list --left-right --count HEAD...origin/main 2>/dev/null || echo '? ?')"
    ahead="$(echo "${counts}" | awk '{print $1}')"; behind="$(echo "${counts}" | awk '{print $2}')"
    if [ "${behind}" = "0" ] && [ "${ahead}" = "0" ]; then
        say "✓ Pull state: up to date with origin/main."
    elif [ "${behind}" != "0" ] && [ "${ahead}" = "0" ]; then
        say "⚠ Pull state: BEHIND origin/main by ${behind} commit(s) — you are starting an OLD copy."
        say "  Stop (Ctrl+C), run: git pull origin main   then ./start.sh --build"
    elif [ "${ahead}" != "0" ] && [ "${behind}" = "0" ]; then
        say "⚠ Pull state: ahead of origin/main by ${ahead} local commit(s) — starting local commits, not main."
        say "  If those are a corrupted local merge, restore clean files: git restore --source=origin/main -- start.sh app/main/routes.py"
    else
        say "✗ Pull state: diverged (ahead ${ahead}, behind ${behind}) — this copy is not main and may boot old/corrupted code."
        if [ "${allow_diverged}" = "true" ]; then
            say "  Continuing only because --down was asked."
        else
            fail "Fix the copy first, one line at a time: git restore --source=origin/main -- start.sh app/main/routes.py  then  git pull origin main  then  ./start.sh --build"
        fi
    fi
}

probe_old_server() {
    step "Checking for an old server already answering"
    local port body found=0
    for port in "${PORT:-5000}" 5000 5001; do
        case " ${found_ports:-} " in *" ${port} "*) continue ;; esac
        found_ports="${found_ports:-} ${port}"
        body="$(curl -s --connect-timeout 1 --max-time 2 "http://127.0.0.1:${port}/health" 2>/dev/null || true)"
        if [ -z "${body}" ]; then
            say "Port ${port}: nothing answering."
        elif echo "${body}" | grep -q PocketProRoot; then
            say "Port ${port}: OLD PocketProRoot already answering — the browser may be showing that old copy."
            say "  This start will stop our own containers and replace it; hard-refresh the browser after."
            found=1
        else
            say "Port ${port}: ANOTHER app answering (not PocketProRoot) — it will not be stopped; the port will bump."
            found=1
        fi
    done
    [ "${found}" -eq 0 ] && say "✓ No old server found."
    return 0
}

choose_compose_command() {
    # Prefer 'docker compose' (v2) but fall back to 'docker-compose' (v1).
    if wlr_run_bounded 15 docker compose version >/dev/null 2>&1; then
        COMPOSE_CMD_ARRAY=(docker compose -p "${COMPOSE_PROJECT}" -f "${COMPOSE_FILE}")
    elif command -v docker-compose >/dev/null 2>&1 && wlr_run_bounded 15 docker-compose version >/dev/null 2>&1; then
        COMPOSE_CMD_ARRAY=(docker-compose -p "${COMPOSE_PROJECT}" -f "${COMPOSE_FILE}")
    else
        echo "ERROR: Neither 'docker compose' nor 'docker-compose' is available." >&2
        echo "Install Docker Desktop (https://www.docker.com/products/docker-desktop) and make sure it is running." >&2
        exit 1
    fi
    COMPOSE_CMD="${COMPOSE_CMD_ARRAY[*]}"
    say "Docker Compose command: ${COMPOSE_CMD}"
}

compose_cmd() {
    if [ "${#COMPOSE_CMD_ARRAY[@]}" -eq 0 ]; then
        choose_compose_command
    fi
    "${COMPOSE_CMD_ARRAY[@]}" "$@"
}

check_docker() {
    step "Checking Docker"
    say "Looking for the docker command..."
    if ! command -v docker >/dev/null 2>&1; then
        echo "ERROR: 'docker' command not found." >&2
        echo "Install Docker Desktop (https://www.docker.com/products/docker-desktop) and restart your shell." >&2
        exit 1
    fi
    if ! wlr_run_bounded 15 docker info >/dev/null 2>&1; then
        echo "ERROR: Could not connect to the Docker daemon." >&2
        echo "Start Docker Desktop and wait for it to finish starting, then run ./start.sh again." >&2
        exit 1
    fi
    say "✓ Docker found and daemon is responsive."
}

check_env() {
    step "Checking settings (.env) — values are never printed"
    [ -f ../.env ] && say "Found ../.env" || say "No ../.env (fine if ./.env has the keys)"
    [ -f .env ] && say "Found ./.env" || say "No ./.env in this folder"
    # Load ../.env (repo root) then ./.env (whitelabel-rag, wins).
    # Last duplicate wins. A real shell value wins over files; a
    # placeholder shell value does not block a real file value.
    # Parse as plain KEY=VALUE, never source .env as shell code.
    local _shell_gemini="${GEMINI_API_KEY:-}" _shell_google="${GOOGLE_API_KEY:-}" _shell_groq="${GROQ_API_KEY:-}"
    _load_env_file() {
        [ -f "$1" ] || return 0
        local line key value
        while IFS= read -r line || [ -n "$line" ]; do
            line="$(printf '%s' "$line" | sed -e 's/^\xef\xbb\xbf//' -e 's/\r$//')"
            case "$line" in ''|'#'*) continue ;; export\ *) line="${line#export }" ;; esac
            case "$line" in *=*) ;; *) continue ;; esac
            key="$(printf '%s' "${line%%=*}" | tr -d ' \t\r')"
            value="$(printf '%s' "${line#*=}" | sed -e 's/^[ \t]*//' -e 's/[ \t]*$//' -e 's/\r$//')"
            case "$value" in \"*\") value="${value#\"}"; value="${value%\"}" ;; \'*\') value="${value#\'}"; value="${value%\'}" ;; esac
            case "$key" in ''|*[!A-Za-z0-9_]*) continue ;; esac
            export "${key}=${value}"
        done < "$1"
    }
    _load_env_file ../.env
    _load_env_file .env
    case "${_shell_gemini}" in ''|your-*|*-here|*placeholder*|*changeme*) ;; *) export GEMINI_API_KEY="${_shell_gemini}" ;; esac
    case "${_shell_google}" in ''|your-*|*-here|*placeholder*|*changeme*) ;; *) export GOOGLE_API_KEY="${_shell_google}" ;; esac
    case "${_shell_groq}" in ''|your-*|*-here|*placeholder*|*changeme*) ;; *) export GROQ_API_KEY="${_shell_groq}" ;; esac
    case "${GEMINI_API_KEY:-}" in your-*|*-here|*placeholder*|*changeme*) GEMINI_API_KEY="" ;; esac
    case "${GOOGLE_API_KEY:-}" in your-*|*-here|*placeholder*|*changeme*) GOOGLE_API_KEY="" ;; esac
    case "${GROQ_API_KEY:-}" in your-*|*-here|*placeholder*|*changeme*) GROQ_API_KEY="" ;; esac
    if [ -z "${GEMINI_API_KEY:-}" ] && [ -z "${GOOGLE_API_KEY:-}" ] && [ -z "${GROQ_API_KEY:-}" ] && [ -z "${OLLAMA_ENABLED:-}" ]; then
        say "⚠ No LLM configured yet (placeholder keys do not count) — starting anyway; Dee will guide setup."
        say "Add a real key to whitelabel-rag/.env when ready (never share it):"
        echo "       GEMINI_API_KEY=<your key>   # https://aistudio.google.com/app/apikey" >&2
        echo "  or   GROQ_API_KEY=<your key>" >&2
        echo "  or   OLLAMA_ENABLED=1" >&2
        return 0
    fi
    say "✓ LLM key source: $([ -n "${GEMINI_API_KEY:-}" ] && echo GEMINI_API_KEY || ([ -n "${GOOGLE_API_KEY:-}" ] && echo GOOGLE_API_KEY || ([ -n "${GROQ_API_KEY:-}" ] && echo GROQ_API_KEY || echo OLLAMA_ENABLED))) (value not shown)"
}

# Wait for the app container to be healthy (or at least Up), then for
# the HTTP health endpoint. Returns 0 on success, 1 on timeout/failure.
wait_for_app() {
    local port="$1" max_checks="${2:-36}" interval="${3:-5}"
    local i status health
    step "Waiting for the server to start (timeout $((max_checks * interval))s)"
    say "Container: ${APP_CONTAINER}   Port: ${port}"
    for i in $(seq 1 "${max_checks}"); do
        status=$(wlr_run_bounded 10 docker ps -a --filter "name=${APP_CONTAINER}" --format "{{.Status}}" 2>/dev/null | head -n1 || true)
        if echo "${status}" | grep -qE "Exited|Dead"; then
            echo "✗ ERROR: ${APP_CONTAINER} has exited unexpectedly." >&2
            echo "--- LOGS ---" >&2
            wlr_run_bounded 20 docker logs "${APP_CONTAINER}" --tail 100 >&2 || true
            return 1
        fi
        say "Check ${i}/${max_checks}: container status '${status:-not created yet}'"
        health=$(wlr_run_bounded 10 docker inspect --format '{{if .State.Health}}{{.State.Health.Status}}{{end}}' "${APP_CONTAINER}" 2>/dev/null || true)
        if [ "${health}" = "healthy" ]; then
            echo "✓ ${APP_CONTAINER} is healthy."
            break
        fi
        if [ "${health}" = "unhealthy" ]; then
            echo "✗ ERROR: ${APP_CONTAINER} has become unhealthy." >&2
            wlr_run_bounded 20 docker logs "${APP_CONTAINER}" --tail 100 >&2 || true
            return 1
        fi
        if echo "${status}" | grep -qi "Up" && [ -z "${health}" ]; then
            echo "✓ ${APP_CONTAINER} is Up (no healthcheck reported yet)."
            break
        fi
        if [ "$i" -eq "${max_checks}" ]; then
            echo "✗ ERROR: Timed out waiting for ${APP_CONTAINER} to become ready." >&2
            wlr_run_bounded 20 compose_cmd ps >&2 || true
            wlr_run_bounded 20 compose_cmd logs --tail 100 >&2 || true
            return 1
        fi
        sleep "${interval}"
    done

    say "Container is up. Now checking http://127.0.0.1:${port}/health ..."
    for i in $(seq 1 "${max_checks}"); do
        say "Health check ${i}/${max_checks}: asking http://127.0.0.1:${port}/health ..."
        if curl -s -f --max-time "${interval}" "http://127.0.0.1:${port}/health" >/dev/null 2>&1; then
            if check_app_identity "${port}"; then
                say "✓ PocketProRoot answers /health and identified itself (identity checked)."
                return 0
            fi
            return 1
        fi
        if [ "$i" -eq "${max_checks}" ]; then
            echo "✗ ERROR: Timed out waiting for /health on port ${port}." >&2
            wlr_run_bounded 20 compose_cmd logs --tail 100 >&2 || true
            return 1
        fi
        sleep "${interval}"
    done
}

# LAN IP detection (ipconfig equivalent): OS routing table /
# hostname addresses, prefer private home-network (192.168 > 10 >
# 172.16-31), never loopback/link-local. LAN_IP override wins when
# it is a private IPv4. Prints nothing when no LAN address exists
# — honest, never a fake link.
detect_lan_ip() {
    local py; py="$(wlr_python)"
    [ -n "${py}" ] || return 0
    LAN_IP="${LAN_IP:-}" wlr_run_bounded 5 "${py}" - <<'PYEOF' 2>/dev/null || true
import os, re, socket, subprocess
def score(ip):
    p = ip.split(".")
    if len(p) != 4 or not all(x.isdigit() and 0 <= int(x) <= 255 for x in p):
        return -1
    a, b = int(p[0]), int(p[1])
    if a == 192 and b == 168: return 3
    if a == 10: return 2
    if a == 172 and 16 <= b <= 31: return 1
    return -1
override = os.environ.get("LAN_IP", "")
if override and score(override) > 0:
    print(override); raise SystemExit
cands = []
try:
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.connect(("8.8.8.8", 80)); cands.append(sock.getsockname()[0]); sock.close()
except OSError:
    pass
try:
    cands += socket.gethostbyname_ex(socket.gethostname())[2]
except OSError:
    pass
# Windows/Git Bash: ipconfig is ground truth for WiFi vs WSL/VPN
# adapters (Deo photo: WiFi 192.168.1.169, WSL 172.30.240.1).
for cmd in (["ipconfig.exe"], ["ipconfig"]):
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=3).stdout
        cands += re.findall(r"IPv4[^:]*:\s*(\d+\.\d+\.\d+\.\d+)", out)
        if out:
            break
    except Exception:
        pass
best = max(cands, key=score, default="")
if score(best) > 0:
    print(best)
PYEOF
}

# Preflight parse (Denise dojo 101, Deo 2026-12-23): two live
# syntax deaths in one morning — start.sh empty if/fi on main and
# routes.py broken f-string in a local merge. Catch a corrupted
# copy HERE, plainly, before Docker spends minutes building it.
preflight_parse() {
    step "Checking this copy parses (shebang + Python compile)"
    local first_line py out
    first_line="$(head -n 1 start.sh 2>/dev/null || true)"
    first_line="${first_line#$'\xef\xbb\xbf'}"
    first_line="${first_line%$'\r'}"
    if [ "${first_line}" != "#!/usr/bin/env bash" ]; then
        say "✗ start.sh line 1 is '${first_line}', not '#!/usr/bin/env bash' — this copy is corrupted (local merge)."
        fail "Restore the clean files, then start again: git restore --source=origin/main -- start.sh app/main/routes.py"
    fi
    say "✓ start.sh shebang exact: #!/usr/bin/env bash"
    # .dockerignore validation (Deo live 2026-12-23 23:51): clean
    # routes, preflight passed, but .dockerignore locally modified,
    # context 741B, COPY app CACHED a poisoned corrupted layer and
    # Docker compileall failed routes.py:329. A modified whitelist
    # can exclude app from context so BuildKit reuses the old COPY
    # layer. Fail HERE plainly, naming the restore, before build.
    # Normalize CRLF/BOM (Deo live 2026-12-24): a Windows checkout
    # (git autocrlf) writes .dockerignore with CRLF endings, so every
    # line read here kept a trailing CR — '*\r' failed the whitelist
    # and the CR in the error overwrote its own prefix on screen
    # ("' is not the PocketProRoot whitelist"). A clean restored file
    # must pass on Windows; only real content differences fail.
    local ignore_line normalized_ignore="" display_line
    while IFS= read -r ignore_line || [ -n "${ignore_line}" ]; do
        ignore_line="${ignore_line#$'\xef\xbb\xbf'}"
        ignore_line="${ignore_line%$'\r'}"
        normalized_ignore="${normalized_ignore}${ignore_line}
"
        case "${ignore_line}" in
            ''|'#'*) ;;
            '*'|'!app'|'!app/**'|'!run.py'|'!docker-entrypoint.sh'|'!requirements.txt'|'!scripts'|'!scripts/**'|'!docs'|'!docs/**'|'!README.md'|'**/__pycache__/'|'**/*.pyc'|'**/.pytest_cache/') ;;
            *)
                display_line="${ignore_line//$'\r'/<CR>}"
                fail ".dockerignore line '${display_line}' is not the PocketProRoot whitelist — app may be excluded from the Docker context and a stale COPY layer reused. Restore it: git restore --source=origin/main -- .dockerignore  then ./start.sh --build" ;;
        esac
    done < .dockerignore
    for ignore_line in '*' '!app' '!app/**' '!run.py' '!requirements.txt' '!docker-entrypoint.sh'; do
        if ! printf '%s' "${normalized_ignore}" | grep -Fxq "${ignore_line}"; then
            fail ".dockerignore is missing whitelist line '${ignore_line}' — app may be excluded from the Docker context. Restore it: git restore --source=origin/main -- .dockerignore  then ./start.sh --build"
        fi
    done
    say "✓ .dockerignore whitelist exact (app is in the Docker context)."
    py="$(wlr_python)"
    if [ -z "${py}" ]; then
        say "No working Python found here — Docker build compileall will still check every file."
        return 0
    fi
    # -f forces recompilation (Deo live 2026-12-23): without it,
    # compileall trusts a stale __pycache__ .pyc whose stored
    # mtime+size still match and SKIPS the source — preflight
    # passed a corrupted routes.py, then Docker (pyc excluded by
    # .dockerignore, compiles fresh) failed on the same file.
    if out="$(wlr_run_bounded 60 "${py}" -m compileall -f -q app run.py 2>&1)"; then
        say "✓ Every Python file compiles (compileall -f app + run.py, stale .pyc never trusted)."
    else
        echo "${out}" >&2
        fail "Python syntax error in this copy (named above) — corrupted local merge. Restore clean files: git restore --source=origin/main -- start.sh app/main/routes.py"
    fi
}

print_success() {
    local port="$1"
    step "Ready — open these links"
    echo "================================================="
    echo "✓ PocketProRoot Started Successfully"
    echo "================================================="
    echo ""
    # Network WiFi link PRIMARY (Deo 2026-12-23), local second.
    local lan_ip; lan_ip="$(detect_lan_ip)"
    if [ -n "${lan_ip}" ]; then
        if check_app_identity "${port}" "${lan_ip}" 2>/dev/null; then
            echo "  Dee network link (share via WiFi): http://${lan_ip}:${port}/  (verified answering as PocketProRoot)"
        else
            echo "  Dee network link (share via WiFi): http://${lan_ip}:${port}/  (if it does not open, allow Windows Firewall access for Docker)"
        fi
        echo "  Classic network: http://${lan_ip}:${port}/classic"
        echo "  Health network:  http://${lan_ip}:${port}/health"
        echo "  Anyone on this WiFi can open Dee — share only on a network you trust."
    else
        echo "  Dee network link (share via WiFi): not available (no LAN address found; local link below still works)"
    fi
    echo "  Dee local link (this computer):    http://127.0.0.1:${port}/"
    echo "  Classic:     http://127.0.0.1:${port}/classic"
    echo "  Health:      http://127.0.0.1:${port}/health"
    echo ""
    echo "  Total start time: $((SECONDS - START_SECONDS))s"
    echo "  Next time just run ./start.sh (no --build) — seconds."
    echo "  If the browser still shows the old page, hard-refresh (Ctrl+F5)."
    echo "  The ready port is ${port} — use the link above, not an old tab."
    echo ""
    echo "Container status:"
    wlr_run_bounded 20 compose_cmd ps || true
    echo ""
    echo "To view live logs, run:"
    echo "  ${COMPOSE_CMD} logs -f"
    echo "To stop (data is kept), run:"
    echo "  ./start.sh --down"
}

# --- Flags ---
BUILD=false
FRESH=false
DOWN=false
TEST_REQUESTED=false

while [ "${#}" -gt 0 ]; do
    case "$1" in
        --build|--rebuild) BUILD=true; shift ;;
        --fresh|--no-cache) FRESH=true; BUILD=true; shift ;;
        --no-build) BUILD=false; shift ;;
        --down) DOWN=true; shift ;;
        --test) TEST_REQUESTED=true; shift ;;
        -h|--help)
            echo "Usage: $0 [--build] [--fresh] [--no-build] [--test] [--down]"
            echo "  (default)  start WITHOUT rebuilding (normal command, seconds)"
            echo "  --build    rebuild only if code changed since the image was built, then start"
            echo "  --fresh    SLOW --no-cache rebuild from scratch, then start"
            echo "  --rebuild  same as --build (cached)"
            echo "  --no-build start without building (default)"
            echo "  --test     monitored startup: wait for /health, report PASS/FAIL"
            echo "  --down     stop the stack (data is kept)"
            exit 0
            ;;
        *) echo "Unknown arg: $1" >&2; echo "Usage: $0 [--build] [--fresh] [--no-build] [--test] [--down]" >&2; exit 2 ;;
    esac
done

step "Reading your options"
say "Build (cached): ${BUILD}   Fresh (--no-cache, slow): ${FRESH}   Test: ${TEST_REQUESTED}   Down: ${DOWN}"
print_pull_state "${DOWN}"
choose_compose_command

if [ "${DOWN}" = true ]; then
    step "Stopping PocketProRoot (data is kept in the named volumes)"
    wlr_run_bounded 120 compose_cmd down
    say "✓ Stack is down. Data kept."
    exit 0
fi

check_docker
check_env
probe_old_server
preflight_parse

# Build first, separately, so the port check below runs immediately
# before start — a holder appearing during a long build (another
# PocketPro starting on 5000) cannot make the check stale.
# BuildKit cache mounts (Dockerfile) keep apt/pip downloads between
# builds, so even a changed layer does not re-download everything.
export DOCKER_BUILDKIT=1
export COMPOSE_DOCKER_CLI_BUILD=1
# Cache-bust COPY app by source content (Deo live 2026-12-23):
# APP_SOURCE_HASH changes whenever app/run.py/Dockerfile/
# .dockerignore change, so a poisoned cached COPY layer can never
# be reused for different source. Dockerfile LABELs it before COPY.
APP_SOURCE_HASH="unknown"
_py_for_hash="$(wlr_python)"
if [ -n "${_py_for_hash}" ]; then
    APP_SOURCE_HASH="$("${_py_for_hash}" - <<'PYEOF' 2>/dev/null || echo unknown
import hashlib, pathlib
h = hashlib.sha256()
for base in ("app",):
    for p in sorted(pathlib.Path(base).rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc":
            h.update(str(p).encode()); h.update(p.read_bytes())
for name in ("run.py", "Dockerfile", ".dockerignore", "requirements.txt", "docker-entrypoint.sh"):
    p = pathlib.Path(name)
    if p.is_file():
        h.update(name.encode()); h.update(p.read_bytes())
print(h.hexdigest()[:16])
PYEOF
)"
fi
export APP_SOURCE_HASH
say "App source hash: ${APP_SOURCE_HASH} (COPY layer cache-busts when source changes)."
if [ "${FRESH}" = true ]; then
    step "Building the image from scratch (--fresh/--no-cache: apt+pip all over, can take 30+ minutes; Ctrl+C stops now)"
    say "You asked for the slow from-scratch build. Normal command is ./start.sh --build (cached, fast)."
    say "Docker build output follows — it is not stuck while lines move."
    BUILD_START=${SECONDS}
    if ! wlr_run_bounded 2700 compose_cmd build --no-cache; then
        fail "Fresh build failed or took too long. Is Docker Desktop running? Try ./start.sh --build (cached) instead."
    fi
    say "✓ Fresh build finished in $((SECONDS - BUILD_START))s."
elif [ "${BUILD}" = true ]; then
    # Smart skip (2026-12-23, Deo photo: hours to boot): if the image
    # was already built from this exact copy and nothing is changed
    # locally, rebuilding is pure waste — skip it and just start.
    HEAD_SHA="$(wlr_run_bounded 10 git rev-parse HEAD 2>/dev/null || true)"
    DIRTY_COUNT="$(wlr_run_bounded 10 git status --porcelain 2>/dev/null | wc -l | tr -d ' ' || true)"
    export GIT_SHA="${HEAD_SHA:-unknown}"
    IMAGE_SHA="$(wlr_run_bounded 15 docker image inspect "${COMPOSE_PROJECT}-whitelabel-rag:latest" --format '{{index .Config.Labels "org.opencontainers.image.revision"}}' 2>/dev/null || true)"
    if [ -n "${HEAD_SHA}" ] && [ "${IMAGE_SHA}" = "${HEAD_SHA}" ] && [ "${DIRTY_COUNT:-0}" = "0" ]; then
        step "Build skipped — image already built from this exact copy"
        say "✓ Nothing changed since the image was built (${HEAD_SHA}). Starting without rebuilding."
        say "  Normal command from now on: ./start.sh   (no --build needed)"
    else
        step "Building the image (cached layers reused — fast; gives up after 15 minutes)"
        if [ -z "${IMAGE_SHA}" ]; then
            say "No image for this copy yet — first build installs packages once; later starts skip this."
        elif [ "${DIRTY_COUNT:-0}" != "0" ]; then
            say "Local changes present (${DIRTY_COUNT} file(s)) — rebuilding so they are in the image."
        else
            say "Code changed since the image was built — rebuilding (cached layers reused)."
        fi
        # Context preflight: the whitelist .dockerignore keeps this to
        # a few MB. Name any huge local folder so a giant context can
        # never again hide for hours (1.63GB / 17504s in Deo's photo).
        for big in venv .venv node_modules chromadb_data uploads data .cache; do
            if [ -d "${big}" ]; then
                say "Local folder ${big}/ exists — excluded from the build by .dockerignore (not transferred)."
            fi
        done
        say "Unchanged apt/pip layers come from cache, not the network. Only changed code rebuilds."
        say "Docker build output follows — CACHED lines mean that layer was reused, not skipped wrongly."
        say "Watch the first line: transferring context should be a few MB, not GB."
        BUILD_START=${SECONDS}
        if ! wlr_run_bounded 900 compose_cmd build; then
            fail "Cached build failed or took too long. Is Docker Desktop running? If the error above names a Python file (SyntaxError), that file in THIS copy is corrupted — restore clean files: git restore --source=origin/main -- start.sh app/main/routes.py .dockerignore  then ./start.sh --build"
        fi
        say "✓ Build finished in $((SECONDS - BUILD_START))s (cached)."
    fi
else
    step "Build skipped — starting without rebuilding (normal, seconds)"
    say "Using the existing image. Only after pulling new code: ./start.sh --build (it skips itself if nothing changed)."
fi

step "Stopping our own old containers to clear ports (other apps are never stopped)"
wlr_run_bounded 120 compose_cmd down 2>/dev/null || say "No old PocketProRoot containers to stop (or Docker already clear)."
sleep 2
say "✓ Old PocketProRoot containers cleared."

# Start with +1 retry: re-resolve immediately before each attempt, and
# if Docker still says a port is taken (probe and Docker can disagree
# on Windows, or a holder appeared after the check), add one to the
# busy port and continue — never stop the other app, never leave the
# app stopped. Bounded: at most 10 bumps.
step "Choosing a free port and starting the server"
attempt=0
while :; do
    resolve_compose_host_ports || {
        echo "ERROR: Unable to resolve host ports." >&2
        exit 1
    }
    say "Attempt $((attempt + 1)): app host port chosen: ${PORT} (bind-tested free, or bumped past a busy port above)"
    say "Starting containers with Docker Compose..."
    UP_LOG="$(mktemp)"
    rc=0
    wlr_run_bounded 900 compose_cmd up -d >"${UP_LOG}" 2>&1 || rc=$?
    if [ "${rc}" -eq 0 ]; then
        cat "${UP_LOG}"; rm -f "${UP_LOG}"
        say "✓ Containers started on port ${PORT}."
        break
    fi
    say "✗ Start attempt $((attempt + 1)) failed (exit ${rc}). Docker said:"
    cat "${UP_LOG}"
    if [ "${rc}" -eq 124 ]; then
        rm -f "${UP_LOG}"
        echo "ERROR: Docker took too long to start and this stopped waiting." >&2
        echo "Check Docker Desktop is running, then run ./start.sh again." >&2
        exit 1
    fi
    if grep -qiE "port is already allocated|address already in use|bind.*failed|ports are not available" "${UP_LOG}" \
        && [ "${attempt}" -lt 10 ]; then
        attempt=$((attempt + 1))
        bumped=""
        if grep -q ":${PORT}" "${UP_LOG}"; then
            echo "Port ${PORT} is busy — using $((PORT + 1)) instead. Nothing else was stopped."
            PORT=$((PORT + 1)); export PORT; bumped=1
        fi
        if [ -z "${bumped}" ]; then
            echo "A port is busy — adding one and retrying. Nothing else was stopped."
            PORT=$((PORT + 1)); export PORT
        fi
        rm -f "${UP_LOG}"
        wlr_run_bounded 120 compose_cmd down 2>/dev/null || true
        continue
    fi
    rm -f "${UP_LOG}"
    echo "ERROR: 'docker compose up' failed. Is Docker Desktop running?" >&2
    exit 1
done

if [ "${TEST_REQUESTED}" = true ]; then
    if wait_for_app "${PORT}" 36 5; then
        echo ""
        echo "✓ STARTUP TEST PASSED — identity checked on port ${PORT}; ready links below, network first"
        print_success "${PORT}"
        exit 0
    else
        echo ""
        echo "✗ STARTUP TEST FAILED" >&2
        exit 1
    fi
fi

# Normal start: bounded best-effort wait, then report.
if ! wait_for_app "${PORT}" 12 5; then
    echo "The stack is up but the app did not become ready in time." >&2
    echo "Check the logs with: ${COMPOSE_CMD} logs -f" >&2
    exit 1
fi

print_success "${PORT}"
