"""Next-touch todo 2027-01-01 (Deo, one repo at a time, merge once):
(1) dynamic WiFi fix, SBA PR #42 pattern adapted to Flask
single-origin; (2) recursive spider for remote API endpoints;
(3) thread renders scroll over time. Dynamic counts only."""
import pathlib, re
from app.services.resource_search import (
    matching_sources, resource_search, spider_tree)

ROOT = pathlib.Path(__file__).resolve().parents[1]
NGINX = (ROOT / "nginx/nginx.conf").read_text()
JARVIS = (ROOT / "app/templates/jarvis.html").read_text()
CONCIERGE = (ROOT / "app/templates/concierge.html").read_text()
SHELL = (ROOT / "app/static/js/dee-chat-shell.js").read_text()
INIT = (ROOT / "app/__init__.py").read_text()

DDG = ('<a class="result__a" href="https://example.com/fmr">'
       'Queens fair market rent guide</a>'
       '<a class="result__snippet" href="x">Queens fair market rent '
       'for a two bedroom is listed by HUD.</a>')


# (1) Dynamic WiFi -------------------------------------------------
def test_nginx_answers_on_lan_ip_and_never_stores_html():
    assert "server_name _;" in NGINX
    assert 'add_header Cache-Control "no-store" always;' in NGINX


def test_flask_html_no_store(app):
    resp = app.test_client().get("/jarvis")
    assert resp.status_code == 200
    assert resp.headers.get("Cache-Control") == "no-store"
    assert 'resp.mimetype == "text/html"' in INIT


def test_private_lan_origin_same_host_never_localhost():
    # Jarvis hub: private-LAN page origin probes/opens the same host;
    # loopback page -> 127.0.0.1; localhost baked nowhere in the page.
    assert "function hubHost()" in JARVIS
    for marker in (r"192\.168\.", r"10\.", "172\\."):
        assert marker in JARVIS, marker
    assert "http://localhost:" not in JARVIS
    assert JARVIS.count("hubHost()") >= 3  # probe + open link + voice open
    # Concierge/shell API calls are same-origin relative /api only:
    # no baked absolute API URL for a LAN origin to wrongly follow.
    for src in (CONCIERGE, SHELL):
        assert not re.search(r"fetch\(\s*['\"]https?://", src)
        assert "/api/" in src


# (2) Recursive spider ---------------------------------------------
def _walk(nodes):
    for n in nodes:
        yield n
        yield from _walk(n["children"])


def test_spider_children_can_be_parents_path_addressed_cycle_guarded():
    r = resource_search("queens fair market rent",
                        fetcher=lambda url: DDG, env={})
    spider = r["spider"]
    nodes = list(_walk(spider["tree"]))
    # Counts derive from the tree actually built.
    assert spider["counts"]["nodes"] == len(nodes)
    assert r["quantified"]["spider_nodes"] == len(nodes)
    assert spider["counts"]["leaves"] == sum(
        1 for n in nodes if not n["children"])
    # Path-addressed, depth honest.
    for n in nodes:
        assert n["path"].count("/") == n["depth"], n
    # A result (child) became a parent of source nodes, and leading
    # back to its own source is a marked cycle, never re-expanded.
    results = [n for n in nodes if n["kind"] == "result"]
    assert results and any(c["kind"] == "source"
                           for res in results for c in res["children"])
    cycles = [n for n in nodes if n["truncated"] == "cycle"]
    assert cycles and all(not c["children"] for c in cycles)
    assert spider["counts"]["cycles"] == len(cycles) >= 1
    # Open-by-hand carried, never fetched/counted as searched.
    google = [n for n in nodes if n["id"] == "google"]
    assert google and all(n["status"] == "open-by-hand" for n in google)
    assert spider["counts"]["open_by_hand"] >= 1
    # Sources in the spider are exactly the sources checked at depth 1.
    depth1 = {n["id"] for n in nodes if n["depth"] == 1}
    assert depth1 == {s["key"] for s in
                      matching_sources("queens fair market rent")}


def test_spider_depth_guard_and_dynamic_counts():
    def expand(node):
        return [{"id": node["id"] + "x", "label": "next", "kind": "n"}]
    out = spider_tree([{"id": "a", "label": "a", "kind": "n"}],
                      expand, max_depth=2)
    nodes = list(_walk(out["tree"]))
    assert [n["depth"] for n in nodes] == [0, 1, 2]
    assert nodes[-1]["truncated"] == "depth"
    assert out["counts"]["nodes"] == len(nodes) == 3
    assert out["counts"]["depth_limited"] == 1
    # Self-cycle: a child naming its parent stops at once.
    cyc = spider_tree([{"id": "a", "label": "a"}],
                      lambda n: [{"id": "a", "label": "again"}])
    cn = list(_walk(cyc["tree"]))
    assert cn[-1]["truncated"] == "cycle" and cyc["counts"]["cycles"] == 1


# (3) Thread scrolls over time --------------------------------------
def test_thread_appends_timestamped_fixed_labels():
    for src, meta in ((CONCIERGE, "msgMeta"), (SHELL, "deeMsgMeta")):
        assert "dataset.label" in src and "dataset.time" in src
        assert "toISOString()" in src and "toLocaleTimeString" in src
        assert meta in src
        # Append + scroll, never a snapshot re-render of the thread.
        assert "appendChild(d)" in src
        assert "thread.scrollTop=thread.scrollHeight" in src.replace(" ", "") \
            or "thread.scrollTop = thread.scrollHeight" in src
    assert "thread.innerHTML" not in CONCIERGE
    assert "thread.innerHTML" not in SHELL
