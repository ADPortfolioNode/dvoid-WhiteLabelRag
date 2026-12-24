#!/usr/bin/env bash
# PocketProRoot start — SIMPLE boot path (rollback rebuild 2026-12-24).
# Deo: "roll back root to last known good and rebuild / If we cant get
# through we will go around". The app code on main is kept; the boot
# layer that kept blocking (dockerignore whitelist gate, compileall
# preflight, source-hash cache-bust, diverged-copy hard fail) is
# rolled back. This script WARNS about local state, never blocks on
# it. Docker Compose does the building; /health identity proves boot.
#
# Usage: ./start.sh [--build] [--fresh] [--test] [--down]
#   (default)  start; builds only if the image does not exist yet
#   --build    cached rebuild, then start (normal after a pull)
#   --fresh    --no-cache rebuild (slow), then start
#   --test     start and report PASS/FAIL from /health identity
#   --down     stop PocketProRoot (data volumes are kept)
set -uo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")" || exit 1

BUILD=false; FRESH=false; TEST=false; DOWN=false
for arg in "$@"; do
  case "$arg" in
    --build|--rebuild) BUILD=true ;;
    --fresh|--no-cache) BUILD=true; FRESH=true ;;
    --no-build) BUILD=false ;;
    --test) TEST=true ;;
    --down) DOWN=true ;;
    *) echo "Unknown option: $arg (use --build, --fresh, --test, --down)"; exit 2 ;;
  esac
done

STEP=0; TOTAL=6
step() { STEP=$((STEP+1)); echo ""; echo "[step ${STEP}/${TOTAL}] $1"; }
say()  { echo "  $1"; }
fail() { echo "" >&2; echo "✗ FAILED at step ${STEP}/${TOTAL}: $1" >&2; echo "  Nothing else was stopped." >&2; exit 1; }

echo "================================================="
echo "PocketProRoot start — verbose, every step printed"
echo "================================================="
say "Folder: $(pwd)"
say "If you see NO output at all, this script did not run:"
say "PowerShell cannot run ./start.sh — use Git Bash, or .\\start.ps1 in PowerShell."

step "Reading your options"
say "Build: ${BUILD}  Fresh: ${FRESH}  Test: ${TEST}  Down: ${DOWN}"
# Warn-only local state. A diverged/dirty copy NEVER blocks boot again;
# it is named plainly so Deo knows what is actually running.
if command -v git >/dev/null 2>&1 && git rev-parse --git-dir >/dev/null 2>&1; then
  say "Branch: $(git rev-parse --abbrev-ref HEAD 2>/dev/null || echo unknown)  This copy: $(git rev-parse --short HEAD 2>/dev/null || echo unknown)"
  dirty="$(git status --porcelain 2>/dev/null | head -n 5)"
  [ -n "$dirty" ] && { say "Local changes present (warning only, boot continues):"; echo "$dirty" | sed 's/^/    /'; }
fi
if [ -f .env ] || [ -f ../.env ]; then say "✓ .env found (values never printed)."; else say "No .env found — Dee boots no-key and says so plainly."; fi
# Compile-check BEFORE building (Deo 2026-12-24: a corrupted local
# routes.py sailed through a 24-minute --fresh build, then the worker
# died on SyntaxError routes.py:329). Only when a working Python is
# present; a broken/absent interpreter (Windows Store stub) warns and
# the Docker build compile-check is the backstop. Never blocks on
# dirty/diverged state — only on code that cannot parse at all.
PY=""
for c in python3 python py; do
  if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys' >/dev/null 2>&1; then PY="$c"; break; fi
done
if [ -n "$PY" ] && [ -d app ]; then
  if "$PY" -m compileall -f -q app run.py; then
    say "✓ Python files compile."
  else
    fail "Python syntax error above — nothing was built. Restore the named file from main: git restore --source=origin/main -- app/main/routes.py  then ./start.sh --build"
  fi
else
  say "No working local Python — the Docker build will compile-check instead."
fi

step "Checking Docker"
if docker compose version >/dev/null 2>&1; then COMPOSE="docker compose";
elif command -v docker-compose >/dev/null 2>&1; then COMPOSE="docker-compose";
else fail "Docker Compose not found. Start Docker Desktop, then run ./start.sh --build again."; fi
docker info >/dev/null 2>&1 || fail "Docker is not responding. Start Docker Desktop, then run ./start.sh --build again."
say "✓ Docker found and daemon is responsive."
COMPOSE="$COMPOSE -p pocketproroot -f docker-compose.yml"

if [ "$DOWN" = "true" ]; then
  step "Stopping PocketProRoot (data is kept in the named volumes)"
  $COMPOSE down || fail "docker compose down failed."
  say "✓ Stopped. Data kept."
  exit 0
fi

step "Building the image (cached layers reused)"
if [ "$FRESH" = "true" ]; then
  say "Fresh --no-cache build: apt+pip all over, can take a long time."
  $COMPOSE build --no-cache || fail "Fresh build failed. Read the Docker error above; if it names a Python file, restore it: git restore --source=origin/main -- <that file> then ./start.sh --build"
elif [ "$BUILD" = "true" ]; then
  $COMPOSE build || fail "Build failed. Read the Docker error above; if it names a Python file, restore it: git restore --source=origin/main -- <that file> then ./start.sh --build"
elif docker image inspect pocketproroot-whitelabel-rag:latest >/dev/null 2>&1; then
  say "✓ Image exists — build skipped (use --build after a pull)."
else
  say "No image yet — building once (cached after this)."
  $COMPOSE build || fail "First build failed. Read the Docker error above."
fi
say "✓ Image ready."

step "Choosing a free port (other apps are never stopped)"
# Stop only our own stack so our old container frees its port.
$COMPOSE down >/dev/null 2>&1 || true
PORT=""
for p in 5000 5001 5002 5003 5004 5005 5006 5007 5008 5009 5010; do
  if curl -s -m 2 "http://127.0.0.1:${p}/" >/dev/null 2>&1; then
    say "Port ${p}: something answering (not stopped) — bumping."
  else
    PORT="$p"; break
  fi
done
[ -n "$PORT" ] || fail "Ports 5000-5010 all answering. Stop one app, then run ./start.sh again."
say "✓ Using port ${PORT}."

step "Starting the server and waiting for /health identity"
PORT="$PORT" $COMPOSE up -d || fail "docker compose up failed. Read the error above."
ok=false
for i in $(seq 1 45); do
  body="$(curl -s -m 3 "http://127.0.0.1:${PORT}/health" 2>/dev/null || true)"
  case "$body" in
    *[Pp]ocket[Pp]ro*|*[Dd]ee*|*whitelabel*|*WhiteLabel*) ok=true; break ;;
  esac
  sleep 2
done
if [ "$ok" != "true" ]; then
  say "Server did not prove identity on /health. Last container logs:"
  $COMPOSE logs --tail 50 2>&1 | sed 's/^/    /'
  fail "PocketProRoot did not answer as itself on port ${PORT}. Logs above name why."
fi
say "✓ /health answered as PocketProRoot on port ${PORT}."

step "Ready — open these links"
LAN_IP="${LAN_IP:-}"
if [ -z "$LAN_IP" ] && command -v ipconfig >/dev/null 2>&1; then
  LAN_IP="$(ipconfig 2>/dev/null | tr -d '\r' | grep -oE '192\.168\.[0-9]+\.[0-9]+' | head -n 1)"
fi
if [ -z "$LAN_IP" ] && command -v hostname >/dev/null 2>&1; then
  LAN_IP="$(hostname -I 2>/dev/null | grep -oE '192\.168\.[0-9]+\.[0-9]+' | head -n 1)"
fi
if [ -n "$LAN_IP" ]; then
  echo "  Network (WiFi, open from your phone): http://${LAN_IP}:${PORT}/"
  say "If the phone cannot open it, Windows Firewall may be blocking Docker — the local link below still works."
else
  say "Network link: not available (no LAN IP detected; set LAN_IP=192.168.x.x to force)."
fi
echo "  Local:   http://127.0.0.1:${PORT}/"
echo "  Classic: http://127.0.0.1:${PORT}/classic"
echo "  Health:  http://127.0.0.1:${PORT}/health"
say "Ask Dee: \"park: test\", \"where am i\", \"What can you do?\""
[ "$TEST" = "true" ] && echo "STARTUP TEST PASS"
exit 0
