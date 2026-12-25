"""
Multi-provider LLM fallback chain for WhiteLabelRAG.

Free inference preferred (Deo 2026-12-25): local Ollama first
(free, only when OLLAMA_ENABLED is set), then Groq free tier,
then Gemini as the paid-capable fallback — honest cost labels in
status, never a silent paid call ahead of a free rung. Every rung after Gemini is stdlib-only
(urllib) — no new dependencies. A rung with no key configured is
skipped.

The chain is used by LLMFactory.generate_response, so every caller
(rag_manager, concierge, task_assistant, search_agent) gets the
fallback for free. ChainLLM.last_provider records which rung
answered the most recent call; /api/llm/status exposes it.
"""

import json
import logging
import os
import urllib.error
import urllib.request

logger = logging.getLogger(__name__)

# Provider defaults — the same values the PocketPro chain uses.
GROQ_BASE_URL = "https://api.groq.com/openai/v1"
GROQ_MODEL_DEFAULT = "openai/gpt-oss-20b"
OLLAMA_HOST_DEFAULT = "http://localhost:11434"
OLLAMA_MODEL_DEFAULT = "llama3.1"

# One rung gets this long before the chain moves on. Deliberately
# bounded: a hung provider must not wedge the request.
REQUEST_TIMEOUT = 30

# Chain order, matching the PocketPro standard chain.
CHAIN_ORDER = ["ollama", "groq", "gemini"]
# Honest cost class per rung: free rungs run first; gemini may
# bill beyond its free tier, so it is the named paid fallback.
COST_CLASS = {"ollama": "free (local)", "groq": "free tier",
              "gemini": "paid-capable fallback"}


def _clean(value):
    v = (value or "").strip().strip("\ufeff").strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
        v = v[1:-1].strip()
    return v
def is_placeholder(value):
    v = _clean(value).lower()
    return (not v) or v.startswith("your-") or v.endswith("-here") \
        or "placeholder" in v or "changeme" in v or v in ("example", "xxx", "test", "none", "null")
def real_key(name):
    v = _clean(os.environ.get(name, ""))
    return "" if is_placeholder(v) else v
def groq_key():
    """GROQ_API_KEY, with GROQ_KEY alias (copied .env files vary)."""
    return real_key("GROQ_API_KEY") or real_key("GROQ_KEY")
def groq_key_source():
    if real_key("GROQ_API_KEY"): return "GROQ_API_KEY"
    if real_key("GROQ_KEY"): return "GROQ_KEY"
    return None
def gemini_key():
    """GEMINI_API_KEY, with GOOGLE_API_KEY as documented alias."""
    return real_key("GEMINI_API_KEY") or real_key("GOOGLE_API_KEY")
def gemini_key_source():
    if real_key("GEMINI_API_KEY"): return "GEMINI_API_KEY"
    if real_key("GOOGLE_API_KEY"): return "GOOGLE_API_KEY"
    return None
def _redact(text):
    out = str(text)
    for name in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "GROQ_API_KEY", "GROQ_KEY"):
        v = _clean(os.environ.get(name, ""))
        if v: out = out.replace(v, "[redacted]")
    out = out.splitlines()[0] if out.splitlines() else out
    return out[:200]
def _env_flag(name):
    return os.environ.get(name, "").strip().lower() in ("1", "true", "yes", "on")


class ChainLLM:
    """Ordered LLM fallback chain. All methods are classmethods."""

    last_provider = None
    last_error = None
    provider_errors = {}
    attempts = 0
    successes = 0
    failures = 0
    last_trace = []  # per-rung outcome of latest call, in order

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    @classmethod
    def generate(cls, prompt, system_prompt=None, temperature=0.2,
                 max_tokens=1024, task="general"):
        """Try each rung in order.

        Returns (text, provider) on the first success, or (None, None)
        when every rung failed or was unconfigured. The caller falls
        back to retrieved text in that case.
        """
        cls.attempts += 1
        cls.last_trace = []
        for name in CHAIN_ORDER:
            if not cls._is_configured(name):
                cls.last_trace.append({"provider": name, "outcome": "not configured"})
                continue
            try:
                text = cls._call_rung(name, prompt, system_prompt,
                                      temperature, max_tokens, task)
            except Exception as exc:  # noqa: BLE001 - one rung must not kill the chain
                err = _redact(exc)
                logger.warning("LLM rung %s failed: %s", name, err)
                cls.provider_errors[name] = err
                cls.last_error = "%s: %s" % (name, err)
                cls.last_trace.append({"provider": name, "outcome": "failed", "error": err})
                continue
            if text:
                cls.last_provider = name
                cls.successes += 1
                cls.last_error = None
                cls.provider_errors.pop(name, None)
                cls.last_trace.append({"provider": name, "outcome": "answered"})
                for later in CHAIN_ORDER[CHAIN_ORDER.index(name)+1:]:
                    cls.last_trace.append({"provider": later, "outcome": "not needed"})
                logger.info("LLM answered via %s", name)
                return text, name
            cls.provider_errors[name] = "returned no text"
            cls.last_error = "%s: returned no text" % name
            cls.last_trace.append({"provider": name, "outcome": "failed", "error": "returned no text"})
            logger.warning("LLM rung %s returned no text", name)
        cls.last_provider = None
        cls.failures += 1
        return None, None

    @classmethod
    def providers(cls):
        """Ordered provider descriptors for /api/llm/status,
        free rungs first, paid-capable fallback last."""
        return sorted([
            {
                "name": "gemini", "cost": COST_CLASS["gemini"],
                "available": bool(gemini_key()),
                "configured": bool(gemini_key()),
                "key_source": gemini_key_source(),
                "model": os.environ.get("GEMINI_MODEL", "") or "gemini-2.5-flash",
            },
            {
                "name": "groq", "cost": COST_CLASS["groq"],
                "available": bool(groq_key()),
                "configured": bool(groq_key()),
                "key_source": groq_key_source(),
                "model": os.environ.get("GROQ_MODEL", GROQ_MODEL_DEFAULT),
            },
            {
                "name": "ollama", "cost": COST_CLASS["ollama"],
                "available": _env_flag("OLLAMA_ENABLED"),
                "configured": _env_flag("OLLAMA_ENABLED"),
                "key_source": "OLLAMA_ENABLED" if _env_flag("OLLAMA_ENABLED") else None,
                "model": os.environ.get("OLLAMA_MODEL", OLLAMA_MODEL_DEFAULT),
            },
        ], key=lambda p: CHAIN_ORDER.index(p["name"]))

    @classmethod
    def status(cls):
        """Chain status for /api/llm/status."""
        configured = next((p["name"] for p in cls.providers() if p["available"]), None)
        return {
            "provider": cls.last_provider or configured,
            "last_provider": cls.last_provider,
            "configured_provider": configured,
            "setup": (None if not cls.last_error else
                      "Provider call failed: %s. Rungs: %s. Check the key is valid, the model exists, and quota/network, then restart." % (
                          cls.last_error,
                          "; ".join(
                              "%s %s" % (p["name"], ("failed" if p["name"] in cls.provider_errors
                                                     else "configured" if p["configured"]
                                                     else "not configured"))
                              for p in cls.providers())))
                     if configured else "No LLM key configured. Free first: set OLLAMA_ENABLED=1 (local, free) or add GROQ_API_KEY (free tier) to whitelabel-rag/.env; GEMINI_API_KEY (or GOOGLE_API_KEY) is the paid-capable fallback. Placeholder values do not count. Then restart.",
            "attempts": cls.attempts, "successes": cls.successes, "failures": cls.failures,
            "providers": cls.providers(),
            "chain": list(CHAIN_ORDER),
            "cost_policy": "free inference preferred: ollama (local) -> groq (free tier) -> gemini (paid-capable fallback, honest label)",
            "last_error": cls.last_error,
            "provider_errors": dict(cls.provider_errors),
            "last_trace": list(cls.last_trace),
            "verify": " → ".join("%s: %s" % (t["provider"], t["outcome"]) for t in cls.last_trace) or "not attempted yet — ask Dee a general question, then refresh /api/llm/status",
        }

    # ------------------------------------------------------------------
    # Rung dispatch
    # ------------------------------------------------------------------
    @classmethod
    def _is_configured(cls, name):
        if name == "gemini":
            return bool(gemini_key())
        if name == "groq":
            return bool(groq_key())
        if name == "ollama":
            return _env_flag("OLLAMA_ENABLED")
        return False

    @classmethod
    def _call_rung(cls, name, prompt, system_prompt, temperature,
                   max_tokens, task):
        if name == "gemini":
            return cls._call_gemini(prompt, system_prompt, temperature,
                                    max_tokens, task)
        if name == "groq":
            return cls._call_openai_compatible(
                GROQ_BASE_URL, groq_key(),
                os.environ.get("GROQ_MODEL", GROQ_MODEL_DEFAULT),
                prompt, system_prompt, temperature, max_tokens)
        if name == "ollama":
            return cls._call_ollama(prompt, system_prompt, temperature,
                                    max_tokens)
        raise ValueError("unknown LLM rung: %s" % name)

    # ------------------------------------------------------------------
    # Rungs
    # ------------------------------------------------------------------
    @classmethod
    def _call_gemini(cls, prompt, system_prompt, temperature, max_tokens,
                     task):
        """Gemini rung, reusing LLMFactory's model selection."""
        # Deferred import: llm_factory imports this module.
        from app.services.llm_factory import LLMFactory

        import google.generativeai as genai

        llm = LLMFactory.get_llm(task)
        full_prompt = prompt
        if system_prompt:
            full_prompt = "System: %s\n\nUser: %s" % (system_prompt, prompt)
        generation_config = genai.types.GenerationConfig(
            temperature=temperature,
            max_output_tokens=max_tokens,
        )
        # Bound the call twice. request_options bounds the RPC itself,
        # but a hung Gemini request can stall before the RPC starts
        # (TLS/proxy handshake retries), which that timeout does not
        # cover — the live query proved it: 240s with no timeout fired.
        # So the call also runs in a worker thread with a wall-clock
        # timeout; on expiry the rung fails and the chain moves on.
        # The stray thread is left running (daemon) and does not block.
        from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError

        def _do_call():
            return llm.generate_content(
                full_prompt, generation_config=generation_config,
                request_options={"timeout": REQUEST_TIMEOUT})

        executor = ThreadPoolExecutor(max_workers=1)
        future = executor.submit(_do_call)
        try:
            response = future.result(timeout=REQUEST_TIMEOUT)
        except FuturesTimeoutError:
            raise RuntimeError(
                "Gemini call timed out after %ss" % REQUEST_TIMEOUT) from None
        finally:
            executor.shutdown(wait=False, cancel_futures=True)
        return response.text

    @classmethod
    def _call_openai_compatible(cls, base_url, api_key, model, prompt,
                                system_prompt, temperature, max_tokens):
        """Groq rung (OpenAI-compatible chat completions)."""
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        payload = json.dumps({
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }).encode("utf-8")
        request = urllib.request.Request(
            base_url.rstrip("/") + "/chat/completions",
            data=payload,
            headers={
                "Content-Type": "application/json",
                "Authorization": "Bearer %s" % api_key,
                "User-Agent": "WhiteLabelRAG/1.0",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT) as resp:
                body = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", "replace")[:300]
            raise RuntimeError("HTTP %s: %s" % (exc.code, detail)) from exc
        choices = body.get("choices") or []
        if not choices:
            raise RuntimeError("no choices in response: %s" % str(body)[:300])
        content = ((choices[0].get("message") or {}).get("content") or "").strip()
        if not content:
            raise RuntimeError("empty content in response")
        return content

    @classmethod
    def _call_ollama(cls, prompt, system_prompt, temperature, max_tokens):
        """Local Ollama rung. Only reached when OLLAMA_ENABLED is set."""
        host = os.environ.get("OLLAMA_HOST", OLLAMA_HOST_DEFAULT).rstrip("/")
        model = os.environ.get("OLLAMA_MODEL", OLLAMA_MODEL_DEFAULT)
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        payload = json.dumps({
            "model": model,
            "messages": messages,
            "stream": False,
            "options": {"temperature": temperature},
        }).encode("utf-8")
        request = urllib.request.Request(
            host + "/api/chat",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT) as resp:
                body = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", "replace")[:300]
            raise RuntimeError("HTTP %s: %s" % (exc.code, detail)) from exc
        content = ((body.get("message") or {}).get("content") or "").strip()
        if not content:
            raise RuntimeError("empty content in response")
        return content
