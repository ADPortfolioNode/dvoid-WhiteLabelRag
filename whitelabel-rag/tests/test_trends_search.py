from app.services.concierge_orchestrator import Orchestrator

RSS = """<rss><channel>
<item><title>DeoShop flip deals</title></item>
<item><title>Weather today</title></item>
</channel></rss>"""
DDG = """<a class="result__a" href="https://example.com/a">Flip deals guide</a>
<a class="result__a" href="https://example.com/b">Other page</a>"""


class Comms:
    state = {"concierges": {}}
    def open_thread(self, t): return {"thread_id": "t1"}
    def step(self, *a): return {"agent": a[1], "action": a[2], "status": a[3]}
    def message(self, *a): pass


def orch(fetch):
    return Orchestrator(admin=None, comms=Comms(), fetcher=fetch)


def test_trends_rising_from_rss_cardinal_rank():
    o = orch(lambda url: RSS if "trending/rss" in url else DDG)
    task = o.new_task("search flip")
    out = o.search(task, "flip deals", "US", "today 3-m")
    assert out["trends"]["direction"] == "rising"
    assert out["trends"]["rising_queries"] == ["DeoShop flip deals"]
    assert out["ranked"][0]["cardinals"]["trend_boost"] == 2
    assert "Trends cardinal: direction ↑ rising" in out["reply"]
    assert "region US" in out["reply"] and "today 3-m" in out["reply"]


def test_trends_unknown_never_faked():
    def fetch(url):
        if "trending/rss" in url:
            raise RuntimeError("down")
        return DDG
    o = orch(fetch)
    out = o.search(o.new_task("s"), "flip", "GB", "now 7-d")
    assert out["trends"]["direction"] == "unknown"
    assert "direction not faked" in out["reply"]
    assert "trends.google.com/trends/explore" in out["reply"]
