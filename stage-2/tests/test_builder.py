"""Builds against an in-process stand-in for the providers (an httpx transport)."""

import asyncio
import json
import os
import sys
import unittest
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    import httpx
    import web_router  # noqa: F401
    from app import builder
    from app.gateway import Gateway, Ledger
    from app.store import Store
except ImportError as missing:  # pragma: no cover
    raise unittest.SkipTest(f"dependencies not installed: {missing}")

DOMAIN = "acme-robotics.test"
PAGE = "https://acme-robotics.test/about"
TEXT = ("Acme Robotics was founded in 2014.\nAcme Robotics is headquartered in Lisbon.")
CEO = "Dana Ruiz has led Acme Robotics as chief executive since 2021."
COST = {"lite": 1, "standard": 5, "deep": 15}


class Providers:
    """Answers the Nimble endpoints and adds up what the specification says is billed."""

    def __init__(self, fault=None):
        self.fault = fault or (lambda operation, body: None)
        self.billed = 0
        self.queries = []
        self.renders = []
        self.calls = 0

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.calls += 1
        path = request.url.path
        body = json.loads(request.content) if request.content else {}
        if path.endswith("/search"):
            operation, units = "search", 15 if body.get("full_content") else COST[body["search_depth"]]
        elif path.endswith("/extract"):
            operation, units = "extract", 3 if body.get("render") else 1
            self.renders.append(body.get("render"))
        elif request.method == "POST":
            operation, units = "start", 25
        else:
            operation, units = "result" if path.endswith("/result") else "poll", 0
        fault = self.fault(operation, body)
        if isinstance(fault, int):
            return httpx.Response(fault, json={"message": "refused"})
        self.billed += units
        if fault == "drop":
            raise httpx.ConnectError("dropped", request=request)
        run = {"id": "r1", "web_search_agent_id": "a1", "status": "running" if fault == "running" else "completed",
               "created_at": "2026-01-01T00:00:00Z", "effort": "low", "interaction_id": "i", "is_active": False}
        if operation == "search":
            self.queries.append((body["query"], bool(body.get("full_content"))))
            content = TEXT if body.get("full_content") else ""
            return httpx.Response(200, json={"request_id": "q", "total_results": 1, "results": [
                {"url": PAGE, "title": "Acme Robotics", "description": "Acme Robotics raised $9M.",
                 "content": content, "metadata": {}}]})
        if operation == "extract":
            if fault == "nopage" or body["url"] != PAGE:
                return httpx.Response(200, json={"status": "failed", "url": body["url"], "task_id": "t",
                                                 "status_code": 404, "data": {}})
            text = self.wall if fault == "wall" else TEXT
            return httpx.Response(200, json={"status": "success", "url": PAGE, "task_id": "t",
                                             "status_code": 200, "data": {"markdown": text}})
        if operation == "result":
            claim = {"path": "ceo", "citations": [{"url": "https://news.test/x", "excerpts": [CEO]}]}
            return httpx.Response(200, json={"run": run, "output": {
                "type": "json", "content": {"ceo": "Dana Ruiz"}, "trust": {"claims": [claim], "sources": []}}})
        return httpx.Response(200, json=run)


class BuildTest(unittest.IsolatedAsyncioTestCase):
    async def build(self, fault=None, store=None):
        providers = Providers(fault)
        gate = Gateway({"NIMBLE_API_KEY": "k" * 8, "NIMBLE_BASE_URL": "http://providers.test"},
                       transport=httpx.MockTransport(providers))
        builder.use_gateway(gate)
        store = store or Store()
        store.reset({"now": datetime(2026, 3, 1, tzinfo=timezone.utc), "users": []})
        store.ensure_dossier(DOMAIN)
        builder.start(store, DOMAIN, store.epoch)
        builder.start(store, DOMAIN, store.epoch)  # handed out once
        await asyncio.wait_for(asyncio.gather(*builder._tasks), 20)
        await gate.aclose()
        return providers, store, store.get_dossier(DOMAIN)

    def assert_accounted(self, providers, store, dossier):
        records = store.journal(DOMAIN)
        self.assertEqual(dossier["spent_units"], providers.billed)
        self.assertEqual(dossier["spent_units"], sum(r["charged_units"] for r in records))
        self.assertLessEqual(dossier["spent_units"], 80)
        self.assertNotIn("in_flight", {r["outcome"] for r in records})

    async def test_ready_with_page_and_claim_evidence(self):
        providers, store, dossier = await self.build()
        self.assertEqual(dossier["state"], "ready")
        values = {name: entry["value"] for name, entry in dossier["fields"].items()}
        self.assertEqual((values["founded_year"], values["hq_city"]), (2014, "Lisbon"))
        self.assertEqual(set(providers.renders), {True}, "every page is read as a browser shows it")
        self.assertIsNone(values["ceo"], "the claimed page could not be read")
        self.assertIn("https://news.test/x",
                      [r["request"].get("url") for r in store.journal(DOMAIN) if r["operation"] == "extract"])
        self.assertIsNone(values["funding_total"], "a snippet is never evidence")
        self.assertEqual(sum(1 for q, _ in providers.queries if q == DOMAIN), 1)
        self.assert_accounted(providers, store, dossier)
        raw = store.journal(DOMAIN)[0]["attempts"][0]["raw"]
        self.assertIn("headers", raw)
        self.assertNotIn("k" * 8, json.dumps(store.journal(DOMAIN)))

    async def test_all_refused_fails_and_costs_nothing(self):
        providers, store, dossier = await self.build(lambda operation, body: 503)
        self.assertEqual((dossier["state"], dossier["spent_units"], dossier["researched_at"]), ("failed", 0, None))
        self.assert_accounted(providers, store, dossier)

    async def test_lost_answers_stay_charged_within_budget(self):
        for lost in ("search", "extract", "start"):
            providers, store, dossier = await self.build(
                lambda operation, body: "drop" if operation == lost else None)
            self.assertGreater(dossier["spent_units"], 0)
            self.assert_accounted(providers, store, dossier)

    async def test_refused_extract_is_free_and_tried_once_more(self):
        providers, store, dossier = await self.build(
            lambda operation, body: 500 if operation == "extract" else None)
        extracts = [r for r in store.journal(DOMAIN) if r["operation"] == "extract"]
        self.assertEqual(len(extracts), 4)  # two pages, two tries each
        self.assertEqual(sum(r["charged_units"] for r in extracts), 0)
        self.assert_accounted(providers, store, dossier)

    async def test_429_is_repeated_after_a_second_and_costs_nothing(self):
        refused: dict = {}

        def fault(operation, body):
            key = (operation, json.dumps(body, sort_keys=True))
            refused[key] = refused.get(key, 0) + 1
            return 429 if operation in ("search", "extract", "start") and refused[key] <= 3 else None

        loop = asyncio.get_running_loop()
        began = loop.time()
        providers, store, dossier = await self.build(fault)
        self.assertGreater(loop.time() - began, 6)  # three waits per call, search then page
        self.assertEqual(dossier["state"], "ready")
        self.assertEqual(dossier["fields"]["founded_year"]["value"], 2014)
        self.assertEqual(sum(1 for q, _ in providers.queries if q == DOMAIN), 1)
        self.assert_accounted(providers, store, dossier)

    async def test_no_page_is_charged(self):
        for status in ("nopage", 404, 410):
            providers, store, dossier = await self.build(
                lambda operation, body: status if operation == "extract" else None)
            extracts = [r for r in store.journal(DOMAIN) if r["operation"] == "extract"]
            self.assertTrue(extracts)
            self.assertEqual({r["outcome"] for r in extracts}, {"no_page"})
            self.assertTrue(all(r["charged_units"] == 3 for r in extracts))

    async def test_page_that_looks_like_a_wall_is_still_evidence(self):
        wall = "Sign in to view more. Log in to continue.\n" + TEXT

        def serve(operation, body):
            return "wall" if operation == "extract" else None

        providers = Providers(serve)
        providers.wall = wall
        gate = Gateway({"NIMBLE_API_KEY": "k" * 8, "NIMBLE_BASE_URL": "http://providers.test"},
                       transport=httpx.MockTransport(providers))
        store = Store()
        store.reset({"now": datetime(2026, 3, 1, tzinfo=timezone.utc), "users": []})
        store.ensure_dossier(DOMAIN)
        claim = store.claim_build(DOMAIN, store.epoch)
        ledger = Ledger(store, DOMAIN, store.epoch, claim["number"])
        result = await gate.extract(ledger, "nimble", PAGE)
        await gate.aclose()
        self.assertEqual((result.status, [p["text"] for p in result.pages]), ("ok", [wall]))
        self.assertEqual(store.get_dossier(DOMAIN)["spent_units"], 3)

    async def test_research_that_never_ends_does_not_hold_a_fast_build(self):
        loop = asyncio.get_running_loop()
        began = loop.time()
        providers, store, dossier = await self.build(
            lambda operation, body: "running" if operation in ("start", "poll") else None)
        self.assertLess(loop.time() - began, 10)
        self.assertEqual(dossier["state"], "ready")
        self.assert_accounted(providers, store, dossier)

    async def test_reset_during_a_build_stops_calls_and_writes(self):
        store = Store()
        seen = []

        def fault(operation, body):
            seen.append(operation)
            if len(seen) == 1:
                store.reset({"now": datetime(2026, 4, 1, tzinfo=timezone.utc), "users": []})
            return None

        providers, store, dossier = await self.build(fault, store)
        self.assertIsNone(dossier)
        self.assertEqual(store.journal(), [])
        self.assertNotIn("extract", seen)  # only calls already being sent


if __name__ == "__main__":
    unittest.main()
