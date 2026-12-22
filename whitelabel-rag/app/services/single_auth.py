"""PocketPro single auth — Root-side (Deo 2026-12-22).

ONE automatic local auth session so Dee (and Deo, through Dee) can
access PocketPro apps on different ports via API. No-token rule:
the user enters no token. The secret is generated once and stored
only locally on Deo's machine — env POCKETPRO_SINGLE_AUTH_SECRET
(local .env) or a local data file — never in chat, repo, tests as
a real value, or any URL. Dee sends a short-lived HMAC session in
a header, and only after /health identity-checks as that PocketPro
app on a loopback (or explicitly opted-in LAN) address. Foreign /
wrong-identity / public addresses never receive the credential.
Apps that have not adopted the verifier yet report honestly as
reachable-not-configured (next-touch adoption, docs/SINGLE_AUTH.md)
— never faked as accepted. Brain/body/face/nerves: Dee brain
routes, this is a nerve, dashboard/chat is the face.
"""
import base64, hashlib, hmac, ipaddress, json, os, secrets, time
import urllib.error, urllib.parse, urllib.request

HEADER = "X-PocketPro-Single-Auth"
AUTH_STATUS_PATH = "/api/concierge/auth-status"
DEFAULT_TTL = 15 * 60  # seconds; session expiry, then Dee re-issues


def _b64(raw):
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def _unb64(text):
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


class SingleAuth:
    """Local secret + short-lived signed sessions. Secret never leaves."""

    def __init__(self, secret=None, data_dir=None, ttl=None, clock=time.time):
        self._env_secret = secret if secret is not None else \
            os.environ.get("POCKETPRO_SINGLE_AUTH_SECRET", "").strip()
        self.data_dir = data_dir or os.environ.get(
            "ROOT_ADMIN_DATA", os.path.join(os.getcwd(), "data", "root-admin"))
        self.ttl = int(ttl or os.environ.get(
            "POCKETPRO_SINGLE_AUTH_TTL_SECONDS", DEFAULT_TTL))
        self.clock = clock
        self._file_secret = None

    @property
    def secret_path(self):
        return os.path.join(self.data_dir, "single-auth-secret.json")

    def _secret(self):
        if self._env_secret:
            return self._env_secret
        if self._file_secret:
            return self._file_secret
        try:
            with open(self.secret_path, encoding="utf-8") as f:
                self._file_secret = json.load(f)["secret"]
        except Exception:
            self._file_secret = secrets.token_urlsafe(48)
            os.makedirs(self.data_dir, exist_ok=True)
            with open(self.secret_path, "w", encoding="utf-8") as f:
                json.dump({"secret": self._file_secret,
                           "created_at": int(self.clock()),
                           "note": "Local only. Never commit, chat, or URL."}, f)
            try:
                os.chmod(self.secret_path, 0o600)
            except OSError:
                pass  # Windows ACLs differ; file stays in local data dir
        return self._file_secret

    def status(self):
        """Honest status, secret-free. Safe to render."""
        source = ("local .env (POCKETPRO_SINGLE_AUTH_SECRET)"
                  if self._env_secret else
                  "auto-generated local data file (no token to enter)")
        lan = os.environ.get("ROOT_LAN_DISCOVERY") == "1"
        return {"configured": True, "source": source, "header": HEADER,
                "session_ttl_seconds": self.ttl,
                "scope": ("loopback + opted-in home LAN "
                          "(ROOT_LAN_DISCOVERY=1)" if lan else
                          "loopback only (127.0.0.1/localhost); LAN needs "
                          "ROOT_LAN_DISCOVERY=1 opt-in"),
                "plain": ("Single auth is automatic — you enter no token. "
                          f"Secret lives only in {source}; Dee sends a "
                          f"session that expires in {self.ttl // 60} min, "
                          "in a header (never a URL), only to an app whose "
                          "/health identity-checks as that PocketPro.")}

    def issue(self, app="pocketpro"):
        now = int(self.clock())
        payload = {"iss": "PocketProRoot", "sub": "DeoistHost (Dee)",
                   "aud": app, "scope": "pocketpro.api",
                   "iat": now, "exp": now + self.ttl}
        body = _b64(json.dumps(payload, separators=(",", ":")).encode())
        sig = hmac.new(self._secret().encode(), body.encode(),
                       hashlib.sha256).hexdigest()
        return f"v1.{body}.{sig}"

    def verify(self, token, app=None):
        """Verifier other PocketPros adopt next-touch (same contract)."""
        try:
            version, body, sig = str(token or "").split(".")
            if version != "v1":
                return False, "unknown session version"
            expect = hmac.new(self._secret().encode(), body.encode(),
                              hashlib.sha256).hexdigest()
            if not hmac.compare_digest(sig, expect):
                return False, "bad signature"
            payload = json.loads(_unb64(body))
        except Exception:
            return False, "malformed session"
        if payload.get("exp", 0) <= int(self.clock()):
            return False, "session expired — Dee re-issues automatically"
        if app and payload.get("aud") not in (app, "pocketpro"):
            return False, f"session is for {payload.get('aud')}, not {app}"
        return True, "accepted"

    def rotate(self):
        """New local secret; old sessions die. Env secret: edit .env."""
        if self._env_secret:
            return {"ok": False, "plain": "Secret comes from local .env "
                    "(POCKETPRO_SINGLE_AUTH_SECRET) — change it there and "
                    "restart; nothing rotated here, nothing faked."}
        self._file_secret = None
        try:
            os.unlink(self.secret_path)
        except OSError:
            pass
        self._secret()
        return {"ok": True, "plain": "Single-auth secret rotated locally; "
                "old sessions no longer verify. You entered no token."}


def scope_ok(base_url):
    """Loopback always; private LAN only on explicit opt-in; else no."""
    host = (urllib.parse.urlparse(base_url).hostname or "").lower()
    if host in ("127.0.0.1", "localhost", "::1"):
        return True, "loopback"
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return False, f"'{host}' is not a loopback/LAN address — refused"
    if ip.is_loopback:
        return True, "loopback"
    if ip.is_private and os.environ.get("ROOT_LAN_DISCOVERY") == "1":
        return True, "opted-in home LAN"
    if ip.is_private:
        return False, ("LAN address but ROOT_LAN_DISCOVERY is not 1 — "
                       "credential not sent off loopback")
    return False, "public address — credential never sent there"


def _default_http(url, payload=None, headers=None, timeout=2):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(
        url, data=data,
        headers={"Content-Type": "application/json", **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode("utf-8", "replace"))
        except Exception:
            return e.code, {}


class DeeApiClient:
    """Dee calls a PocketPro API: scope -> identity -> credential."""

    def __init__(self, auth=None, http=None):
        self.auth = auth or SingleAuth()
        self.http = http or _default_http  # http(url,payload,headers)->(code,dict)

    def _identity(self, app, base):
        ok, why = scope_ok(base)
        if not ok:
            return "refused-scope", why
        try:
            code, health = self.http(base + "/health")
        except Exception:
            return "unreachable", f"{app} not answering at {base}"
        if code != 200 or str(health.get("app", "")).lower() != app.lower():
            return ("wrong-identity-refused",
                    f"{base} answered as '{health.get('app')}', not {app} "
                    "— credential NOT sent to a foreign identity")
        return "reachable", f"identity verified at {base}"

    def probe_auth(self, app, bases):
        """Per-app honest auth status; credential only post-identity."""
        last = {"app": app, "auth_status": "unreachable",
                "api_base": bases[0] if bases else "",
                "auth_plain": f"{app} unreachable on its ports — start it "
                              "(Git Bash, its folder, ./start.sh --build), "
                              "then Dee can access it via API."}
        for base in dict.fromkeys(bases):
            state, why = self._identity(app, base)
            if state == "unreachable":
                continue
            if state != "reachable":
                return {"app": app, "auth_status": state, "api_base": base,
                        "auth_plain": why + ". Next: check what holds that "
                        "port; its start.sh bumps plain-busy to the next."}
            try:
                code, body = self.http(
                    base + AUTH_STATUS_PATH,
                    headers={HEADER: self.auth.issue(app)})
            except Exception:
                code, body = 0, {}
            if code == 200 and (body.get("single_auth") == "accepted"
                                or body.get("auth") == "accepted"):
                return {"app": app, "auth_status": "auth-accepted",
                        "api_base": base,
                        "auth_plain": f"Reachable + single auth accepted "
                                      f"at {base} — Dee can access {app} "
                                      "via API, you entered no token."}
            return {"app": app, "auth_status": "reachable-not-configured",
                    "api_base": base,
                    "auth_plain": f"Reachable at {base}, but {app} does not "
                                  "verify single auth yet (auth check "
                                  f"answered {code or 'nothing'}) — honest "
                                  "not-configured, never faked. It adopts "
                                  "the verifier next time it's touched "
                                  "(docs/SINGLE_AUTH.md); View app still "
                                  "works and Dee infers the next step."}
        return last

    def call(self, app, base, path, payload=None):
        """Identity-checked API call with single-auth header."""
        state, why = self._identity(app, base)
        if state != "reachable":
            raise PermissionError(why)
        code, body = self.http(base + path, payload,
                               headers={HEADER: self.auth.issue(app)})
        if code >= 400:
            raise RuntimeError(f"{app} {path} answered {code}: "
                               f"{body.get('error', 'no detail')}")
        return body
