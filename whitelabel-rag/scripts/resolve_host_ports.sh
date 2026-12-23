#!/usr/bin/env bash
# Silo-safe host-port resolution for PocketProRoot (WhiteLabelRag).
#
# Rule (PocketPro standard): each repo is a silo.
# - Every candidate port is actually bind-tested before it is used.
#   A port that cannot be tested is refused in plain words, never
#   guessed free.
# - A port held by OUR OWN container (name/image containing
#   "whitelabel-rag") is freed by stopping that container; we keep
#   the original host port.
# - A port held by anything else is never freed and never stopped:
#   the host port bumps +1, retrying up to 10 steps.
# - A preset port (env or .env) is validated and bind-tested the
#   same way; an invalid preset is refused, not silently replaced.
# Container ports never change; only the host side moves.

WLR_OWN_MATCH="whitelabel-rag"
WLR_APP_NAME="PocketProRoot"
WLR_RESERVED_PORTS=""  # ports already resolved this run; never reused
WLR_PYTHON=""          # proven-working Python (never the Store stub)
WLR_PYTHON_CHECKED=""

# Bounded runner: wlr_run_bounded SECONDS command... (124 = timed out).
# Every external wait in start.sh/resolver goes through this so a stuck
# Docker/Python/PowerShell can never lock startup up silently.
wlr_run_bounded() {
    local limit="$1"; shift
    # timeout(1) cannot run shell functions (e.g. compose_cmd), so those
    # take the background path below; external commands use timeout.
    if [ "$(type -t "$1" 2>/dev/null)" != "function" ]; then
        if command -v timeout >/dev/null 2>&1; then timeout "$limit" "$@"; return $?; fi
        if command -v gtimeout >/dev/null 2>&1; then gtimeout "$limit" "$@"; return $?; fi
    fi
    "$@" & local pid=$! waited=0
    while kill -0 "$pid" 2>/dev/null; do
        if [ "$waited" -ge "$limit" ]; then
            kill "$pid" 2>/dev/null; sleep 2; kill -9 "$pid" 2>/dev/null
            wait "$pid" 2>/dev/null; return 124
        fi
        sleep 1; waited=$((waited + 1))
    done
    wait "$pid"; return $?
}

# Find a Python that actually runs. On Windows Git Bash "python3" can be
# the Microsoft Store stub (hangs / opens the Store / exits nonzero), so
# candidates are tried py, python, python3 and each must pass a bounded
# real run before it is trusted. Result is cached for the whole start.
wlr_python() {
    if [ -n "$WLR_PYTHON_CHECKED" ]; then printf '%s' "$WLR_PYTHON"; return 0; fi
    WLR_PYTHON_CHECKED=1
    local cand
    for cand in py python python3; do
        if command -v "$cand" >/dev/null 2>&1 && \
           wlr_run_bounded 5 "$cand" -c "pass" >/dev/null 2>&1; then
            WLR_PYTHON="$cand"; break
        fi
    done
    printf '%s' "$WLR_PYTHON"
}

# Echoes one of: free | busy | permission | untestable
port_state() {
    local port="$1"

    case " ${WLR_RESERVED_PORTS} " in
        *" ${port} "*) echo "busy"; return 0 ;;
    esac

    # A created-but-not-running container still holds its host-port
    # mapping even though nothing listens yet (docker ps -a).
    if command -v docker >/dev/null 2>&1; then
        local ps_out
        ps_out=$(wlr_run_bounded 10 docker ps -a --format '{{.Ports}}' 2>/dev/null || true)
        case "$ps_out" in
            *":${port}->"*) echo "busy"; return 0 ;;
        esac
    fi

    # Real bind test of BOTH wildcard and loopback: Compose publishes
    # 0.0.0.0 (network WiFi link primary), and on Windows a bind to only one of 0.0.0.0 / 127.0.0.1
    # can succeed while another app already holds the other — the port
    # then reads free here and Compose fails with the app stopped.
    # Both binds must pass for the port to count as free.
    local py
    py="$(wlr_python)"
    if [ -n "$py" ]; then
        wlr_run_bounded 5 "$py" - "$port" <<'PYEOF' 2>/dev/null
import socket, sys, errno
port = int(sys.argv[1])
for host in ("0.0.0.0", "127.0.0.1", "::1"):
    s = socket.socket(socket.AF_INET6 if ':' in host else socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind((host, port))
    except OSError as e:
        s.close()
        if e.errno in (errno.EADDRINUSE,):
            sys.exit(10)  # busy
        if e.errno in (errno.EACCES, errno.EPERM):
            sys.exit(11)  # permission (e.g. privileged port, non-root)
        sys.exit(12)      # untestable
    s.close()
sys.exit(0)           # free
PYEOF
        case "$?" in
            0) echo "free" ;;
            10) echo "busy" ;;
            11) echo "permission" ;;
            *) echo "untestable" ;;
        esac
        return 0
    fi

    case "$(uname -s 2>/dev/null || echo unknown)" in
        MINGW*|MSYS*|CYGWIN*)
            if command -v powershell.exe >/dev/null 2>&1; then
                if wlr_run_bounded 10 powershell.exe -NoProfile -NonInteractive -Command \
                    "try { foreach (\$a in @('0.0.0.0','127.0.0.1','::1')) { \$l=[Net.Sockets.TcpListener]::new([Net.IPAddress]::Parse(\$a),${port}); \$l.Start(); \$l.Stop() }; exit 1 } catch { exit 0 }" \
                    >/dev/null 2>&1; then
                    echo "busy"
                else
                    echo "free"
                fi
                return 0
            fi
            ;;
    esac

    if command -v ss >/dev/null 2>&1; then
        if wlr_run_bounded 5 ss -ltn 2>/dev/null | grep -qE ":${port}[[:space:]]"; then
            echo "busy"
        else
            echo "free"
        fi
        return 0
    fi

    if command -v netstat >/dev/null 2>&1; then
        if wlr_run_bounded 5 netstat -ltn 2>/dev/null | grep -qE ":${port}[[:space:]]"; then
            echo "busy"
        else
            echo "free"
        fi
        return 0
    fi

    echo "untestable"
}

valid_port() {
    case "$1" in
        ''|*[!0-9]*) return 1 ;;
    esac
    [ "$1" -ge 1 ] && [ "$1" -le 65535 ]
}

# Print "name|image" of the container publishing host $1, or nothing.
port_holder_container() {
    local port="$1"
    local ps_out name image ports
    ps_out=$(wlr_run_bounded 10 docker ps -a --format '{{.Names}}|{{.Image}}|{{.Ports}}' 2>/dev/null || true)
    while IFS='|' read -r name image ports; do
        case "$ports" in
            *":${port}->"*)
                printf '%s|%s' "$name" "$image"
                return 0
                ;;
        esac
    done <<EOF
$ps_out
EOF
    return 1
}

is_own_holder() {
    local name="$1" image="$2"
    case "${name}|${image}" in
        *"${WLR_OWN_MATCH}"*) return 0 ;;
    esac
    return 1
}

# Resolve one host port into $1 (starting at $2, or the current value
# of $1 when already set, e.g. preset in env/.env). Exports result.
# $3 is a plain-words label for messages (default "the app").
resolve_compose_host_port() {
    local var_name="$1" preferred="$2" label="${3:-the app}"
    local port="${!var_name:-$preferred}"
    local tries=0 state

    if ! valid_port "$port"; then
        echo "ERROR: ${var_name} is set to '${port}', which is not a usable port number (1-65535)." >&2
        echo "Fix ${var_name} in your environment or .env, or unset it to use ${preferred}." >&2
        return 1
    fi

    while [ "$tries" -le 10 ]; do
        echo "  Checking port ${port} for ${label} (bind-test wildcard + 127.0.0.1 + ::1)..." >&2
        state="$(port_state "$port")"
        case "$state" in
            free)
                echo "  ✓ Port ${port} is free — using it for ${label}." >&2
                export "${var_name}=${port}"
                WLR_RESERVED_PORTS="${WLR_RESERVED_PORTS} ${port}"
                return 0
                ;;
            untestable)
                echo "ERROR: Could not test whether port ${port} is free (no python, ss, or netstat found)." >&2
                echo "Refusing to guess — install Python or free a known port, then run ./start.sh again." >&2
                return 1
                ;;
            permission)
                if [ "$port" -lt 1024 ]; then
                    echo "Port ${port} needs administrator rights on this machine, so ${WLR_APP_NAME} will use $((port + 8000)) for ${label} instead. Nothing else was stopped." >&2
                    port=$((port + 8000))
                    tries=$((tries + 1))
                    continue
                fi
                echo "ERROR: Not allowed to use port ${port} on this machine. Set ${var_name} to a different port." >&2
                return 1
                ;;
            busy)
                local holder hname himage
                if command -v docker >/dev/null 2>&1 && holder=$(port_holder_container "$port") && [ -n "$holder" ]; then
                    echo "  Port ${port} holder identity: container ${holder%%|*} (image ${holder#*|})." >&2
                    hname="${holder%%|*}"
                    himage="${holder#*|}"
                    if is_own_holder "$hname" "$himage"; then
                        echo "Port ${port} is held by our own container ${hname}; stopping it and keeping port ${port}." >&2
                        wlr_run_bounded 30 docker rm -f "$hname" >/dev/null 2>&1 || true
                        if [ "$(port_state "$port")" = "free" ]; then
                            export "${var_name}=${port}"
                            WLR_RESERVED_PORTS="${WLR_RESERVED_PORTS} ${port}"
                            return 0
                        fi
                    fi
                fi
                echo "  Port ${port} is busy — another app is using it, so ${WLR_APP_NAME} will use $((port + 1)) for ${label} instead. Nothing else was stopped." >&2
                port=$((port + 1))
                tries=$((tries + 1))
                ;;
        esac
    done

    echo "ERROR: Could not find a free port near ${preferred} for ${label} (tried 10 bumps). Set ${var_name} to a free port and try again." >&2
    return 1
}

resolve_compose_host_ports() {
    WLR_RESERVED_PORTS=""  # fresh each pass; start.sh resolves twice
    resolve_compose_host_port PORT 5000 "the app" || return 1
    return 0
}

# Identity check: the server answering on $1 (host $2, default
# 127.0.0.1) must name itself PocketProRoot in /health AND on the
# home page. Any other answer (or none) fails plainly, so a foreign
# app on the port is never mistaken for ours.
check_app_identity() {
    local port="$1" host="${2:-127.0.0.1}" body home
    if ! command -v curl >/dev/null 2>&1; then
        echo "ERROR: curl is not available, so ${WLR_APP_NAME} cannot check that the answering server is really ${WLR_APP_NAME}." >&2
        return 1
    fi
    body=$(curl -s --connect-timeout 2 --max-time 5 "http://${host}:${port}/health" 2>/dev/null || true)
    case "$body" in
        *'"app"'*"PocketProRoot"*|*'"app": "PocketProRoot"'*)
            home=$(curl -s --connect-timeout 2 --max-time 5 "http://${host}:${port}/" 2>/dev/null || true)
            case "$home" in
                *PocketProRoot*) return 0 ;;
                *)
                    echo "ERROR: /health named PocketProRoot on ${host}:${port} but the home page did not — not trusting it." >&2
                    return 1
                    ;;
            esac
            ;;
        *)
            echo "ERROR: The server answering on port ${port} did not identify itself as ${WLR_APP_NAME}." >&2
            echo "It may be a different app. Nothing was stopped; check the logs and try again." >&2
            return 1
            ;;
    esac
}
