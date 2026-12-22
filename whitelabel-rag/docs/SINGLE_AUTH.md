# PocketPro single auth (Root-side, Deo 2026-12-22)

One automatic local auth session so Dee can access PocketPro apps on
different ports via API — click from the init dashboard, and Dee has
the metadata (port / API base) plus single-auth access. **The user
enters no token** (no-token rule).

## How it works in Root

- Secret: `POCKETPRO_SINGLE_AUTH_SECRET` in the local `.env`, or —
  if unset — auto-generated once into the local data file
  `data/root-admin/single-auth-secret.json` (mode 600 where the OS
  allows). Never in chat, repo, tests as a real value, or any URL.
- Session: Dee issues a short-lived HMAC-signed session
  (default 15 min, `POCKETPRO_SINGLE_AUTH_TTL_SECONDS`), sent in the
  `X-PocketPro-Single-Auth` header only — never a URL/query string.
- Guardrails: loopback only by default; private LAN only when
  `ROOT_LAN_DISCOVERY=1` is explicitly set; public addresses refused.
  Dee identity-checks `GET /health` first and **never sends the
  credential to a wrong-identity/foreign app** on that port.
- Rotation: `POST /api/concierge/single-auth/rotate`
  `{"confirmed": true}` (loopback only) regenerates the local secret;
  old sessions stop verifying. If the secret comes from `.env`,
  change it there and restart — Root says so plainly.
- Status (secret-free): `GET /api/concierge/single-auth/status`,
  the dashboard metadata, or ask Dee "single auth" / "dashboard".

## Per-app honest status (dashboard, collapsed → click metadata)

- `auth-accepted` — reachable, identity verified, verifier accepted.
- `reachable-not-configured` — reachable + identity verified, but the
  app does not verify single auth yet. Honest, never faked; View app
  still works, Dee infers the next step.
- `unreachable` — not answering on its ports; start it first.
- `wrong-identity-refused` / `refused-scope` — credential NOT sent.

## Next-touch adoption (other PocketPros — queue note only)

No other repo is changed by this build. When a PocketPro is next
touched, it adopts the verifier:

1. Read the same secret from its own local `.env`
   (`POCKETPRO_SINGLE_AUTH_SECRET`, same value as Root's, set locally
   by Deo — never committed or chatted).
2. `GET /api/concierge/auth-status` with header
   `X-PocketPro-Single-Auth: <session>` →
   `200 {"app": "<AppName>", "single_auth": "accepted"}` or
   `401 {"single_auth": "rejected", ...}`. Verify HMAC-SHA256 over
   the session body, expiry, and audience = that app (reference:
   `app/services/single_auth.py` `SingleAuth.verify`).
3. Guard its concierge API the same way; keep `/health` open for
   identity-check (name only, no data).

Until then the dashboard reports that app reachable-not-configured.
