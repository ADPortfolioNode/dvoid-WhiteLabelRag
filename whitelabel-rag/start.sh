#!/usr/bin/env bash
set -euo pipefail

# WhiteLabelRAG one-command startup (Docker Compose).
# Same pattern as the other projects: one command, persistent data
# (named volumes are never wiped by this script), silo-safe ports.
#
# Usage: ./start.sh [--build] [--rebuild] [--no-build] [--test] [--nginx] [--down]
#   (default)  start the stack (cached build; builds if the image is missing)
#   --build    forced --no-cache rebuild, then start
#   --rebuild  cached rebuild (reuses the pip/apt layers; use after a
#              Dockerfile change), then start
#   --no-build start without building (same as the default, explicit)
#   --test     monitored startup: wait for /health and report PASS/FAIL
#   --down     stop the stack (data is kept in the named volumes)
#
# Run from the whitelabel-rag folder (where this file lives) in Git Bash.
# Needs Docker Desktop running and a .env file with GEMINI_API_KEY set.
# If port 5000 is held by another app, the host port bumps to 5001..5010
# and the app still starts; a stale WhiteLabelRAG container is stopped
# instead and the port is kept.
# The app is published on 127.0.0.1 only — this computer, not the
# local network.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# shellcheck source=scripts/resolve_host_ports.sh
. "${SCRIPT_DIR}/scripts/resolve_host_ports.sh"

COMPOSE_FILE="docker-compose.yml"
COMPOSE_PROJECT="pocketproroot"
APP_CONTAINER="whitelabel-rag-app"
COMPOSE_CMD_ARRAY=()
COMPOSE_CMD=""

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
}

compose_cmd() {
    if [ "${#COMPOSE_CMD_ARRAY[@]}" -eq 0 ]; then
        choose_compose_command
    fi
    "${COMPOSE_CMD_ARRAY[@]}" "$@"
}

check_docker() {
    echo "Checking Docker..."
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
    echo "✓ Docker daemon is responsive."
}

check_env() {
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
        echo "ERROR: No LLM configured (placeholder keys do not count)." >&2
        echo "Add a real key to whitelabel-rag/.env (never share it):" >&2
        echo "       GEMINI_API_KEY=<your key>   # https://aistudio.google.com/app/apikey" >&2
        echo "  or   GROQ_API_KEY=<your key>" >&2
        echo "  or   OLLAMA_ENABLED=1" >&2
        exit 1
    fi
    echo "LLM key source: $([ -n "${GEMINI_API_KEY:-}" ] && echo GEMINI_API_KEY || ([ -n "${GOOGLE_API_KEY:-}" ] && echo GOOGLE_API_KEY || ([ -n "${GROQ_API_KEY:-}" ] && echo GROQ_API_KEY || echo OLLAMA_ENABLED))) (value not shown)"
}

# Wait for the app container to be healthy (or at least Up), then for
# the HTTP health endpoint. Returns 0 on success, 1 on timeout/failure.
wait_for_app() {
    local port="$1" max_checks="${2:-36}" interval="${3:-5}"
    local i status health
    echo "Waiting for ${APP_CONTAINER} to be ready (timeout $((max_checks * interval))s)..."
    for i in $(seq 1 "${max_checks}"); do
        status=$(wlr_run_bounded 10 docker ps -a --filter "name=${APP_CONTAINER}" --format "{{.Status}}" 2>/dev/null | head -n1 || true)
        if echo "${status}" | grep -qE "Exited|Dead"; then
            echo "✗ ERROR: ${APP_CONTAINER} has exited unexpectedly." >&2
            echo "--- LOGS ---" >&2
            wlr_run_bounded 20 docker logs "${APP_CONTAINER}" --tail 100 >&2 || true
            return 1
        fi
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

    echo "Waiting for http://127.0.0.1:${port}/health ..."
    for i in $(seq 1 "${max_checks}"); do
        if curl -s -f --max-time "${interval}" "http://127.0.0.1:${port}/health" >/dev/null 2>&1; then
            if check_app_identity "${port}"; then
                echo "✓ PocketProRoot answers /health and identified itself."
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

print_success() {
    local port="$1"
    echo ""
    echo "================================================="
    echo "✓ PocketProRoot Started Successfully"
    echo "================================================="
    echo ""
    echo "  App: http://127.0.0.1:${port}"
    echo "  Health: http://127.0.0.1:${port}/health"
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
REBUILD=false
DOWN=false
TEST_REQUESTED=false
NGINX=false

while [ "${#}" -gt 0 ]; do
    case "$1" in
        --build) BUILD=true; shift ;;
        --rebuild) REBUILD=true; shift ;;
        --no-build) BUILD=false; shift ;;
        --down) DOWN=true; shift ;;
        --test) TEST_REQUESTED=true; shift ;;
        --nginx) NGINX=true; shift ;;
        -h|--help)
            echo "Usage: $0 [--build] [--rebuild] [--no-build] [--test] [--nginx] [--down]"
            echo "  (default)  start the stack"
            echo "  --build    forced --no-cache rebuild, then start"
            echo "  --rebuild  cached rebuild, then start"
            echo "  --no-build start without building (default)"
            echo "  --test     monitored startup: wait for /health, report PASS/FAIL"
            echo "  --nginx    also start the nginx web proxy (its ports bump if busy)"
            echo "  --down     stop the stack (data is kept)"
            exit 0
            ;;
        *) echo "Unknown arg: $1" >&2; echo "Usage: $0 [--build] [--rebuild] [--no-build] [--test] [--nginx] [--down]" >&2; exit 2 ;;
    esac
done

choose_compose_command

if [ "${NGINX}" = true ]; then
    export COMPOSE_PROFILES="${COMPOSE_PROFILES:+${COMPOSE_PROFILES},}nginx"
fi

if [ "${DOWN}" = true ]; then
    echo "Stopping WhiteLabelRAG (data is kept in the named volumes)..."
    wlr_run_bounded 120 compose_cmd down
    echo "✓ Stack is down."
    exit 0
fi

check_docker
check_env
echo ""

# Build first, separately, so the port check below runs immediately
# before start — a holder appearing during a long build (another
# PocketPro starting on 5000) cannot make the check stale.
if [ "${BUILD}" = true ]; then
    echo "Building image with --no-cache (gives up after 30 minutes; Ctrl+C stops now)..."
    if ! wlr_run_bounded 1800 compose_cmd build --no-cache; then
        echo "ERROR: Build failed or took too long. Is Docker Desktop running?" >&2
        exit 1
    fi
elif [ "${REBUILD}" = true ]; then
    echo "Rebuilding image, cached layers reused (gives up after 15 minutes)..."
    if ! wlr_run_bounded 900 compose_cmd build; then
        echo "ERROR: Build failed or took too long. Is Docker Desktop running?" >&2
        exit 1
    fi
fi

echo "Stopping any running WhiteLabelRAG containers to clear ports..."
wlr_run_bounded 120 compose_cmd down 2>/dev/null || true
sleep 2

# Start with +1 retry: re-resolve immediately before each attempt, and
# if Docker still says a port is taken (probe and Docker can disagree
# on Windows, or a holder appeared after the check), add one to the
# busy port and continue — never stop the other app, never leave the
# app stopped. Bounded: at most 10 bumps.
echo "Starting services..."
attempt=0
while :; do
    resolve_compose_host_ports || {
        echo "ERROR: Unable to resolve host ports." >&2
        exit 1
    }
    echo "App host port: ${PORT}"
    UP_LOG="$(mktemp)"
    rc=0
    wlr_run_bounded 900 compose_cmd up -d >"${UP_LOG}" 2>&1 || rc=$?
    if [ "${rc}" -eq 0 ]; then
        cat "${UP_LOG}"; rm -f "${UP_LOG}"; break
    fi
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
        for var in NGINX_HTTP_PORT NGINX_HTTPS_PORT; do
            val="${!var:-}"
            if [ -n "${val}" ] && grep -q ":${val}" "${UP_LOG}"; then
                echo "Port ${val} is busy — using $((val + 1)) instead. Nothing else was stopped."
                export "${var}=$((val + 1))"; bumped=1
            fi
        done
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
        echo "✓ STARTUP TEST PASSED — app is up at http://127.0.0.1:${PORT}"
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
