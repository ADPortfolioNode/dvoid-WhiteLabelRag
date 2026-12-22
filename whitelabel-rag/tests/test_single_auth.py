"""PocketPro single auth (Deo 2026-12-22): Dee accesses apps on
different ports via API, one automatic session, no token to enter.
Secrets here are runtime-generated, never real values."""
import secrets as _secrets
import time

from app.services.app_dashboard import APPS, dashboard
from app.services.single_auth import HEADER, DeeApiClient, SingleAuth, scope_ok


def _auth(tmp_path, **kw):
    return SingleAuth(secret=_secrets.token_urlsafe(32),
                      data_dir=str(tmp_path), **kw)


def test_session_issue_verify_expiry_audience_rotation(tmp_path):
    auth = _auth(tmp_path)
    token = auth.issue("DeoShop")
    assert auth.verify(token, app="DeoShop") == (True, "accepted")
    assert auth.verify(token, app="PocketProRE")[0] is False
    assert auth.verify(token + "x", app="DeoShop")[0] is False
    assert auth.verify("", app="DeoShop")[0] is False
    expired = SingleAuth(secret=auth._env_secret, data_dir=str(tmp_path),
                         ttl=-1)
    assert "expired" in expired.verify(expired.issue("DeoShop"))[1]
    # Local-file secret: generated, persisted, rotation kills old sessions.
    local = SingleAuth(secret="", data_dir=str(tmp_path))
    old = local.issue("PocketProRoot")
    assert local.verify(old, app="PocketProRoot")[0] is True
    assert local.rotate()["ok"] is True
    fresh = SingleAuth(secret="", data_dir=str(tmp_path))
    assert fresh.verify(old, app="PocketProRoot")[0] is False
    assert "no token" in local.status()["plain"]
    assert local._secret() not in str(local.status())


def test_scope_loopback_lan_optin_public_refused(monkeypatch):
    assert scope_ok("http://127.0.0.1:3009")[0] is True
    monkeypatch.delenv("ROOT_LAN_DISCOVERY", raising=False)
    assert scope_ok("http://192.168.1.169:3009")[0] is False
    monkeypatch.setenv("ROOT_LAN_DISCOVERY", "1")
    assert scope_ok("http://192.168.1.169:3009")[0] is True
    assert scope_ok("http://8.8.8.8:3009")[0] is False
    assert scope_ok("https://example.com")[0] is False


def _stub_apps(auth):
    """Stub PocketPros on different ports: accepted / not-configured /
    wrong-identity / down. Records every header seen."""
    seen = []

    def http(url, payload=None, headers=None):
        seen.append((url, dict(headers or {})))
        if ":3109/" in url:  # DeoShop stub, verifier adopted
            if url.endswith("/health"):
                return 200, {"app": "DeoShop"}
            token = (headers or {}).get(HEADER, "")
            ok, _ = auth.verify(token, app="DeoShop")
            return (200, {"app": "DeoShop", "single_auth": "accepted"}) if ok \
                else (401, {"single_auth": "rejected"})
        if ":3101/" in url:  # PocketProRE stub, no verifier yet
            if url.endswith("/health"):
                return 200, {"app": "PocketProRE"}
            return 404, {}
        if ":3100/" in url:  # foreign app holding the port
            return 200, {"app": "SomethingElse"}
        raise ConnectionError("down")

    return http, seen


def test_dee_api_access_per_app_honest_status(tmp_path):
    auth = _auth(tmp_path)
    http, seen = _stub_apps(auth)
    client = DeeApiClient(auth=auth, http=http)
    assert client.probe_auth("DeoShop", ["http://127.0.0.1:3109"])[
        "auth_status"] == "auth-accepted"
    row = client.probe_auth("PocketProRE", ["http://127.0.0.1:3101"])
    assert row["auth_status"] == "reachable-not-configured"
    assert "never faked" in row["auth_plain"]
    row = client.probe_auth("PocketProSBA", ["http://127.0.0.1:3100"])
    assert row["auth_status"] == "wrong-identity-refused"
    assert client.probe_auth("PocketProMedia", ["http://127.0.0.1:3199"])[
        "auth_status"] == "unreachable"
    # Credential: header only, never URL, never to the foreign identity.
    assert all(HEADER not in url and "v1." not in url for url, _ in seen)
    foreign = [h for url, h in seen if ":3100/" in url]
    assert foreign and all(HEADER not in h for h in foreign)
    sent = [h[HEADER] for url, h in seen if HEADER in h]
    assert sent and all(auth.verify(t)[0] for t in sent)


def test_dashboard_metadata_carries_auth_status_and_view_app(tmp_path):
    auth = _auth(tmp_path)
    http, _ = _stub_apps(auth)

    def health(url):
        code, body = http(url)
        if code != 200:
            raise ConnectionError(url)
        return body

    dash = dashboard(http=health, auth_client=DeeApiClient(auth=auth, http=http),
                     registered={"DeoShop": {"base_url": "http://127.0.0.1:3109"},
                                 "PocketProRE": {"base_url": "http://127.0.0.1:3101"}},
                     docker_runner=lambda: (_ for _ in ()).throw(OSError("x")))
    assert dash["count"] == len(APPS)  # dynamic
    by = {a["name"]: a for a in dash["apps"]}
    assert by["DeoShop"]["auth_status"] == "auth-accepted"
    assert by["DeoShop"]["api_base"] == "http://127.0.0.1:3109"
    assert by["DeoShop"]["view_url"] == "http://127.0.0.1:3109"
    assert by["PocketProRE"]["auth_status"] == "reachable-not-configured"
    assert dash["auth_accepted"] == ["DeoShop"]
    assert "no token" in dash["plain"]
    assert auth._secret() not in str(dash)


def test_root_verifier_endpoints_and_dee_ask(client, monkeypatch, tmp_path):
    secret = _secrets.token_urlsafe(32)
    monkeypatch.setenv("POCKETPRO_SINGLE_AUTH_SECRET", secret)
    monkeypatch.setenv("ROOT_ADMIN_DATA", str(tmp_path))
    auth = SingleAuth(secret=secret, data_dir=str(tmp_path))
    r = client.get("/api/concierge/auth-status",
                   headers={HEADER: auth.issue("PocketProRoot")})
    assert r.status_code == 200
    assert r.get_json()["single_auth"] == "accepted"
    r = client.get("/api/concierge/auth-status")
    assert r.status_code == 401
    assert r.get_json()["single_auth"] == "rejected"
    r = client.get("/api/concierge/single-auth/status")
    body = r.get_json()
    assert body["configured"] is True and secret not in str(body)
    r = client.post("/api/concierge/single-auth/rotate", json={})
    assert r.status_code == 400  # confirm first
    r = client.post("/api/concierge/ask", json={"text": "single auth"})
    body = r.get_json()
    assert "single-auth:" in body["reply"] and "View app:" in body["reply"]
    assert "no token" in body["reply"]
    assert body["always_infers"] is True
    home = client.get("/").get_data(as_text=True)
    assert "Single auth:" in home and "API base" in home
    assert "details" in home  # collapsed, click opens metadata
