"""Background builds (§8): gather evidence within 80 units, then select the six fields.

Evidence is page text as a browser shows it: Nimble's rendered extract (RUL-20). Searches
and the research run say which pages to read.
"""

from __future__ import annotations

import asyncio
import logging

from . import select, support
from .gateway import EXTRACT_COST, Gateway, Ledger

log = logging.getLogger("dossier.builder")

# Times are seconds since the build started.
FAST_ANSWER = 1.7        # every answer this quick (1 s plus load): the 10 s bound of §8 applies
FAST_RESEARCH_END = 7.1  # start no poll after this (a finished run costs two answers)
FAST_LAST_CALL = 8.0     # start no other call after this
FAST_HARD_END = 9.2      # and stop here, so the build has ended inside 10 s
SLOW_RESEARCH_END = 90.0
LIVE_RESEARCH_END = 240.0
LAST_CALL = 230.0        # no new call after this; one made here still waits over 30 s
HARD_END = 270.0         # every build has ended well before 300 s
CITED_RENDERS = 6        # page reads held back for the pages research cites
FAST_CITED_WAIT = 5.5    # a fast build releases them if research is not done by now
RENDER = EXTRACT_COST["nimble"]
DEAD_AFTER = 3           # lost calls in a row after which a provider is left alone, if there is another
EXACT_LOST_LIMIT = {"nimble": 2, "tavily": 1}  # lost exact-domain searches before giving up on one

# With the exact-domain search, thirteen units of search; the rest of the budget reads pages.
# Two queries a field, between them using every statement phrase of Appendix A.3.
FIELD_QUERIES = (
    "{name} legal name registered name legal entity",
    "{name} name of record registered as registered company",
    "{name} headquarters in headquartered in head office in",
    "{name} based in registered office in registered seat in",
    "{name} CEO chief executive officer",
    "{name} leadership chief executive",
    "{name} founded established",
    "{name} founding incorporated",
    "{name} employees headcount staff",
    "{name} employs people workforce",
    "{name} funding raised",
    "{name} invested investment",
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
    build = Build(gateway(), store, domain, epoch, claim["number"], claim["started_at"])
    task = asyncio.get_running_loop().create_task(build.run())
    _tasks.add(task)
    task.add_done_callback(_tasks.discard)


async def aclose() -> None:
    for task in list(_tasks):
        task.cancel()
    await asyncio.gather(*_tasks, return_exceptions=True)
    if _gateway is not None:
        await _gateway.aclose()


def warm() -> None:
    """Build the provider clients before the first build needs them."""
    try:
        gateway().router()
    except Exception as exc:  # misconfigured: the builds themselves record it
        log.warning("providers not ready: %s", type(exc).__name__)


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
    def __init__(self, gate: Gateway, store, domain: str, epoch: int, number: int, at: str) -> None:
        self.gate, self.store, self.domain, self.epoch, self.number = gate, store, domain, epoch, number
        self.at = at  # the build's time: every candidate's retrieved_at
        self.ledger = Ledger(store, domain, epoch, number)
        self.succeeded = False
        self.pages: dict = {}   # (url, provider, text) -> page
        self.claims: list = []
        self.order: dict = {}   # url -> preference, for a deterministic source order
        self.tried: set = set()
        self.began = 0.0
        self.exact_open = True     # no exact-domain search answered or given up yet
        self.exact_lost = {"nimble": 0, "tavily": 0}
        self.lost_run = {"nimble": 0, "tavily": 0}  # lost calls in a row

    def elapsed(self) -> float:
        return asyncio.get_running_loop().time() - self.began

    def working(self) -> float:
        """Elapsed time less the time spent waiting out 429 answers, which §8's bound excludes."""
        return self.elapsed() - self.ledger.paused(asyncio.get_running_loop().time())

    def fast(self) -> bool:
        """Not live, and every answer, given or awaited, quick enough for the 10 s bound to apply."""
        return (not self.gate.live and self.ledger.slowest <= FAST_ANSWER
                and self.ledger.waiting(asyncio.get_running_loop().time()) <= FAST_ANSWER)

    def may_call(self) -> bool:
        if self.ledger.stale or self.elapsed() >= LAST_CALL:
            return False
        return not self.fast() or self.working() < FAST_LAST_CALL

    async def run(self) -> None:
        self.began = asyncio.get_running_loop().time()
        work = asyncio.ensure_future(self.gather())
        try:
            while not (await asyncio.wait({work}, timeout=0.1))[0]:
                if self.elapsed() >= HARD_END or (self.working() >= FAST_HARD_END and self.fast()):
                    break
        finally:
            if not work.done():
                work.cancel()
            outcome = (await asyncio.gather(work, return_exceptions=True))[0]
            if isinstance(outcome, Exception):
                log.error("build ended early", exc_info=outcome)
        await self.finish()

    async def finish(self) -> None:
        fields = None
        ready = self.succeeded
        if ready and not self.ledger.stale:
            try:  # off the event loop: large pages take a while, and requests must not wait
                fields = await asyncio.to_thread(select.assemble, self.domain, self.sources(), self.at)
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

    def avoid(self, provider: str) -> bool:
        """Whether to leave a silent provider alone because there is another to ask."""
        return self.gate.tavily and self.lost_run[provider] >= DEAD_AFTER

    def heard(self, provider: str, result) -> None:
        if result.status == "unobserved":
            self.lost_run[provider] += 1
        elif result.status != "skipped":
            self.lost_run[provider] = 0
        self.absorb(result)

    async def ask(self, provider: str, query: str, depth: str):
        result = await self.gate.search(self.ledger, provider, query, depth)
        self.heard(provider, result)
        return result

    async def search(self, query: str, depth: str, providers: list):
        """Try ``providers`` in turn until one answers; a lost answer is retried only once."""
        result, sent, lost = None, 0, 0
        for provider in providers:
            if not self.may_call():
                break
            if self.avoid(provider):
                continue
            if sent:
                await asyncio.sleep(0.2)
                if self.avoid(provider):
                    continue
            result = await self.ask(provider, query, depth)
            sent += 1
            lost += result.status == "unobserved"
            if result.ok or result.status == "skipped" or lost >= 2:
                break
        return result

    async def exact_search(self, providers: list):
        """The one search whose query is exactly the domain (§4). Refusals are free and do not
        count, so it is repeated; once answered it is never sent again, and a provider that
        loses it (twice for Nimble, once for Tavily) is not asked again."""
        answer, sent = None, 0
        configured = ["nimble"] + (["tavily"] if self.gate.tavily else [])
        for provider in providers:
            if not self.exact_open or not self.may_call():
                break
            if self.exact_lost[provider] >= EXACT_LOST_LIMIT[provider] or self.avoid(provider):
                continue
            if sent:
                await asyncio.sleep(0.2)
            result = await self.ask(provider, self.domain, "lite")
            sent += 1
            if result.ok:
                self.exact_open, answer = False, result
            elif result.status in ("unobserved", "bad_answer"):
                self.exact_lost[provider] += 1
                if all(self.exact_lost[p] >= EXACT_LOST_LIMIT[p] for p in configured):
                    self.exact_open = False
        return answer

    async def late_exact(self) -> None:
        """Keep asking while the rest of the build goes on, and read what it finds."""
        providers = (["tavily"] if self.gate.tavily else []) + ["nimble"] * 8
        result = await self.exact_search(providers)
        if result is not None:
            found = rank_urls(self.domain, [result])
            for url in found:
                self.order.setdefault(url, len(self.order))
            await self.extract_all(found, lambda: 0)

    async def extract(self, url: str) -> None:
        """Read one page as a browser shows it; a refused or lost read is tried once more."""
        self.tried.add(url)
        for attempt in range(2):
            if not self.may_call():
                break
            if attempt:
                await asyncio.sleep(0.2)
            result = await self.gate.extract(self.ledger, "nimble", url)
            self.heard("nimble", result)
            if result.status == "skipped":
                break
            if result.status not in ("refused", "unobserved", "bad_answer"):
                return
        else:
            return
        if not attempt:
            self.tried.discard(url)  # never asked for

    async def extract_all(self, urls: list, hold) -> None:
        """Read ``urls`` in order while more than ``hold()`` units remain."""
        pending = [u for u in urls if u not in self.tried]
        while pending and self.may_call():
            room = (self.ledger.left - hold()) // RENDER
            if room <= 0:
                return
            batch, pending = pending[:room], pending[room:]
            batch = [u for u in batch if u not in self.tried]
            self.tried.update(batch)  # claimed now, so no other reader asks for the same page
            await asyncio.gather(*(self.extract(u) for u in batch))

    async def research(self) -> None:
        query, schema = research_request(self.domain)

        def pause() -> float:
            if self.gate.live:
                return 2.0
            # The last poll of a fast build starts just before the research window shuts.
            return max(0.05, min(0.2, FAST_RESEARCH_END - 0.1 - self.working()))

        def give_up() -> bool:
            if self.gate.live:
                end = LIVE_RESEARCH_END
            else:
                end = FAST_RESEARCH_END if self.fast() else SLOW_RESEARCH_END
            return self.working() >= end

        for attempt in range(2):
            if not self.may_call():
                return
            if attempt:
                await asyncio.sleep(0.3)
            result = await self.gate.research(self.ledger, query, schema, pause, give_up)
            self.absorb(result)
            if result.status != "refused":  # only a refused start is free to repeat
                return

    async def read_rest(self, urls: list, hold) -> None:
        """Pages research cites first, then those the searches found."""
        cited = list(dict.fromkeys(c["url"] for c in self.claims))
        for url in cited:
            self.order.setdefault(url, len(self.order))
        await self.extract_all(list(dict.fromkeys(cited + urls)), hold)

    # -- the plan --------------------------------------------------------

    async def gather(self) -> None:
        research = asyncio.ensure_future(self.research())  # reserves its 25 units first
        late = None
        try:
            first = ["nimble", "nimble", "tavily"] if self.gate.tavily else ["nimble"] * 3
            searches = [self.exact_search(first)]
            searches += [self.search(q, "lite", ["nimble", "nimble"]) for q in search_queries(self.domain)]
            results = [r for r in await asyncio.gather(*searches) if r is not None and r.ok]
            urls = rank_urls(self.domain, results)
            self.order = {url: index for index, url in enumerate(urls)}

            def spare() -> int:  # units kept for an exact search still to be answered
                return 1 if self.exact_open else 0

            def hold() -> int:
                return spare() + (0 if research.done() else CITED_RENDERS * RENDER)

            late = asyncio.ensure_future(self.late_exact())
            await self.extract_all(urls, hold)
            while not research.done() and self.may_call() and not (self.fast() and self.working() >= FAST_CITED_WAIT):
                await asyncio.wait({research}, timeout=0.1)
            await self.read_rest(urls, spare)
            await research
            await self.read_rest(urls, spare)
            await late
        finally:
            unfinished = [task for task in (research, late) if task is not None and not task.done()]
            for task in unfinished:
                task.cancel()
            await asyncio.gather(*unfinished, return_exceptions=True)


warm()  # at import, which is service start-up
