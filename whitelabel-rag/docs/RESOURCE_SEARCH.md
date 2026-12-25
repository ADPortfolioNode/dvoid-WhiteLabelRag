# Resource Search — PocketPro drop-in (Deo, 2026-12-21)

**Local miss or asked: Dee searches, inference first** (Deo 2026-12-25). No answer begins "I don't know". The opening line is always:

> I infer this needs current evidence, so I searched the internet

Then, in order:

1. **Google Search catch-all** — handed over as an open-by-hand link.
   Never scraped, never presented as searched, never faked.
2. **Free APIs that match the topic** — keyless ones are called live;
   free-key ones report honest needs-key until the key is in the
   local `.env` (names in `.env.example`, values never in the repo).
3. **Quantified** — sources checked / searched / needs-key, results
   found / relevant / consumed, search accuracy % (relevant share),
   average relevance %. No results = no accuracy claimed.
4. **Relevance-compared against the topic** — every result scored by
   topic-term coverage; noise is counted and kept out of the summary.
5. **Relevant-only summary, cited** — every summary statement carries
   its `[n]` citation with title, URL, source, relevance %.
6. **Honest none** — nothing relevant = said plainly, with the Google
   catch-all link, never dressed up as an answer.

## Free sources in the catalog

| Source | Access | For |
|---|---|---|
| Google Search | open-by-hand link | catch-all internet |
| DuckDuckGo | keyless, live | readable web results |
| Cellect HUD FMR | keyless, live | Fair Market Rents 0BR–4BR |
| RentCast | free key `RENTCAST_API_KEY`, 50/mo | value + rent estimates |
| HUD FMR (official) | free token `HUD_API_TOKEN` | FMR by ZIP |
| Census ACS | free key `CENSUS_API_KEY` | demographics by ZIP |
| NYC ACRIS (Socrata `bnx9-e6tj`) | keyless, live | recorded deeds |
| NYC PLUTO (Socrata `64uk-42ks`) | keyless, live | lot/building facts |
| NYC Tax Lien (Socrata `9rz4-mjek`) | keyless, live | lien sale lists |
| GovAuctions / GSA | free key `GOVAUCTIONS_API_KEY`, 100/mo comps | surplus lots |
| Google Trends | RSS keyless + Explore open-by-hand | cardinal signal |

## Drop-in to any PocketPro

`app/services/resource_search.py` is stdlib-only, no framework
imports. Copy the file, then:

```python
from app.services.resource_search import resource_search, render, looks_like_unknown

if looks_like_unknown(answer) or not answer:
    result = resource_search(question)   # fetcher injectable for tests
    reply = render(result)               # inference first, cited
```

## Checklist

Every search carries its populated checklist (inference-first opening, Google
catch-all, free APIs checked, quantified, relevance compared,
relevant-only summary with accuracy, citations, honest none) with
evidence per box. Completed only at 100% — Denise litmus
(`docs/CHECKLIST.md`). Timeline clones carry the same populated
checklist + instruction in their step metadata; a blocked clone
stays under 100%, plainly.
