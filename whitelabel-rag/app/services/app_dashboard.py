"""Dee init dashboard: PocketPro apps, ports, access (Deo 2026-12-22).

Dee accesses each PocketPro on its own port, identity-checked —
never port alone. Dashboard lists every build collapsed; click opens
metadata incl. a View app link. Docker Desktop prompt first: builds
that run via Docker Compose need Docker Desktop started on Deo's
machine; Dee prompts, never starts it silently. Patterns: routing +
adapter (Root-side only, apps unchanged), observability (status is
probed, not claimed), guardrails (wrong identity refused), facade
(chat/dashboard is the face), human-in-the-loop (start = confirm).
"""
import os, subprocess

# Recorded ports (Deo machine): SBA 3000, RE 3001, NYGames 3002,
# WS 3003, DeoShop 3009, Root 5001, FSA 5007, Media 8000 (Chroma may
# hold 8000/8001, Media bumps plain-busy to next free).
APPS = [
    {"name": "PocketProRoot", "repo": "ADPortfolioNode/dvoid-WhiteLabelRag",
     "path": "D:/2024 RESET/dvoid-WhiteLabelRag/whitelabel-rag",
     "ports": [5001], "docker": True,
     "does": "Dee concierge, timeline, routing to every PocketPro"},
    {"name": "DeoShop", "repo": "ADPortfolioNode/DeoShop",
     "path": "D:/2026build/DeoShop", "ports": [3009, 5009],
     "docker": True, "does": "Retail flip, wholesale, Printful buy-in"},
    {"name": "PocketProRE", "repo": "ADPortfolioNode/PocketProRE",
     "path": "D:/2026build/PocketProRE", "ports": [3001, 8003],
     "docker": True, "does": "Real estate rent/buy/flip, title + legal assist"},
    {"name": "PocketProMedia", "repo": "ADPortfolioNode/PocketProMedia",
     "path": "D:/2026build/PocketProMedia", "ports": [8000, 8002],
     "docker": True, "does": "yoozit RSS media, A-Z feeds, ratings"},
    {"name": "PocketProNYGames", "repo": "ADPortfolioNode/PocketProNYL",
     "path": "D:/2024 RESET/PocketProNYL", "ports": [3002, 5002],
     "docker": True, "does": "NY lottery games, guided no-jargon"},
    {"name": "PocketProWS", "repo": "ADPortfolioNode/PocketProWS",
     "path": "D:/2024 RESET/pocketprows", "ports": [3003, 5003],
     "docker": True, "does": "Recruiter workstation, exact review before send"},
    {"name": "PocketProSBA", "repo": "ADPortfolioNode/PocketProSBA",
     "path": "D:/2024 RESET/PocketProSBA", "ports": [3000, 5000],
     "docker": True, "does": "Small-business / SBIR grant compliance (held)"},
    {"name": "PocketProFSA", "repo": "ADPortfolioNode/PocketProFSA",
     "path": "D:/housing", "ports": [5007],
     "docker": False, "does": "Multimedia/document assistant"},
]

DOCKER_PROMPT = ("Init check, Deo: is Docker Desktop running? Builds "
                 "marked Docker need it started first (whale icon steady, "
                 "not animating), then Git Bash in the app folder, "
                 "./start.sh --build. I prompt — I never start Docker "
                 "Desktop or an app silently; start is your confirm.")

def docker_status(runner=None):
    """Bounded, honest: ok / not answering / unknown. Never faked."""
    runner = runner or (lambda: subprocess.run(
        ["docker", "info", "--format", "{{.ServerVersion}}"],
        capture_output=True, text=True, timeout=5))
    try:
        r = runner()
        out = (getattr(r, "stdout", "") or "").strip()
        if getattr(r, "returncode", 1) == 0 and out:
            return {"docker": "answering", "version": out,
                    "plain": f"Docker is answering (server {out})."}
        return {"docker": "not-answering",
                "plain": "Docker is not answering here — start Docker "
                         "Desktop, wait for the whale to steady, then "
                         "start the app. Nothing was started for you."}
    except Exception as e:
        return {"docker": "unknown",
                "plain": f"Docker status unknown plainly ({type(e).__name__}) "
                         "— check Docker Desktop yourself; I won't fake it."}

def app_rows(http=None, registered=None, auth_client=None):
    """Probe each app's ports, identity-checked. http(url)->dict.
    auth_client (DeeApiClient) adds per-app single-auth status:
    auth-accepted / reachable-not-configured / unreachable /
    wrong-identity-refused — probed, never faked."""
    registered = registered or {}
    rows = []
    for app in APPS:
        bases = []
        reg = registered.get(app["name"]) or {}
        if reg.get("base_url"):
            bases.append(reg["base_url"].rstrip("/"))
        elif reg.get("port"):
            bases.append(f"http://127.0.0.1:{reg['port']}")
        bases += [f"http://127.0.0.1:{p}" for p in app["ports"]]
        status, view, note = "not-running", bases[0], (
            "Not answering on its ports — start it (Git Bash, its "
            "folder, ./start.sh --build), then View app.")
        if http is not None:
            for base in dict.fromkeys(bases):
                try:
                    health = http(base + "/health")
                except Exception:
                    continue
                if str(health.get("app", "")).lower() == app["name"].lower():
                    status, view = "running", base
                    note = f"Identity verified: {base}/health names {app['name']}."
                    break
                status = "wrong-identity"
                note = (f"{base} answered as '{health.get('app')}', not "
                        f"{app['name']} — wrong app on that port, not used. "
                        "Its start.sh bumps plain-busy to the next port.")
        auth = (auth_client.probe_auth(app["name"], bases)
                if auth_client is not None else
                {"auth_status": "reachable" if status == "running" else "unreachable",
                 "api_base": view,
                 "auth_plain": ("Reachable; single auth not probed in "
                                "this view — ask Dee 'single auth'."
                                if status == "running" else
                                "Unreachable — start it, then Dee accesses "
                                "it via API with single auth.")})
        rows.append({**app, "status": status, "view_url": view,
                     "api_base": auth["api_base"],
                     "auth_status": auth["auth_status"],
                     "auth_plain": auth["auth_plain"],
                     "verified": status == "running", "note": note,
                     "start": f'cd "{app["path"]}" && git pull origin main '
                              f"&& ./start.sh --build",
                     "pillars": ["routing", "adapter", "observability",
                                 "guardrails", "facade",
                                 "human-in-the-loop"]})
    return rows

def dashboard(http=None, registered=None, docker_runner=None, auth_client=None):
    rows = app_rows(http=http, registered=registered, auth_client=auth_client)
    from app.services.single_auth import SingleAuth
    single = (auth_client.auth if auth_client is not None else SingleAuth()).status()
    accepted = [r["name"] for r in rows if r["auth_status"] == "auth-accepted"]
    running = [r["name"] for r in rows if r["status"] == "running"]
    return {"app": "PocketProRoot", "host": "DeoistHost (Dee)",
            "docker_prompt": DOCKER_PROMPT,
            "docker": docker_status(docker_runner),
            "count": len(rows), "running": running,
            "single_auth": single, "auth_accepted": accepted,
            "apps": rows,
            "plain": (f"{len(rows)} PocketPro builds listed collapsed — "
                      f"click one for metadata + View app link. "
                      f"Running now (identity-verified): "
                      f"{', '.join(running) or 'none probed running'}. "
                      f"Single auth: automatic, no token to enter; "
                      f"accepted by {', '.join(accepted) or 'none yet'} "
                      f"(others honest reachable/not-configured/"
                      f"unreachable per app). " + DOCKER_PROMPT)}
