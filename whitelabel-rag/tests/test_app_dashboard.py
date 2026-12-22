"""Dee init dashboard: apps by port, collapsed metadata, View app,
Docker Desktop prompt, pillars (Deo 2026-12-22)."""
from app.services.app_dashboard import APPS, app_rows, dashboard


def _http(url):
    if ":3009/" in url:
        return {"app": "DeoShop"}
    if ":3001/" in url:
        return {"app": "SomethingElse"}
    raise ConnectionError("down")


def test_dashboard_identity_ports_and_docker_prompt():
    dash = dashboard(http=_http, docker_runner=lambda: (_ for _ in ()).throw(OSError("no docker")))
    assert dash["count"] == len(APPS)  # dynamic
    assert "Docker Desktop" in dash["docker_prompt"]
    assert dash["docker"]["docker"] == "unknown"  # honest, never faked
    by = {a["name"]: a for a in dash["apps"]}
    assert by["DeoShop"]["status"] == "running"
    assert by["DeoShop"]["verified"] is True
    assert by["DeoShop"]["view_url"] == "http://127.0.0.1:3009"
    assert by["PocketProRE"]["status"] == "wrong-identity"
    assert by["PocketProRE"]["verified"] is False
    assert by["PocketProRoot"]["ports"] == [5001]
    assert "routing" in by["DeoShop"]["pillars"]
    assert "./start.sh --build" in by["DeoShop"]["start"]


def test_dashboard_endpoint_and_dee_ask(client):
    r = client.get("/api/concierge/dashboard")
    assert r.status_code == 200
    body = r.get_json()
    assert body["count"] == len(APPS)
    assert "Docker Desktop" in body["plain"]
    r = client.post("/api/concierge/ask", json={"text": "dashboard"})
    body = r.get_json()
    assert "View app:" in body["reply"] and "Docker Desktop" in body["reply"]
    assert body["always_infers"] is True
    home = client.get("/").get_data(as_text=True)
    assert "init dashboard" in home and "appList" in home
    assert "details" in home  # listed collapsed, click opens metadata
