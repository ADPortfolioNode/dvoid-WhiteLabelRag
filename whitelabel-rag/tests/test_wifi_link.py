"""WiFi phone link + Jarvis hub running-build links.

start.sh prints the phone line next to the identity-checked localhost
URL; the home/Jarvis headers show a clickable WiFi link; every Running
hub card shows a clickable WiFi link and a clickable localhost link at
the actual running frontend port. Answering/not-running cards stay
honest (no WiFi link). Detection fixtures cover Windows (PowerShell
alias list + ipconfig), Linux (ip route / ip addr / hostname -I),
macOS (getifaddr list) and none-usable; loopback/APIPA/CGNAT/virtual
never win, WiFi beats Ethernet.
"""
import os
import shutil
import subprocess

import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BASH = shutil.which("bash")


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
        return fh.read()


def run_wifi(script, env_extra=None):
    env = {k: v for k, v in os.environ.items() if "LAN_IP" not in k}
    env.update(env_extra or {})
    full = '. "%s/scripts/wifi_link.sh"; %s' % (ROOT, script)
    return subprocess.run([BASH, "-c", full], capture_output=True,
                          text=True, env=env, cwd=ROOT, timeout=60)


pytestmark = pytest.mark.skipif(not BASH, reason="bash not available")


def test_windows_ipconfig_wifi_beats_ethernet_and_virtual():
    fixture = (
        "Ethernet adapter Ethernet:\n"
        "   IPv4 Address. . . . . . . . . . . : 10.0.0.5(Preferred)\n"
        "Wireless LAN adapter Wi-Fi:\n"
        "   IPv4 Address. . . . . . . . . . . : 192.168.1.42(Preferred)\n"
        "Ethernet adapter vEthernet (WSL):\n"
        "   IPv4 Address. . . . . . . . . . . : 172.20.0.1(Preferred)\n"
        "Wireless LAN adapter Wi-Fi 2:\n"
        "   Autoconfiguration IPv4 Address. . : 169.254.9.9(Preferred)\n"
    )
    r = run_wifi("parse_ipconfig_lan_ip <<'EOF'\n%sEOF" % fixture)
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip() == "192.168.1.42"


def test_windows_powershell_alias_list():
    fixture = ("Wi-Fi|192.168.1.42\nEthernet|10.0.0.5\n"
               "vEthernet (Hyper-V)|172.20.0.1\nTailscale|100.64.1.2\n")
    r = run_wifi("parse_alias_ip_list <<'EOF'\n%sEOF" % fixture)
    assert r.stdout.strip() == "192.168.1.42"


def test_linux_ip_route_and_addr():
    r = run_wifi("echo '1.1.1.1 via 192.168.1.1 dev wlan0 "
                 "src 192.168.1.42 uid 1000' | parse_ip_route_lan_ip")
    assert r.stdout.strip() == "192.168.1.42"
    fixture = (
        "2: eth0    inet 10.0.0.5/24 scope global eth0\n"
        "3: wlan0    inet 192.168.1.42/24 scope global wlan0\n"
        "4: docker0    inet 172.17.0.1/16 scope global docker0\n"
    )
    r = run_wifi("parse_ip_addr_lan_ip <<'EOF'\n%sEOF" % fixture)
    assert r.stdout.strip() == "192.168.1.42"


def test_mac_getifaddr_and_hostname_list():
    r = run_wifi("echo '192.168.1.42' | pick_lan_ip_from_list")
    assert r.stdout.strip() == "192.168.1.42"
    r = run_wifi("echo '127.0.0.1 169.254.1.2 100.64.1.2 10.0.0.5' "
                 "| pick_lan_ip_from_list")
    assert r.stdout.strip() == "10.0.0.5"


def test_none_usable_is_empty_and_never_fatal():
    r = run_wifi("echo '127.0.0.1 169.254.1.2 100.64.1.2' "
                 "| pick_lan_ip_from_list; echo \"exit=$?\"")
    assert r.stdout.strip() == "exit=0"
    r = run_wifi("detect_lan_ip() { return 0; }; LAN_IP=; "
                 "print_wifi_link 5001")
    assert "could not find your WiFi address" in r.stdout
    assert "http://1" not in r.stdout


def test_override_wins_and_bad_override_ignored():
    r = run_wifi("detect_lan_ip", {"POCKETPROOT_LAN_IP": "192.168.9.9"})
    assert r.stdout.strip() == "192.168.9.9"
    r = run_wifi("lan_ip_usable 999.1.1.1 && echo bad || echo refused")
    assert r.stdout.strip() == "refused"


def test_print_wifi_link_exact_lines():
    r = run_wifi("LAN_IP=192.168.1.42 print_wifi_link 5001")
    assert ("Open on your phone (same WiFi): http://192.168.1.42:5001"
            in r.stdout)
    assert "only use it on a network you trust" in r.stdout


def test_start_sh_prints_after_identity_and_exports_to_app():
    start = read("start.sh")
    assert "scripts/wifi_link.sh" in start
    assert "export POCKETPROOT_LAN_IP" in start
    # Identity gate (wait_for_app) still comes before the success
    # banner that carries the localhost + WiFi lines.
    assert start.index("check_app_identity") < start.index("print_success")
    assert 'print_wifi_link "${port}"' in start
    assert start.index("App: http://127.0.0.1") < \
        start.index('print_wifi_link "${port}"')
    helper = read("scripts/wifi_link.sh")
    assert "wifi_run_bounded 10" in helper
    assert "powershell.exe" in helper and "ipconfig" in helper
    assert "getifaddr" in helper
    assert "ip route get" in helper and "hostname -I" in helper


def test_compose_and_native_bind_wifi():
    compose = read("docker-compose.yml")
    # Root is one app: its single port is the phone port, published
    # on all interfaces; host LAN address passed in for the links.
    assert '"0.0.0.0:${PORT:-5000}:5000"' in compose
    assert "POCKETPROOT_LAN_IP=${POCKETPROOT_LAN_IP:-}" in compose
    dev = read("docker-compose.dev.yml")
    assert '"0.0.0.0:${PORT:-5000}:5000"' in dev
    assert "POCKETPROOT_LAN_IP=${POCKETPROOT_LAN_IP:-}" in dev
    assert "host='0.0.0.0'" in read("run.py")
    assert "host='0.0.0.0'" in read("run_stable.py")


def test_backend_wifi_link_unit_and_endpoint(app, monkeypatch):
    from app.services.wifi_link import detect_lan_ip, lan_ip_usable, pick_lan_ip
    assert lan_ip_usable("192.168.1.42")
    for bad in ("127.0.0.1", "169.254.1.2", "100.64.1.2", "999.1.1.1",
                "0.0.0.0", "224.0.0.1"):
        assert not lan_ip_usable(bad), bad
    assert pick_lan_ip(["10.0.0.5", "192.168.1.42"]) == "192.168.1.42"
    assert pick_lan_ip(["127.0.0.1"]) is None
    monkeypatch.setenv("POCKETPROOT_LAN_IP", "192.168.9.9")
    assert detect_lan_ip() == "192.168.9.9"

    resp = app.test_client().get("/api/wifi-link")
    assert resp.status_code == 200
    assert resp.get_json() == {"app": "PocketProRoot",
                               "lan_ip": "192.168.9.9"}
    # Hub identity probe reads /health cross-origin (127.0.0.1 page
    # probing localhost), so it must carry CORS or Root can never
    # confirm itself Running.
    health = app.test_client().get(
        "/health", headers={"Origin": "http://127.0.0.1:5001"})
    assert health.headers.get("Access-Control-Allow-Origin") in (
        "*", "http://127.0.0.1:5001")


def test_home_and_jarvis_header_wifi_link(app):
    home = app.test_client().get("/").data
    assert b"data-wifi-link" in home
    assert b"/static/js/wifi-link.js" in home
    jarvis = app.test_client().get("/jarvis").data
    assert b"data-wifi-link" in jarvis
    assert b"/static/js/wifi-link.js" in jarvis
    js = read("app/static/js/wifi-link.js")
    assert "/api/wifi-link" in js
    assert "Open on your phone (same WiFi):" in js
    assert "could not find your WiFi address" in js
    assert "window.location.port" in js
    assert "PocketProWifiLanIp" in js


def test_hub_running_card_wifi_and_localhost_links(app):
    data = app.test_client().get("/jarvis").data.decode()
    # Running: clickable WiFi link + clickable localhost link, both
    # built from the actual running frontend port (openPort).
    assert 'class="open-btn wifi-btn"' in data
    assert "📱 Open on your phone (same WiFi): " in data
    assert '"http://" + lanIp + ":" + openPort' in data
    assert 'class="open-btn local-btn"' in data
    assert "💻 On this computer: " in data
    assert '"http://localhost:" + openPort' in data
    # LAN address comes from the backend endpoint via wifi-link.js.
    assert "window.PocketProWifiLanIp" in data
    # No LAN address: plain fallback, localhost link still shown.
    assert "could not find your WiFi address — use the localhost link" in data


def test_hub_answering_and_not_running_stay_honest(app):
    data = app.test_client().get("/jarvis").data.decode()
    # Answering: clearly unconfirmed, no WiFi link.
    assert "Open (not confirmed): " in data
    assert "did not name itself, so no WiFi link yet" in data
    assert "only then does its card get a WiFi phone link" in data
    # Not running: start command kept, no open link.
    assert "Start it in Git Bash:" in data
    assert "Jarvis cannot start apps for you" in data
    # Talk commands unchanged.
    assert "hubCommand" in data
    assert "what's running" in data or "what is running" in data
