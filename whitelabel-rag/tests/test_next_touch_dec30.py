"""Next-touch standards sweep 2026-12-30: std3/7 WiFi start, std10 clone names.
Dynamic counts only."""
import pathlib, re
from app.services.checklist import clone_name
ROOT = pathlib.Path(__file__).resolve().parents[1]
START = (ROOT/"start.sh").read_text(); RUN=(ROOT/"run.py").read_text()
COMPOSE=(ROOT/"docker-compose.yml").read_text()

def test_clone_name_exactly_five_task_derived():
    for task in ["fix search trace","merge media ui","search","a",""]:
        n=clone_name(task); assert len(n)==5 and re.fullmatch(r"[A-Z0-9]{5}",n), (task,n)
    assert clone_name("fix search trace") != clone_name("merge media ui")

def test_clone_name_disambiguates_inside_five():
    a=clone_name("fix search trace"); b=clone_name("fix search trace",[a])
    c=clone_name("fix search trace",[a,b])
    assert len({a,b,c})==3 and all(len(x)==5 for x in (a,b,c)) and b[-1].isdigit()

def test_orchestrator_clones_carry_five_char_name(tmp_path):
    from tests.test_concierge_orchestrator import orch
    o,_=orch(tmp_path); t=o.new_task("fix search trace")
    e1=o.step(t,"Dee","fix search trace",status="done")
    e2=o.step(t,"Dee","fix search trace",status="done")
    for e in (e1,e2):
        assert len(e["clone_id"])==5 and e["clone_name"]==e["clone_id"]
        assert e["checklist"]["metadata"]["clone_name"]==e["clone_id"]
    assert e1["clone_id"]!=e2["clone_id"]
    assert all(len(c["clone_name"])==5 for c in t["clones"])

def test_start_bind_tests_wildcard_loopback_ipv6():
    for marker in ('"0.0.0.0"','"127.0.0.1"','"::1"',"port_busy","not stopped"):
        assert marker in START, marker
    assert "localhost" not in START

def test_start_network_primary_probed_honest():
    assert START.index("Network (WiFi") < START.index("Local:")
    assert "identity-probed" in START and "not verified" in START
    assert "Anyone on the same WiFi" in START
    assert "LAN_IP" in START and "Total start time" in START
    # private ranges beyond 192.168
    assert "172" in START and "10\\." in START

def test_compose_and_native_bind_wifi_not_loopback_only():
    assert '"0.0.0.0:${PORT:-5000}:5000"' in COMPOSE
    assert "127.0.0.1:${PORT" not in COMPOSE
    assert "host='0.0.0.0'" in RUN and "localhost" not in RUN
    assert RUN.index("Network (WiFi") < RUN.index("Local:")
