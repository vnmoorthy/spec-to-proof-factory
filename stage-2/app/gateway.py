"""The single gateway to the providers; the only module that imports ``web_router``.

Each call is recorded and its full cost reserved before it is sent (§9), every raw
HTTP answer is retained, and the reservation is settled by what was observed:

* the provider refused with an error status: costs nothing;
* no answer arrived (timeout, connection failure, cancellation): stays charged;
* an extract answered with no page: stays charged.

No SDK or router retry is enabled, so one recorded call is one request that bills.
"""

from __future__ import annotations

import asyncio
import base64
import contextlib
import json
import os
import warnings
from contextvars import ContextVar
from dataclasses import dataclass, field
from urllib.parse import urlsplit

import httpx
from nimble_python import AsyncNimble
from web_router import AsyncWebRouter, ConfigurationError, UnsupportedParameterError

from .claims import claimed_field

BUDGET = 80
CALL_TIMEOUT = 60.0  # at least 30 s for a live call (§8, RUL-14)
LIVE_HOST = "sdk.nimbleway.com"
MAX_RESULTS = 10
# httpcore's pool scans every connection for every waiting request, so one pool shared by
# hundreds of concurrent calls costs quadratic CPU. Calls are spread over several routers.
SHARDS = 32
SEARCH_COST = {
    ("nimble", "lite"): 1, ("nimble", "fast"): 5, ("nimble", "deep"): 15,
    ("tavily", "lite"): 8, ("tavily", "fast"): 16, ("tavily", "deep"): 16,
}
EXTRACT_COST = {"nimble": 3, "tavily": 2}  # nimble: loaded in a browser (the page's text, RUL-20)
# A call answered 429 costs nothing and is made again after more than a second, at most
# three more times; a provider never answers 429 more than three times in a row.
RETRIES_429 = 3
BACKOFF_429 = 1.05
RESEARCH_COST = 25
# An extract answered with one of these says there is no page for the URL: it is not a refusal.
NO_PAGE_STATUSES = frozenset({404, 410})  # RUL-13

# The SDK's union models warn when WebRouter serialises a structured answer; claims are read raw.
warnings.filterwarnings("ignore", message="Pydantic serializer warnings")

# (answers of the exchange in progress, {"since": when it last sent or heard})
_CAPTURE: ContextVar[tuple | None] = ContextVar("dossier_capture", default=None)


async def _stamp(request: httpx.Request) -> None:
    request.extensions["dossier_sent"] = asyncio.get_running_loop().time()


async def _retain(response: httpx.Response) -> None:
    """Keep the answer exactly as received. Request headers carry the key and are left out."""
    capture = _CAPTURE.get()
    if capture is None:
        return
    sink, exchange = capture
    body = await response.aread()
    exchange["since"] = asyncio.get_running_loop().time()
    sent = response.request.extensions.get("dossier_sent")
    record = {
        "seconds": None if sent is None else round(asyncio.get_running_loop().time() - sent, 3),
        "method": response.request.method,
        "url": str(response.request.url),
        "request_body": response.request.content.decode("utf-8", "replace"),
        "status": response.status_code,
        "headers": [[name, value] for name, value in response.headers.multi_items()],
    }
    try:
        record["body"] = body.decode("utf-8")
    except UnicodeDecodeError:
        record["body_base64"] = base64.b64encode(body).decode("ascii")
    sink.append(record)


class Ledger:
    """One build's spending, and its write-ahead record in the store."""

    def __init__(self, store, domain: str, epoch: int, number: int, budget: int = BUDGET) -> None:
        self.store, self.domain, self.epoch, self.number = store, domain, epoch, number
        self.budget = budget
        self.spent = 0
        self.slowest = 0.0  # longest wait for any answer, in seconds
        self._reserved: dict[int, int] = {}
        self.pending: list = []  # exchanges awaiting an answer
        self._backing = 0        # calls now waiting out a 429
        self._since = 0.0
        self._paused = 0.0

    def paused(self, now: float) -> float:
        """Seconds so far during which some call was waiting out a 429."""
        return self._paused + (now - self._since if self._backing else 0.0)

    @contextlib.asynccontextmanager
    async def backoff(self, units: int = 0):
        """Wait out a 429, keeping the units the repeated call will need."""
        loop = asyncio.get_running_loop()
        if not self._backing:
            self._since = loop.time()
        self._backing += 1
        self.spent += units
        try:
            yield
        finally:
            self.spent -= units
            self._backing -= 1
            if not self._backing:
                self._paused += loop.time() - self._since

    def waiting(self, now: float) -> float:
        """How long the longest unanswered exchange has been quiet, in seconds."""
        return max((now - exchange["since"] for exchange in self.pending), default=0.0)

    @property
    def stale(self) -> bool:
        return self.store.epoch != self.epoch

    @property
    def left(self) -> int:
        return self.budget - self.spent

    def reserve(self, provider: str, operation: str, request: dict, units: int):
        """The call's record number, or None: over budget or stale, so do not call."""
        if self.spent + units > self.budget:
            return None
        seq = self.store.open_call(self.domain, self.epoch, self.number, provider, operation, request, units)
        if seq is not None:
            self.spent += units
            self._reserved[seq] = units
        return seq

    def note(self, seq: int, answers: list) -> None:
        for raw in answers:
            self.store.note_response(self.epoch, seq, raw)

    def settle(self, seq: int, outcome: str) -> None:
        units = self._reserved.pop(seq, None)
        if units is None:
            return
        refund = outcome in ("refused", "not_sent")
        if refund:
            self.spent -= units
        self.store.close_call(self.epoch, seq, outcome, refund=refund)


@dataclass
class Result:
    # ok | refused | no_page | unobserved | bad_answer | not_sent | skipped
    status: str
    urls: list = field(default_factory=list)    # search: [{"url", "title", "snippet"}]
    pages: list = field(default_factory=list)   # full text: [{"url", "text", "provider"}]
    claims: list = field(default_factory=list)  # research: [{"url", "text", "provider"}]
    code: int | None = None                     # the status that refused the call

    @property
    def ok(self) -> bool:
        return self.status == "ok"


def _failure(exc: BaseException, sink: list) -> str:
    if sink:
        return "refused" if sink[-1]["status"] >= 400 else "bad_answer"
    if isinstance(exc, (ConfigurationError, UnsupportedParameterError, ValueError)):
        return "not_sent"
    return "unobserved"


def _text(value) -> str:
    return value if isinstance(value, str) else ""


def _search_result(provider: str, depth: str, response) -> Result:
    urls = [{"url": r.url, "title": r.title or "", "snippet": r.content or ""}
            for r in response.results if r.url]
    pages = []
    if depth == "deep":  # only a full page is evidence; a snippet never is (RUL-3)
        body_field = "content" if provider == "nimble" else "raw_content"
        for item in (response.raw or {}).get("results") or []:
            if isinstance(item, dict) and item.get("url") and _text(item.get(body_field)):
                pages.append({"url": item["url"], "text": item[body_field], "provider": provider})
    return Result("ok", urls=urls, pages=pages)


def _dict(value) -> dict:
    return value if isinstance(value, dict) else {}


def _list(value) -> list:
    return value if isinstance(value, list) else []


def research_claims(answers: list) -> list:
    """Every excerpt of every claim in the raw answers of a run, with what it claims."""
    claims = []
    for answer in answers:
        try:
            payload = json.loads(answer.get("body") or "")
        except (ValueError, RecursionError):
            continue
        output = _dict(_dict(payload).get("output"))
        content = _dict(output.get("content"))
        for claim in _list(_dict(output.get("trust")).get("claims")):
            name = claimed_field(_dict(claim).get("path"))
            for cited in _list(_dict(claim).get("citations")):
                url = _text(_dict(cited).get("url"))
                for excerpt in _list(_dict(cited).get("excerpts")):
                    if name and url and _text(excerpt):
                        claims.append({"url": url, "text": excerpt, "provider": "nimble",
                                       "field": name, "claimed_value": content.get(name)})
                if url and not any(c["url"] == url for c in claims):
                    # The cited page is evidence whether or not the citation supports its claim.
                    claims.append({"url": url, "text": "", "provider": "nimble",
                                   "field": name, "claimed_value": None})
    return claims


def served_page(provider: str, url: str, answers: list) -> dict | None:
    """A page the provider did serve that WebRouter set aside (it drops what looks like a
    sign-in wall). The text is evidence all the same (§4), so read it from the raw answer."""
    last = next((a for a in reversed(answers) if a.get("status") == 200), None)
    try:
        payload = _dict(json.loads((last or {}).get("body") or ""))
    except (ValueError, RecursionError):
        return None
    if provider == "nimble":
        code = payload.get("status_code")
        if payload.get("status") != "success" or (isinstance(code, (int, float)) and code >= 400):
            return None
        text, served = _text(_dict(payload.get("data")).get("markdown")), _text(payload.get("url"))
    else:
        first = _dict(next(iter(_list(payload.get("results"))), None))
        text, served = _text(first.get("raw_content")), _text(first.get("url"))
    return {"url": served or url, "text": text, "provider": provider} if text else None


class Gateway:
    def __init__(self, env=None, transport=None) -> None:
        self._transport = transport  # tests only: an httpx transport standing in for the providers
        env = os.environ if env is None else env
        self._env = env
        base = env.get("NIMBLE_BASE_URL") or ""
        self.live = not base or urlsplit(base).hostname == LIVE_HOST
        self.tavily = bool(env.get("TAVILY_API_KEY") and env.get("TAVILY_BASE_URL"))
        self.call_timeout = CALL_TIMEOUT
        self._routers: list = []
        self._turn = 0
        self._ssl = None
        self._clients: list = []
        self._not_before: dict = {}  # call identity -> loop time it may be made again after a 429

    def _client(self) -> httpx.AsyncClient:
        if self._ssl is None:
            self._ssl = httpx.create_ssl_context()
        client = httpx.AsyncClient(
            verify=self._ssl,
            transport=self._transport,
            event_hooks={"request": [_stamp], "response": [_retain]},
            limits=httpx.Limits(max_connections=100, max_keepalive_connections=20),
            timeout=self.call_timeout,
            follow_redirects=True,
        )
        self._clients.append(client)
        return client

    def _build_router(self) -> AsyncWebRouter:
        nimble = AsyncNimble(
            api_key=self._env.get("NIMBLE_API_KEY"),
            base_url=self._env.get("NIMBLE_BASE_URL") or None,
            max_retries=0,
            timeout=self.call_timeout,
            http_client=self._client(),
        )
        config = {"nimble": {"async_client": nimble}}
        if self.tavily:
            config["tavily"] = {"api_base_url": self._env["TAVILY_BASE_URL"],
                                "api_key": self._env["TAVILY_API_KEY"], "client": self._client()}
        return AsyncWebRouter("nimble", provider_config=config, hop_timeout=False, timeout_cooldown=False)

    def router(self) -> AsyncWebRouter:
        """The next of the routers, built on first use."""
        if not self._routers:
            self._routers = [self._build_router() for _ in range(SHARDS)]
        self._turn = (self._turn + 1) % SHARDS
        return self._routers[self._turn]

    async def aclose(self) -> None:
        for client in self._clients:
            await client.aclose()
        self._clients, self._routers = [], []

    async def _send(self, ledger: Ledger, seq: int, call, keep: list | None = None):
        """Run one exchange: (value, None, None) or (None, failure, last HTTP status)."""
        sink: list = []
        try:
            self.router()  # builds the routers on first use
        except Exception as exc:  # misconfigured: nothing was sent
            ledger.note(seq, [{"error": f"{type(exc).__name__}: {exc}"[:2000]}])
            return None, "not_sent", None
        loop = asyncio.get_running_loop()
        started = loop.time()
        exchange = {"since": started}
        token = _CAPTURE.set((sink, exchange))
        ledger.pending.append(exchange)
        answered = False
        try:
            value = await asyncio.wait_for(call(), self.call_timeout + 3)
            answered = True
            return value, None, None
        except asyncio.CancelledError:
            raise
        except Exception as exc:  # a provider failure never leaves a build (§5)
            status = _failure(exc, sink)
            answered = status != "unobserved"
            code = sink[-1]["status"] if sink else None
            sink.append({"error": f"{type(exc).__name__}: {exc}"[:2000]})
            return None, status, code
        finally:
            _CAPTURE.reset(token)
            ledger.pending.remove(exchange)
            # The wait for one answer: one exchange may hold two (a run's status, then its result).
            waits = [a["seconds"] for a in sink if a.get("seconds") is not None]
            if not answered:
                waits.append(loop.time() - exchange["since"])
            ledger.slowest = max([ledger.slowest, *waits])
            ledger.note(seq, sink)
            if keep is not None:
                keep.extend(sink)

    async def _patiently(self, ledger: Ledger, identity: tuple, units: int, once) -> Result:
        """``once()`` until it is not answered 429; each attempt is recorded. The same call is
        not sent again, by this or any build, within a second of the 429 that answered it."""
        loop = asyncio.get_running_loop()
        attempts = 0
        while True:
            wait = self._not_before.get(identity, 0.0) - loop.time()
            if wait > 0:
                async with ledger.backoff(units):
                    await asyncio.sleep(wait)
                continue
            result = await once()
            attempts += 1
            if result.code != 429:
                return result
            self._not_before[identity] = loop.time() + BACKOFF_429
            if attempts > RETRIES_429 or ledger.stale:
                return result

    async def search(self, ledger: Ledger, provider: str, query: str, depth: str) -> Result:
        return await self._patiently(ledger, (provider, "search", query, depth), SEARCH_COST[(provider, depth)],
                                     lambda: self._search(ledger, provider, query, depth))

    async def extract(self, ledger: Ledger, provider: str, url: str) -> Result:
        return await self._patiently(ledger, (provider, "extract", url), EXTRACT_COST[provider],
                                     lambda: self._extract(ledger, provider, url))

    async def research(self, ledger: Ledger, query: str, schema: dict, pause, give_up) -> Result:
        return await self._patiently(ledger, ("nimble", "research", query), RESEARCH_COST,
                                     lambda: self._research(ledger, query, schema, pause, give_up))

    async def _search(self, ledger: Ledger, provider: str, query: str, depth: str) -> Result:
        request = {"query": query, "search_depth": depth, "max_results": MAX_RESULTS}
        seq = ledger.reserve(provider, "search", request, SEARCH_COST[(provider, depth)])
        if seq is None:
            return Result("skipped")
        outcome = "unobserved"
        try:
            async def call():
                response = await self.router().search(
                    query, provider=provider, search_depth=depth, max_results=MAX_RESULTS,
                    timeout=self.call_timeout, data_apis=False)
                return _search_result(provider, depth, response)

            result, failed, code = await self._send(ledger, seq, call)
            outcome = failed or "ok"
            return result or Result(outcome, code=code)
        finally:
            ledger.settle(seq, outcome)

    async def _extract(self, ledger: Ledger, provider: str, url: str) -> Result:
        options = {"render": True} if provider == "nimble" else None
        request = {"url": url, "format": "markdown", "provider_options": options}
        seq = ledger.reserve(provider, "extract", request, EXTRACT_COST[provider])
        if seq is None:
            return Result("skipped")
        outcome = "unobserved"
        try:
            async def call():
                response = await self.router().extract(
                    url, provider=provider, format="markdown", provider_options=options,
                    timeout=self.call_timeout, data_apis=False)
                pages = [{"url": d.url or url, "text": d.content, "provider": provider}
                         for d in response.documents if d.content]
                return Result("ok" if pages else "no_page", pages=pages)

            answers: list = []
            result, failed, code = await self._send(ledger, seq, call, answers)
            page = served_page(provider, url, answers) if failed or not result.pages else None
            if page:
                outcome = "ok"
                return Result("ok", pages=[page])
            if failed is None:
                outcome = result.status
                return result
            # An answer saying there is no page is charged, "whatever status says so" (§9).
            no_page = failed == "bad_answer" or (failed == "refused" and code in NO_PAGE_STATUSES)
            outcome = "no_page" if no_page else failed
            return Result(outcome, code=code)
        finally:
            ledger.settle(seq, outcome)

    async def _research(self, ledger: Ledger, query: str, schema: dict, pause, give_up) -> Result:
        """Start one Nimble run and poll it until it ends or ``give_up()`` is true.

        Only the start is billed; polling is free. ``pause()`` is the wait between polls.
        """
        request = {"query": query, "output_schema": schema}
        seq = ledger.reserve("nimble", "research", request, RESEARCH_COST)
        if seq is None:
            return Result("skipped")
        outcome = "unobserved"
        try:
            async def start():
                return await self.router().submit_research(query, provider="nimble", output_schema=schema)

            answers: list = []
            job, failed, code = await self._send(ledger, seq, start, answers)
            if failed:
                outcome = failed
                return Result(outcome, code=code)
            progress, failures = job.progress, 0
            if progress.state != "completed" and any(a.get("status") == 429 for a in answers):
                async with ledger.backoff():  # the run's first result read was answered 429
                    await asyncio.sleep(BACKOFF_429)
            while progress.state not in ("completed", "failed", "cancelled"):
                if ledger.stale or give_up():
                    outcome = "abandoned"
                    return Result(outcome)
                await asyncio.sleep(pause())
                if ledger.stale or give_up():
                    outcome = "abandoned"
                    return Result(outcome)
                heard = len(answers)
                latest, failed, code = await self._send(ledger, seq, job.astatus, answers)
                if code == 429 or any(a.get("status") == 429 for a in answers[heard:]):
                    if not failed:
                        progress = latest
                    async with ledger.backoff():
                        await asyncio.sleep(BACKOFF_429)
                elif failed:
                    failures += 1
                    if failures >= 5:
                        outcome = "poll_failed"
                        return Result(outcome)
                else:
                    progress, failures = latest, 0
            if progress.state != "completed" or progress.response is None:
                outcome = "run_failed"
                return Result(outcome)
            claims = research_claims(answers)
            outcome = "ok"
            return Result("ok", claims=claims)
        finally:
            ledger.settle(seq, outcome)
