# Security
PocketProRoot is local-first: start prints the network WiFi link
first for sharing on the home network (anyone on that WiFi can open
Dee — trusted networks only), local 127.0.0.1 link second. API and
socket CORS allow loopback + private LAN origins only, never public. Secrets live only in local `.env` / the persisted
data volume, never in repo or chat. File writes are D:-allowlist,
plan → confirm, backup + ledger + undo; Windows system paths, `.env`
and folder deletes are refused. Single-auth credentials travel in
headers only after /health identity-checks the target app.
Report issues to the repo owner privately; do not post keys or logs
containing them.
