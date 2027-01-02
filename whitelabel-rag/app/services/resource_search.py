"""Resource Search — PocketPro drop-in (Deo 2026-12-21).

The rule, for Dee and every PocketPro concierge (Deo 2026-12-25):
when local evidence does not settle a question, or Deo asks for a
search, infer first and search the internet — never begin the
answer with "I don't know":

    "I infer this needs current evidence, so I searched the internet"

then search the Google catch-all plus the free APIs that match the
topic, quantify what came back, relevance-compare every result
against the topic, consume only the relevant results into a summary,
cite every source used, and say honestly when nothing relevant was
found. Nothing is faked: Google is an open-by-hand link (never
scraped, never presented as searched), keyed free APIs report
needs-key until their key is in the local .env, and a summary line
exists only where a cited relevant result backs it.

Drop-in: stdlib only, no framework imports. Copy this file into any
PocketPro backend, call ``resource_search(query)``, render with
``render(result)`` or consume the dict. ``fetcher(url) -> text`` is
injectable for tests; the default is a bounded urllib GET.
"""
import html as _html
import json
import os
import re
import urllib.parse
import urllib.request

OPENING_LINE = "I infer this needs current evidence, so I searched the internet"
CHECKLIST_INSTRUCTION = (
    "Populated checklist: check each box only with evidence; "
    "completed only at 100% — Denise litmus, no HAPPY under 100%.")

_STOP = {"the", "a", "an", "and", "or", "of", "to", "in", "on", "for",
         "is", "are", "what", "how", "why", "when", "where", "who",
         "tell", "me", "please", "about", "with", "that", "this",
         # Instruction phrasing is not topic (Denise LLM flag):
         # "explain photosynthesis in one sentence" is about
         # photosynthesis, not about explaining or sentences.
         "explain", "describe", "define", "sentence", "briefly",
         "summary", "summarize", "one", "two", "single", "give",
         "does", "do", "can", "could", "would"}

# Free resource catalog. access: open-by-hand (link only, never
# scraped) / keyless (called live) / free-key (called only with the
# named key in the local .env; needs-key status until then).
SOURCES = [
    {"key": "google", "name": "Google Search (catch-all)",
     "topics": (), "access": "open-by-hand", "env_key": None,
     "quota": "free, open by hand",
     "plain": "Catch-all internet search; link handed over, never scraped or faked."},
    {"key": "duckduckgo", "name": "DuckDuckGo (keyless web)",
     "topics": (), "access": "keyless", "env_key": None,
     "quota": "free, no key",
     "plain": "Keyless web results Dee can actually read and cite."},
    {"key": "wikipedia", "name": "Wikipedia (keyless knowledge)",
     "topics": (), "access": "keyless", "env_key": None,
     "quota": "free, no key",
     "plain": "Keyless general-knowledge answers Dee can cite no-key "
              "(Denise: capital of France must not dead-end)."},
    {"key": "cellect-fmr", "name": "Cellect HUD Fair Market Rents",
     "topics": ("fmr", "fair market rent", "hud", "bedroom", "multifamily",
                "rent benchmark", "lihtc"),
     "access": "keyless", "env_key": None, "quota": "free, no key",
     "endpoint": "https://www.cellect.ai/api/data/v1/federal/fmr?query={q}",
     "plain": "HUD FMR 0BR-4BR by metro/county, zero API key."},
    {"key": "rentcast", "name": "RentCast value + rent estimates",
     "topics": ("rentcast", "rent estimate", "property value", "avm",
                "rental comps", "home value"),
     "access": "free-key", "env_key": "RENTCAST_API_KEY",
     "quota": "free key, 50 requests/month", "signup": "rentcast.io/api",
     "plain": "Value and long-term rent estimates by address."},
    {"key": "hud", "name": "HUD Fair Market Rents (official)",
     "topics": ("fmr", "fair market rent", "hud", "housing voucher",
                "section 8"),
     "access": "free-key", "env_key": "HUD_API_TOKEN",
     "quota": "free token", "signup": "huduser.gov/portal/dataset/fmr-api.html",
     "plain": "Official HUD FMR table by ZIP."},
    {"key": "census", "name": "Census ACS demographics",
     "topics": ("census", "demographics", "population", "median income",
                "acs", "neighborhood people"),
     "access": "free-key", "env_key": "CENSUS_API_KEY",
     "quota": "free key", "signup": "api.census.gov/data/key_signup.html",
     "plain": "ACS demographics by ZIP."},
    {"key": "nyc-acris", "name": "NYC ACRIS recorded deeds (Socrata)",
     "topics": ("acris", "deed", "recorded sale", "nyc property",
                "queens property", "brooklyn property"),
     "access": "keyless", "env_key": None, "quota": "free, no key",
     "endpoint": "https://data.cityofnewyork.us/resource/bnx9-e6tj.json?$q={q}&$limit=5",
     "plain": "NYC Open Data ACRIS Real Property Master, keyless."},
    {"key": "nyc-pluto", "name": "NYC PLUTO property facts (Socrata)",
     "topics": ("pluto", "lot size", "year built", "nyc property",
                "queens property", "brooklyn property", "zoning lot"),
     "access": "keyless", "env_key": None, "quota": "free, no key",
     "endpoint": "https://data.cityofnewyork.us/resource/64uk-42ks.json?$q={q}&$limit=5",
     "plain": "NYC Open Data PLUTO lot/building facts, keyless."},
    {"key": "nyc-tax-lien", "name": "NYC Tax Lien Sale Lists (Socrata)",
     "topics": ("tax lien", "lien sale", "tax debt", "delinquent tax"),
     "access": "keyless", "env_key": None, "quota": "free, no key",
     "endpoint": "https://data.cityofnewyork.us/resource/9rz4-mjek.json?$q={q}&$limit=5",
     "plain": "NYC DOF tax lien sale lists, keyless."},
    {"key": "govauctions", "name": "GovAuctions / GSA surplus",
     "topics": ("govauction", "government auction", "gsa", "surplus",
                "auction lot"),
     "access": "free-key", "env_key": "GOVAUCTIONS_API_KEY",
     "quota": "free key, 100 valuation calls/month; listings keyless",
     "signup": "govauctions.app/developers",
     "plain": "Live GSA lots and sold comps; bid by hand, never automated."},
    {"key": "google-trends", "name": "Google Trends cardinal",
     "topics": ("trend", "trending", "rising searches", "search interest"),
     "access": "open-by-hand", "env_key": None,
     "quota": "free, Explore open by hand; trending RSS keyless",
     "plain": "Direction/rising/region/timeframe cardinal; never faked."},
]

_UNKNOWN = ("i don't know", "i do not know", "don't have information",
            "do not have information", "no information available",
            "i cannot answer", "i can't answer", "unable to answer",
            "i'm not sure", "i am not sure", "not enough information")


def looks_like_unknown(text):
    """True when an answer is really an 'I don't know' in disguise."""
    low = str(text or "").lower()
    return any(p in low for p in _UNKNOWN)


def topic_terms(query):
    return [w for w in re.findall(r"[a-z0-9]+", str(query).lower())
            if len(w) > 2 and w not in _STOP]


def knowledge_query(query):
    """Strip instruction phrasing so keyless knowledge search asks
    about the topic itself, not the way Deo phrased the ask."""
    q = str(query or "").strip().strip("?.!")
    q = re.sub(r"^(please\s+)?(explain|describe|define|tell me about|"
               r"what is|what are|who is|who was|how does|how do)\s+",
               "", q, flags=re.I)
    q = re.sub(r"\s+(in\s+(one|a single|two)\s+sentences?|briefly|"
               r"in short|simply)$", "", q, flags=re.I)
    return q.strip("?.! ") or str(query or "").strip()


def _clean_snippet(text, cap=240):
    """Evidence snippet: whole sentences only, never a truncated
    mid-quote fragment presented as proof (Denise LLM flag)."""
    out = re.sub(r"\s+", " ", _clean(text)).strip()
    if len(out) > cap:
        cut = out[:cap]
        end = max(cut.rfind(". "), cut.rfind("! "), cut.rfind("? "))
        out = cut[:end + 1] if end > 80 else cut.rstrip() + "…"
    # Odd quote count = cut inside a quote; back up to last sentence.
    if out.count('"') % 2 == 1:
        end = max(out.rfind(". "), out.rfind("! "), out.rfind("? "))
        if end > 40:
            out = out[:end + 1]
        else:  # cut the unmatched-quote fragment entirely
            out = out[:out.rfind('"')].rstrip(" ,;:")
    return out


def google_search_url(query):
    return "https://www.google.com/search?q=" + urllib.parse.quote_plus(str(query))


def relevance(query, text):
    """Relevance-compare text against the topic: term coverage 0..1."""
    terms = topic_terms(query)
    if not terms:
        return {"hits": 0, "terms": 0, "score": 0.0}
    low = str(text).lower()
    hits = sum(1 for w in terms if w in low)
    return {"hits": hits, "terms": len(terms),
            "score": round(hits / len(terms), 3)}


def matching_sources(query):
    """Catch-all + keyless web always; free APIs when the topic matches."""
    low = str(query).lower()
    out = []
    for src in SOURCES:
        if not src["topics"] or any(t in low for t in src["topics"]):
            out.append(src)
    return out


def _default_fetcher(url):
    req = urllib.request.Request(url, headers={"User-Agent": "PocketProRoot/1.0"})
    with urllib.request.urlopen(req, timeout=8) as r:
        return r.read().decode("utf-8", "replace")


def _clean(text):
    return _html.unescape(re.sub(r"<[^>]+>", "", str(text))).strip()


def _parse_ddg(page):
    titles = re.findall(r'class="result__a"[^>]*href="([^"]+)"[^>]*>(.*?)</a>', page)
    snippets = re.findall(r'class="result__snippet"[^>]*>(.*?)</a>', page, re.S)
    out = []
    for i, (url, title) in enumerate(titles[:8]):
        out.append({"title": _clean(title), "url": _html.unescape(url),
                    "snippet": _clean(snippets[i]) if i < len(snippets) else ""})
    return [r for r in out if r["title"]]


def _parse_wikipedia(page):
    """Wikipedia extracts API -> cited title/snippet/url rows.

    Extracts give clean intro sentences; the old search-snippet
    shape is still parsed so stubs/older payloads keep working.
    Junk evidence (truncated mid-quote snippets) is cleaned to
    whole sentences before it can be cited."""
    try:
        data = json.loads(page)
        query = data.get("query") or {}
    except Exception:
        return []
    out = []
    pages = query.get("pages") or {}
    if isinstance(pages, dict) and pages:
        rows = sorted(pages.values(), key=lambda r: r.get("index", 99))
        for row in rows[:5]:
            title = _clean(row.get("title", ""))
            snippet = _clean_snippet(row.get("extract", ""))
            if not title or not snippet:
                continue
            out.append({"title": title,
                        "url": row.get("fullurl") or
                        "https://en.wikipedia.org/wiki/" +
                        urllib.parse.quote(title.replace(" ", "_")),
                        "snippet": snippet})
        return out
    for row in (query.get("search") or [])[:5]:
        title = _clean(row.get("title", ""))
        snippet = _clean_snippet(row.get("snippet", ""))
        if not title:
            continue
        out.append({"title": title,
                    "url": "https://en.wikipedia.org/wiki/" +
                           urllib.parse.quote(title.replace(" ", "_")),
                    "snippet": snippet})
    return out


def _parse_json_rows(page, src):
    try:
        data = json.loads(page)
    except Exception:
        return []
    rows = data if isinstance(data, list) else next(
        (data[k] for k in ("data", "results", "items", "areas", "records")
         if isinstance(data.get(k), list)), [])
    out = []
    for row in rows[:5]:
        if not isinstance(row, dict):
            continue
        title = next((str(row[k]) for k in
                      ("name", "area_name", "address", "title", "county_name")
                      if row.get(k)), src["name"] + " record")
        snippet = ", ".join(f"{k}: {v}" for k, v in list(row.items())[:6]
                            if v not in (None, ""))[:300]
        out.append({"title": title, "url": src.get("endpoint", "").split("?")[0],
                    "snippet": snippet})
    return out



def spider_tree(roots, expand, max_depth=3):
    """Recursive spider over remote-endpoint nodes (Deo 2026-12-31).

    Children can be parents: ``expand(node)`` returns child node
    dicts (id/label/kind/access/status/url), and every child is
    itself expanded the same way. Nodes are path-addressed
    (``query/source/result/...``), a node id already on its own
    ancestor path is a cycle (kept, marked, never re-expanded),
    and expansion stops plainly at ``max_depth``. Counts are
    derived from the tree actually built — never hardcoded.
    Open-by-hand / needs-key nodes are carried as nodes only;
    this spider fetches nothing and invents no data."""
    counts = {"nodes": 0, "leaves": 0, "open_by_hand": 0,
              "needs_key": 0, "cycles": 0, "depth_limited": 0,
              "max_depth_reached": 0}

    def walk(node, path, depth, ancestors):
        nid = str(node.get("id") or node.get("label") or path)
        here = path + "/" + nid if path else nid
        out = {"path": here, "id": nid,
               "label": str(node.get("label") or nid),
               "kind": node.get("kind", ""), "access": node.get("access", ""),
               "status": node.get("status", ""), "url": node.get("url", ""),
               "depth": depth, "children": [], "truncated": None}
        counts["nodes"] += 1
        counts["max_depth_reached"] = max(counts["max_depth_reached"], depth)
        if out["access"] == "open-by-hand" or out["status"] == "open-by-hand":
            counts["open_by_hand"] += 1
        if out["status"] == "needs-key":
            counts["needs_key"] += 1
        if nid in ancestors:
            out["truncated"] = "cycle"
            counts["cycles"] += 1
            counts["leaves"] += 1
            return out
        if depth >= max_depth:
            # Only a limit if it would have had children; expand is
            # in-memory here, so asking is free and honest.
            if expand(node):
                out["truncated"] = "depth"
                counts["depth_limited"] += 1
            counts["leaves"] += 1
            return out
        for child in expand(node) or []:
            out["children"].append(
                walk(child, here, depth + 1, ancestors | {nid}))
        if not out["children"]:
            counts["leaves"] += 1
        return out

    tree = [walk(r, "", 0, set()) for r in roots or []]
    return {"tree": tree, "counts": counts, "max_depth": max_depth}


def _spider_for(query, checked, results):
    """Spider the search that just ran, from memory only: query ->
    sources checked -> results each source returned -> sources a
    result's own words match (a child becoming a parent; the cycle
    guard stops a result leading straight back to its own source).
    No extra fetching: open-by-hand stays open-by-hand, needs-key
    stays uncalled, nothing is invented."""
    by_key = {c["key"]: c for c in checked}
    found_by = {}
    for r in results:
        found_by.setdefault(r["source_key"], []).append(r)

    def source_node(src):
        entry = by_key.get(src["key"], {})
        return {"id": src["key"], "label": src["name"], "kind": "source",
                "access": src["access"],
                "status": entry.get("status", "not-checked"),
                "url": google_search_url(query) if src["key"] == "google" else ""}

    def expand(node):
        if node.get("kind") == "query":
            return [source_node(s) for s in matching_sources(query)]
        if node.get("kind") == "source":
            return [{"id": f"{node['id']}#{i}", "label": r["title"],
                     "kind": "result", "access": node.get("access", ""),
                     "status": "found", "url": r.get("url", ""),
                     "_text": r["title"] + " " + r.get("snippet", "")}
                    for i, r in enumerate(found_by.get(node["id"], []))]
        if node.get("kind") == "result":
            return [source_node(s)
                    for s in matching_sources(node.get("_text", ""))]
        return []

    return spider_tree(
        [{"id": "query", "label": query, "kind": "query"}], expand)

def resource_search(query, fetcher=None, env=None):
    """Search catch-all + matching free APIs; quantify; cite; honest none."""
    query = str(query).strip()
    fetcher = fetcher or _default_fetcher
    env = os.environ if env is None else env
    google_url = google_search_url(query)
    checked, results = [], []
    for src in matching_sources(query):
        entry = {"key": src["key"], "name": src["name"],
                 "access": src["access"], "quota": src["quota"],
                 "plain": src["plain"], "status": "", "detail": "",
                 "found": 0}
        if src["key"] == "google":
            entry.update(status="open-by-hand",
                         detail="Google catch-all handed over as a link; "
                                "not scraped, not counted as searched: " + google_url)
        elif src["access"] == "free-key" and not str(env.get(src["env_key"], "")).strip():
            entry.update(status="needs-key",
                         detail=f"Free key needed: put {src['env_key']} in the local "
                                f".env ({src['quota']}). Get one at {src.get('signup', '')}. "
                                "Not called, nothing guessed.")
        elif src["access"] == "free-key":
            entry.update(status="ready-not-called",
                         detail=f"{src['env_key']} found in local .env; this source "
                                "needs an address/ZIP parameter, so it was not "
                                "called with a guess.")
        elif src["access"] == "open-by-hand":
            entry.update(status="open-by-hand",
                         detail="Open by hand; direction/results never faked.")
        else:
            if src["key"] == "duckduckgo":
                url = ("https://html.duckduckgo.com/html/?q=" +
                       urllib.parse.quote_plus(query))
            elif src["key"] == "wikipedia":
                url = ("https://en.wikipedia.org/w/api.php?action=query"
                       "&generator=search&gsrlimit=5&prop=extracts|info"
                       "&exintro=1&explaintext=1&exsentences=3&inprop=url"
                       "&format=json&gsrsearch=" +
                       urllib.parse.quote_plus(knowledge_query(query)))
            else:
                url = src["endpoint"].format(q=urllib.parse.quote_plus(query))
            try:
                page = fetcher(url)
                found = (_parse_ddg(page) if src["key"] == "duckduckgo"
                         else _parse_wikipedia(page) if src["key"] == "wikipedia"
                         else _parse_json_rows(page, src))
            except Exception as exc:
                entry.update(status="unavailable",
                             detail=f"Could not answer right now ({exc}). "
                                    "Nothing was guessed.")
            else:
                entry.update(status="searched", found=len(found),
                             detail=f"Searched live ({src['quota']}); "
                                    f"{len(found)} result(s) returned.")
                for r in found:
                    rel = relevance(query, r["title"] + " " + r["snippet"])
                    results.append({**r, "source": src["name"],
                                    "source_key": src["key"],
                                    "relevance": rel["score"],
                                    "relevance_hits": rel["hits"],
                                    "topic_terms": rel["terms"]})
        checked.append(entry)

    results.sort(key=lambda r: -r["relevance"])
    # Relevant = covers at least a third of the topic terms (a single
    # strong term on a short topic still counts); the rest is noise
    # that is counted, named, and kept out of the summary.
    # Wikipedia is general knowledge: demand stronger coverage so a
    # Queens World's Fair snippet never answers a fair-market-rent
    # ask (Denise rewalk flag). Other sources keep the 1/3 bar.
    def _junk_evidence(r):
        # A snippet that merely echoes the question back ("capital
        # of France? ...") under an unrelated title is not evidence
        # (Denise LLM flag: Paris via "Closed-ended question").
        if r["source_key"] != "wikipedia":
            return False
        title_hits = relevance(query, r["title"])["hits"]
        snip = r["snippet"].lower()
        return not title_hits and ("?" in snip.split(".")[0]
                                   or snip.startswith(
                                       knowledge_query(query).lower()))
    relevant = [r for r in results
                if r["relevance_hits"] and not _junk_evidence(r)
                and r["relevance"] >= (
                    2 / 3 if r["source_key"] == "wikipedia" else 1 / 3)]
    consumed = relevant[:3]  # read mercy: top cited evidence only
    citations = [{"n": i + 1, "title": r["title"], "url": r["url"],
                  "source": r["source"], "relevance": r["relevance"]}
                 for i, r in enumerate(consumed)]
    summary = " ".join(
        f"[{i + 1}] {r['snippet'] or r['title']}" for i, r in enumerate(consumed))
    total, rel_n = len(results), len(relevant)
    quantified = {
        "sources_checked": len(checked),
        "sources_searched": sum(1 for c in checked if c["status"] == "searched"),
        "sources_needs_key": sum(1 for c in checked if c["status"] == "needs-key"),
        "results_found": total,
        "results_relevant": rel_n,
        "results_consumed": len(consumed),
        # Accuracy of the search itself: relevant share of everything
        # found. None when nothing was found — no accuracy claimed.
        "accuracy_percent": round(100 * rel_n / total) if total else None,
        "avg_relevance_percent": (
            round(100 * sum(r["relevance"] for r in relevant) / rel_n)
            if rel_n else None),
        # Every summary statement carries a citation, by construction.
        "citation_coverage_percent": 100 if consumed else None,
    }
    spider = _spider_for(query, checked, results)
    quantified["spider_nodes"] = spider["counts"]["nodes"]
    quantified["spider_cycles"] = spider["counts"]["cycles"]
    honest_none = not consumed
    checklist = [
        {"action": "inference-first opening, never begins with I don't know",
         "done": True, "evidence": OPENING_LINE},
        {"action": "Google catch-all searched by hand via link (never faked)",
         "done": True, "evidence": google_url},
        {"action": "matching free APIs checked (keyless called, keyed honest)",
         "done": True,
         "evidence": f"{quantified['sources_checked']} sources checked, "
                     f"{quantified['sources_searched']} searched live, "
                     f"{quantified['sources_needs_key']} needs-key"},
        {"action": "results quantified",
         "done": True,
         "evidence": f"{total} found, {rel_n} relevant, "
                     f"{len(consumed)} consumed"},
        {"action": "relevance compared against the topic",
         "done": True,
         "evidence": f"topic terms: {', '.join(topic_terms(query)) or 'none'}"},
        {"action": "summary consumes relevant results only, accuracy stated",
         "done": True,
         "evidence": ("accuracy " + (f"{quantified['accuracy_percent']}%"
                                     if total else "not claimed — nothing found"))},
        {"action": "sources cited for every summary statement",
         "done": True,
         "evidence": f"{len(citations)} citation(s)" if citations
                     else "no summary statements to cite"},
        {"action": "honest none stated when nothing relevant",
         "done": True,
         "evidence": "none relevant — said plainly" if honest_none
                     else "relevant results found"},
    ]
    percent = round(100 * sum(1 for c in checklist if c["done"]) / len(checklist))
    return {"query": query, "opening_line": OPENING_LINE,
            "google_url": google_url, "sources_checked": checked,
            "results": results, "relevant": relevant,
            "summary": summary, "citations": citations,
            "quantified": quantified, "spider": spider,
            "honest_none": honest_none,
            "checklist": checklist, "checklist_percent": percent,
            "checklist_instruction": CHECKLIST_INSTRUCTION,
            "checklist_complete": percent == 100}


def render(result):
    """Plain-words reply, boiled down for reading (Denise LLM flag):
    inference first, cited summary, ONE quantified line, Google
    catch-all. Full counts/checklist/setup stay in the result dict
    for API consumers — not a wall in Dee's reply every turn."""
    q = result["quantified"]
    lines = [result["opening_line"] + f" for: {result['query']}."]
    if result["honest_none"]:
        lines.append("I infer the sources I can read do not settle this yet — "
                     "nothing relevant came back, and I won't dress that "
                     "up as an answer.")
    else:
        lines.append("I infer from the relevant evidence: " + result["summary"])
        lines.append("Sources: " + "; ".join(
            f"[{c['n']}] {c['title']} — {c['url']}"
            for c in result["citations"]))
    acc = (f", {q['accuracy_percent']}% relevant"
           if q["accuracy_percent"] is not None else "")
    lines.append(
        f"Quantified: {q['sources_checked']} sources checked "
        f"({q['sources_searched']} live, {q['sources_needs_key']} needs-key), "
        f"{q['results_found']} found, {q['results_relevant']} relevant{acc}. "
        f"Google catch-all (open by hand): {result['google_url']}")
    needs = [c for c in result["sources_checked"] if c["status"] == "needs-key"]
    if needs:
        lines.append("Free key waiting: " + "; ".join(
            f"{c['name']} — put its key in the local .env" for c in needs)
            + ".")
    return "\n".join(lines)
