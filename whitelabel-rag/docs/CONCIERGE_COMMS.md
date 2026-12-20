# DeoistHost (Dee) comms port — protocol

Yes: one dedicated comms port so all PocketPro concierges dialogue and
Root tracks step agents. Localhost only, identity-checked, port-standard
+1 walk (base 5099, `ROOT_COMMS_PORT` overrides), plain busy message.

Run: `python scripts/concierge_comms_port.py`
Ready line names PocketProRoot + the resolved localhost port.

## Endpoints (JSON)
- `GET /health` → `{status, app: PocketProRoot, host: DeoistHost, host_short: Dee, service: concierge-comms}`
- `POST /register {name, port, app}` — a concierge joins
- `POST /heartbeat {name}` — stays online
- `POST /thread {title, owner}` → thread with `thread_id`
- `POST /step {thread_id, agent, action, status, detail}` — step-agent tracking
- `POST /message {thread_id, sender, text, to}` — concierge-to-concierge dialogue
- `POST /handoff {thread_id, from_agent, to_agent, note}`
- `GET /board` — concierges + threads with last step
- `GET /thread/<id>` — full transparent thread

Every step/message carries a `plain` line shown in the user's DeoistHost (Dee)
thread. No hidden actions. Same protocol is mirrored in-app under
`/api/concierge/*` on the main Root port.
