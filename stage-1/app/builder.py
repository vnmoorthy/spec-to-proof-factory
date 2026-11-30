"""Background builds (§8): gather evidence within 80 units, then decide the six fields.

Only full page text (extract, deep search) and research claim excerpts are evidence
(RUL-3); ``lite`` snippets are used to choose which URLs to read.
"""

from __future__ import annotations

import asyncio
import logging

from . import support
from .gateway import SEARCH_COST, Gateway, Ledger

log = logging.getLogger("dossier.builder")

# Times are seconds since the build started.
FAST_ANSWER = 1.5        # every answer this quick: the 10 s bound of §8 applies
FAST_RESEARCH_END = 7.8  # then stop waiting for a research run here
FAST_LAST_CALL = 8.4     # and start no further call here
SLOW_RESEARCH_END = 90.0
LIVE_RESEARCH_END = 240.0
LAST_CALL = 230.0        # no new call after this; one made here still waits over 30 s
HARD_END = 270.0         # every build has ended well before 300 s
CLAIM_RESERVE = 6        # units held back to read pages that only research cites
DEEP_COST = SEARCH_COST[("nimble", "deep")]

FIELD_QUERIES = (
    "{name} legal name registered company",
    "{name} headquarters headquartered in city",
    "{name} CEO chief executive officer",
    "{name} founded year established",
    "{name} employees headcount staff",
    "{name} funding raised investment",
    "{domain} company about",
)
DEEP_QUERIES = (
    "{name} company profile",
    "{name} {domain} company facts and history",
    "{name} headquarters chief executive founded",
    "{name} employees funding raised legal name",
    "about {name} {domain}",
)

_gateway: Gateway | None = None
_tasks: set = set()


def gateway() -> Gateway:
    global _gateway
    if _gateway is None:
        _gateway = Gateway()
    return _gateway


def use_gateway(instance) -> None:
    global _gateway
    _gateway = instance


def start(store, domain: str, epoch: int) -> None:
    """Run the pending build of ``domain`` in the background; returns at once.

    Safe to call after every create or refresh: a build is handed out only once.
    """
    claim = store.claim_build(domain, epoch)
    if claim is None:
        return
    task = asyncio.get_running_loop().create_task(Build(gateway(), store, domain, epoch, claim["number"]).run())
    _tasks.add(task)
    task.add_done_callback(_tasks.discard)


async def aclose() -> None:
    for task in list(_tasks):
        task.cancel()
    await asyncio.gather(*_tasks, return_exceptions=True)
    if _gateway is not None:
        await _gateway.aclose()


def search_queries(domain: str) -> list:
    name = support.company_name(domain)
    return [q.format(name=name, domain=domain) for q in FIELD_QUERIES]


def research_request(domain: str):
    query = (f"Company profile of {domain}: registered legal name, headquarters city, chief executive "
             "officer, founding year, headcount range and total equity funding raised.")
    integers = ("founded_year", "funding_total")
    properties = {name: {"type": "integer" if name in integers else "string"} for name in support.FIELDS}
    return query, {"type": "object", "properties": properties}


def rank_urls(domain: str, results: list) -> list:
    """Distinct URLs, pages that mention the company first, then by search rank."""
    name = support.company_name(domain).casefold()
    needles = (domain.casefold(), name, name.replace(" ", "-"), name.replace(" ", ""))
    best: dict = {}
    for query_index, result in enumerate(results):
        for rank, hit in enumerate(result.urls):
            text = f"{hit['url']} {hit['title']} {hit['snippet']}".casefold()
            key = (not any(n in text for n in needles), rank, query_index)
            if hit["url"] not in best or key < best[hit["url"]]:
                best[hit["url"]] = key
    return sorted(best, key=lambda url: (best[url], url))


class Build:
    def __init__(self, gate: Gateway, store, domain: str, epoch: int, number: int) -> None:
        self.gate, self.store, self.domain, self.epoch, self.number = gate, store, domain, epoch, number
        self.ledger = Ledger(store, domain, epoch, number)
        self.succeeded = False
        self.pages: dict = {}   # (url, provider, text) -> page
        self.claims: list = []
        self.order: dict = {}   # url -> preference, for a deterministic source order
        self.tried: set = set()
        self.began = 0.0
        self.deep_queries = list(DEEP_QUERIES)

    def elapsed(self) -> float:
        return asyncio.get_running_loop().time() - self.began

    def fast(self) -> bool:
        """Not live, and every answer so far came quickly enough for the 10 s bound to apply."""
        return not self.gate.live and self.ledger.slowest <= FAST_ANSWER

    def may_call(self) -> bool:
        last = FAST_LAST_CALL if self.fast() else LAST_CALL
        return not self.ledger.stale and self.elapsed() < last

    async def run(self) -> None:
        self.began = asyncio.get_running_loop().time()
        try:
            await asyncio.wait_for(self.gather(), HARD_END)
        except asyncio.TimeoutError:
            log.warning("build of a dossier reached its time limit")
        except Exception:
            log.exception("build ended early")
        self.finish()

    def finish(self) -> None:
        fields = None
        ready = self.succeeded
        if ready:
            try:
                fields = support.decide(self.domain, self.sources())
            except Exception:
                log.exception("could not decide the fields")
                ready = False
        self.store.finish_build(self.domain, self.epoch, self.number, ready, fields)

    def sources(self) -> list:
        last = len(self.order)
        pages = sorted(self.pages.values(),
                       key=lambda p: (self.order.get(p["url"], last), p["url"], p["provider"], p["text"]))
        return ([{**p, "kind": "page"} for p in pages]
                + [{**c, "kind": "claim"} for c in self.claims])

    def absorb(self, result) -> None:
        if result.ok:
            self.succeeded = True
        for page in result.pages:
            self.pages.setdefault((page["url"], page["provider"], page["text"]), page)
        self.claims.extend(result.claims)

    # -- calls -----------------------------------------------------------

    async def search(self, query: str, depth: str, providers: list):
        """Try ``providers`` in turn until one answers; a lost answer is retried only once."""
        result, lost = None, 0
        for attempt, provider in enumerate(providers):
            if not self.may_call():
                break
            if attempt:
                await asyncio.sleep(0.2)
            result = await self.gate.search(self.ledger, provider, query, depth)
            self.absorb(result)
            lost += result.status == "unobserved"
            if result.ok or result.status == "skipped" or lost >= 2:
                break
        return result

    async def exact_search(self):
        # The one search whose query is exactly the domain (§4).
        providers = ["nimble"] * 3 + (["tavily"] if self.gate.tavily else [])
        return await self.search(self.domain, "lite", providers)

    async def extract(self, url: str) -> None:
        self.tried.add(url)
        plan = ["nimble", "nimble"] + (["tavily"] if self.gate.tavily else [])
        for attempt, provider in enumerate(plan):
            if not self.may_call():
                return
            if attempt:
                await asyncio.sleep(0.2)
            result = await self.gate.extract(self.ledger, provider, url)
            self.absorb(result)
            if result.status not in ("refused", "unobserved", "bad_answer"):
                return
            if result.status == "unobserved" and attempt:
                return

    async def extract_all(self, urls: list, hold) -> None:
        """Read ``urls`` in order while more than ``hold()`` units remain."""
        pending = [u for u in urls if u not in self.tried]
        while pending and self.may_call():
            room = self.ledger.left - hold()
            if room <= 0:
                return
            batch, pending = pending[:room], pending[room:]
            await asyncio.gather(*(self.extract(u) for u in batch))

    async def research(self) -> None:
        query, schema = research_request(self.domain)

        def pause() -> float:
            return 2.0 if self.gate.live else 0.25

        def give_up() -> bool:
            if self.gate.live:
                end = LIVE_RESEARCH_END
            else:
                end = FAST_RESEARCH_END if self.fast() else SLOW_RESEARCH_END
            return self.elapsed() >= end

        for attempt in range(2):
            if not self.may_call():
                return
            if attempt:
                await asyncio.sleep(0.3)
            result = await self.gate.research(self.ledger, query, schema, pause, give_up)
            self.absorb(result)
            if result.status != "refused":  # only a refused start is free to repeat
                return

    def unread(self, urls: list) -> list:
        read = {url for url, _, _ in self.pages}
        return [u for u in urls if u not in read]

    async def deepen(self, urls: list, hold) -> None:
        """Full-page searches while a page found is still unread (another way to read it)
        or a field still lacks support, and the budget allows."""
        providers = ["nimble"] + (["tavily"] if self.gate.tavily else [])
        name = support.company_name(self.domain)
        while self.deep_queries and self.may_call():
            room = (self.ledger.left - hold()) // DEEP_COST
            if room <= 0:
                return
            if not self.unread(urls):
                fields = support.decide(self.domain, self.sources())
                if all(entry["status"] == "known" for entry in fields.values()):
                    return
                room = 1
            batch, self.deep_queries = self.deep_queries[:room], self.deep_queries[room:]
            await asyncio.gather(*(
                self.search(q.format(name=name, domain=self.domain), "deep", providers) for q in batch))

    # -- the plan --------------------------------------------------------

    async def gather(self) -> None:
        research = asyncio.ensure_future(self.research())  # reserves its 25 units first
        try:
            searches = [self.exact_search()]
            searches += [self.search(q, "lite", ["nimble", "nimble"]) for q in search_queries(self.domain)]
            if self.gate.tavily:
                name = support.company_name(self.domain)
                searches.append(self.search(f"{name} {self.domain} company", "lite", ["tavily"]))
            results = [r for r in await asyncio.gather(*searches) if r is not None and r.ok]
            urls = rank_urls(self.domain, results)
            self.order = {url: index for index, url in enumerate(urls)}

            def hold() -> int:
                return 0 if research.done() else CLAIM_RESERVE

            await self.extract_all(urls, hold)
            await self.deepen(urls, hold)
            await research
            cited = list(dict.fromkeys(c["url"] for c in self.claims))
            for url in cited:
                self.order.setdefault(url, len(self.order))
            # Claimed pages, then pages left unread while units were held back; a deep
            # search runs beside them with whatever those reads do not need.
            rest = list(dict.fromkeys(cited + urls))
            await asyncio.gather(
                self.extract_all(rest, lambda: 0),
                self.deepen(rest, lambda: sum(u not in self.tried for u in rest)))
        finally:
            if not research.done():
                research.cancel()
                await asyncio.gather(research, return_exceptions=True)
