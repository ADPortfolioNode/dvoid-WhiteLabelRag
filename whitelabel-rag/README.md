# PocketProRoot — Dee (DeoistHost)

One front door: talk to Dee. Chat is the face and main IO on every
page; Dee routes to the PocketPro apps, searches, reads/edits
allowlisted files with your confirm, and always shows her inference
and exactly one next step. Ease of use priority: less is more, form
follows function, ADD-proof by philosophy (no separate card) — say
"where am i", "park: <thought>", or "confirm" any time.

## Start (one command)

Git Bash:
```
cd "/d/2024 RESET/dvoid-WhiteLabelRag/whitelabel-rag"
git pull origin main
./start.sh
```
Daily start needs no rebuild (seconds). `./start.sh --build` rebuilds
only when the copy changed (cached, smart-skip); `--fresh` is the
explicit slow clean build. PowerShell: `.\start.ps1` (hands off to
Git Bash, verbose). Open the printed network WiFi link first
(`http://LAN-IP:PORT/`, share via WiFi); the 127.0.0.1 local link is
second. Never localhost, never an old tab (Ctrl+F5 if stale).

No LLM key yet? Root still starts; Dee guides setup. Put a real key
in `whitelabel-rag/.env` (never share it): `GEMINI_API_KEY=...` or
`GROQ_API_KEY=...`, or `OLLAMA_ENABLED=1`. Chain: Gemini → Groq →
Ollama, attributed, honest no-key.

## Troubleshooting (one step each)

| Symptom | Just this |
|---|---|
| No output at all | Script didn't run — PowerShell can't run `./start.sh`; use `.\start.ps1` or Git Bash |
| Port busy / old page | Another app holds the port; Root bumps and prints the real network link — open that link |
| Diverged / corrupted copy | Start refuses plainly; restore start.sh + routes.py from origin/main, pull, then `./start.sh --build` |
| Docker not running | Start Docker Desktop, then `./start.sh` again |
| Dee says no LLM | Add a key to `.env` (above), restart; she still routes/searches meanwhile |
| Build taking forever | Don't use `--fresh`; daily `./start.sh`, `--build` only after pull |
| Lost / distracted | Ask Dee "where am i" — she resumes the one next step |

Data persists in Docker volumes (uploads, Chroma, Dee memory/profile/
focus/single-auth in `root_admin_data`). Start prints the network
WiFi link first (share via WiFi; anyone on that WiFi can open Dee)
and the 127.0.0.1 local link second. Legacy names: repo/folder
`dvoid-WhiteLabelRag`/`whitelabel-rag`; product is PocketProRoot,
concierge is Dee. Standards: `docs/` (pillars, checklist, single-auth,
resource search). Tests: `python -m pytest tests -q`.
