"""HTTP rules of §3, §5, §6, §7 and §8, driven through the ASGI interface."""

import asyncio
import json
import secrets
import unittest
from urllib.parse import unquote

from app.server import create_app

NOW = "2026-03-01T09:00:00+00:00"


async def request(app, method, target, body=None, headers=None):
    path, _, query = target.partition("?")
    raw = body if isinstance(body, bytes) else (b"" if body is None else json.dumps(body).encode())
    scope = {
        "type": "http", "method": method, "path": unquote(path), "raw_path": path.encode(),
        "query_string": query.encode(),
        "headers": [(k.lower().encode(), v.encode()) for k, v in (headers or {}).items()],
    }
    sent = []

    async def receive():
        return {"type": "http.request", "body": raw, "more_body": False}

    async def send(message):
        sent.append(message)

    await app(scope, receive, send)
    content = sent[1]["body"]
    return sent[0]["status"], json.loads(content) if content else None


class Base(unittest.TestCase):
    def setUp(self):
        self.builds = []
        self.app = create_app(start_build=lambda store, domain, epoch: self.builds.append(domain))
        self.password = secrets.token_hex(8)
        self.fixture = {"now": NOW, "users": [
            {"id": f"u_{n}", "email": f"{n}@example.com", "password": self.password,
             "display_name": n.title()} for n in ("ada", "bob")]}
        self.assertEqual(self.call("POST", "/_test/reset", self.fixture), (204, None))
        self.ada = self.login("ada")
        self.bob = self.login("bob")

    def call(self, method, target, body=None, headers=None):
        return asyncio.run(request(self.app, method, target, body, headers))

    def login(self, name):
        status, body = self.call("POST", "/auth/login",
                                 {"email": f"{name}@example.com", "password": self.password})
        self.assertEqual((status, body["user_id"]), (200, f"u_{name}"))
        return {"Authorization": f"Bearer {body['token']}"}

    def error(self, expected, method, target, body=None, headers=None):
        status, payload = self.call(method, target, body, headers)
        self.assertEqual((status, payload["error"]["code"]), expected, (method, target, body))
        self.assertIsInstance(payload["error"]["message"], str)

    def create(self, domain, key="k1", who=None):
        return self.call("POST", "/dossiers", {"domain": domain},
                         {**(who or self.ada), "Idempotency-Key": key})


class Control(Base):
    def test_health(self):
        self.assertEqual(self.call("GET", "/health"), (200, {"status": "ok"}))

    def test_reset_with_shared_email_changes_nothing(self):
        users = [dict(self.fixture["users"][0], id=i) for i in ("a", "b")]
        self.error((422, "validation_failed"), "POST", "/_test/reset", {"now": NOW, "users": users})
        self.assertEqual(self.call("GET", "/dossiers", headers=self.ada)[0], 200)

    def test_reset_removes_tokens_dossiers_and_keys(self):
        self.create("a.test")
        self.call("POST", "/_test/reset", self.fixture)
        self.error((401, "unauthenticated"), "GET", "/dossiers", headers=self.ada)
        self.assertEqual(self.create("a.test", who=self.login("ada"))[0], 202)

    def test_reset_validation(self):
        self.error((400, "malformed_request"), "POST", "/_test/reset", b"{")
        self.error((400, "malformed_request"), "POST", "/_test/reset", {"now": 1})
        self.error((422, "validation_failed"), "POST", "/_test/reset", {"users": []})

    def test_clock(self):
        self.assertEqual(self.call("POST", "/_test/clock", {"now": "2026-03-01T10:30:00+01:00"}),
                         (204, None))
        for bad in ("2026-03-01T08:59:00+00:00", "2026-03-02T09:00:00", "2026-03-02",
                    "2026-02-30T09:00:00Z", "soon"):
            self.error((422, "validation_failed"), "POST", "/_test/clock", {"now": bad})
        self.error((400, "malformed_request"), "POST", "/_test/clock", {"now": None})
        self.error((422, "validation_failed"), "POST", "/_test/clock", {})
        self.assertEqual(self.call("POST", "/_test/clock", {"now": "2026-03-02T09:00:00.5z"})[0], 204)

    def test_export_import(self):
        self.create("a.test")
        status, exported = self.call("GET", "/_test/export")
        self.assertEqual((status, exported["track"], exported["format_version"]), (200, "dossier", 1))
        self.call("POST", "/_test/reset", {"now": NOW})
        self.assertEqual(self.call("POST", "/_test/import", exported), (204, None))
        self.assertEqual(self.create("a.test")[0], 200)
        self.assertEqual(self.login("ada").keys(), self.ada.keys())
        self.error((400, "malformed_request"), "POST", "/_test/import", b"nope")
        self.error((422, "validation_failed"), "POST", "/_test/import", {})
        self.error((422, "validation_failed"), "POST", "/_test/import",
                   dict(exported, format_version=2))
        self.assertEqual(self.call("GET", "/dossiers", headers=self.ada)[0], 200)


class Auth(Base):
    def signup(self, **change):
        body = {"email": "c@example.com", "password": self.password, "display_name": "C", **change}
        return self.call("POST", "/auth/signup", body)

    def test_signup_then_login_and_taken(self):
        status, body = self.signup()
        self.assertEqual(status, 201)
        self.assertEqual(set(body), {"user_id", "display_name", "token"})
        self.assertEqual(self.signup()[1]["error"]["code"], "email_taken")
        self.assertEqual(self.call("POST", "/auth/login", {"email": "c@example.com",
                                                   "password": self.password})[0], 200)

    def test_signup_validation(self):
        for change in ({"password": "x" * 7}, {"email": "nobody"}, {"email": "@a"},
                       {"email": "a@"}, {"email": "a@b@c"}, {"email": "a b@c"},
                       {"display_name": ""}, {"display_name": "x" * 101}):
            self.assertEqual(self.signup(**change)[0], 422, change)
        for change in ({"password": 12345678}, {"email": None}, {"display_name": []}):
            self.assertEqual(self.signup(**change)[0], 400, change)
        self.error((400, "malformed_request"), "POST", "/auth/signup", [1])

    def test_login_failures(self):
        for email in ("ada@example.com", "zed@example.com"):
            self.error((401, "unauthenticated"), "POST", "/auth/login",
                       {"email": email, "password": secrets.token_hex(8)})

    def test_passwords_are_hashed(self):
        self.assertNotIn(self.password, json.dumps(self.call("GET", "/_test/export")[1]))

    def test_every_protected_operation_needs_a_token(self):
        for method, path in (("GET", "/dossiers"), ("POST", "/dossiers"),
                             ("GET", "/dossiers/a.test"), ("POST", "/dossiers/a.test/refresh"),
                             ("GET", "/dossiers/bad")):
            for headers in (None, {"Authorization": "Bearer nope"}, {"Authorization": "Basic x"}):
                self.error((401, "unauthenticated"), method, path, b"{", headers)

    def test_unknown_routes(self):
        for method, path in (("GET", "/nope"), ("DELETE", "/dossiers"), ("GET", "/dossiers/")):
            self.error((404, "not_found"), method, path, headers=self.ada)


class Create(Base):
    def test_created_then_existing(self):
        status, body = self.create("WWW.Acme-Robotics.TEST.")
        self.assertEqual((status, body["domain"], body["state"]),
                         (202, "acme-robotics.test", "building"))
        self.assertEqual(self.create("acme-robotics.test", "k2", self.bob), (200, body))
        self.assertEqual(self.builds, ["acme-robotics.test"])

    def test_replay_and_reuse(self):
        first = self.create("a.test")[1]
        again = self.call("POST", "/dossiers", b'{"extra": 1,  "domain":"a.test"}',
                          {**self.ada, "Idempotency-Key": "k1"})
        self.assertEqual(again, (200, first))
        for body in ({"domain": "A.test"}, {}, {"domain": 5}, {"domain": "bad"}):
            self.error((409, "idempotency_key_reuse"), "POST", "/dossiers", body,
                       {**self.ada, "Idempotency-Key": "k1"})
        self.assertEqual(self.create("b.test", "k1", self.bob)[0], 202)
        self.assertEqual(self.builds, ["a.test", "b.test"])

    def test_precedence(self):
        self.error((400, "missing_idempotency_key"), "POST", "/dossiers", b"{", self.ada)
        self.error((400, "missing_idempotency_key"), "POST", "/dossiers", {},
                   {**self.ada, "Idempotency-Key": ""})
        self.error((422, "validation_failed"), "POST", "/dossiers", b"{",
                   {**self.ada, "Idempotency-Key": "k" * 256})
        key = {**self.ada, "Idempotency-Key": "k" * 255}
        for raw in (b"{", b"[]", b'{"domain": NaN}', b"\xff", b"[" * 100000):
            self.error((400, "malformed_request"), "POST", "/dossiers", raw, key)
        self.error((400, "malformed_request"), "POST", "/dossiers", {"domain": None}, key)
        self.error((422, "validation_failed"), "POST", "/dossiers", {}, key)
        self.error((422, "validation_failed"), "POST", "/dossiers",
                   {"domain": "https://a.test"}, key)
        self.error((422, "validation_failed"), "POST", "/dossiers", {"domain": "\ud800.test"}, key)
        # a key whose request failed is still unused
        self.assertEqual(self.call("POST", "/dossiers", {"domain": "a.test"}, key)[0], 202)

    def test_concurrent_identical_requests(self):
        async def many():
            headers = {**self.ada, "Idempotency-Key": "same"}
            return await asyncio.gather(*(
                request(self.app, "POST", "/dossiers", {"domain": "a.test"}, headers)
                for _ in range(20)))

        results = asyncio.run(many())
        self.assertEqual(sorted(s for s, _ in results), [200] * 19 + [202])
        self.assertEqual(len({json.dumps(b) for _, b in results}), 1)
        self.assertEqual(self.builds, ["a.test"])


class Refresh(Base):
    def post(self, path, key="r1", body=None):
        return self.call("POST", path, body, {**self.ada, "Idempotency-Key": key})

    def test_refresh(self):
        self.create("a.test")
        status, body = self.post("/dossiers/a.test/refresh")
        self.assertEqual((status, body["state"]), (202, "building"))
        self.assertEqual(self.post("/dossiers/a.test/refresh", body=b"junk"), (200, body))
        # same key on another path is another request
        self.assertEqual(self.post("/dossiers/A.test/refresh"), (202, body))
        self.assertEqual(self.post("/dossiers", "r1", {"domain": "a.test"})[0], 200)

    def test_errors(self):
        self.error((400, "missing_idempotency_key"), "POST", "/dossiers/a.test/refresh",
                   headers=self.ada)
        headers = {**self.ada, "Idempotency-Key": "r"}
        self.error((404, "not_found"), "POST", "/dossiers/a.test/refresh", headers=headers)
        self.error((422, "validation_failed"), "POST", "/dossiers/bad/refresh", headers=headers)
        self.create("a.test")
        self.assertEqual(self.call("POST", "/dossiers/a.test/refresh", headers=headers)[0], 202)


class Reading(Base):
    def test_read(self):
        self.create("a.test")
        status, body = self.call("GET", "/dossiers/WWW.A.test.", headers=self.bob)
        self.assertEqual(status, 200)
        self.assertEqual(set(body), {"dossier_id", "domain", "state", "researched_at",
                                     "spent_units", "fields"})
        self.assertEqual(len(body["fields"]), 6)
        self.error((404, "not_found"), "GET", "/dossiers/b.test", headers=self.ada)
        for path in ("/dossiers/bad", "/dossiers/https%3A%2F%2Fa.test"):
            self.error((422, "validation_failed"), "GET", path, headers=self.ada)

    def test_list_and_paging(self):
        for n, domain in enumerate(("b.test", "a.test", "c.example")):
            self.create(domain, f"k{n}")
        status, body = self.call("GET", "/dossiers?q=TEST&limit=1&x=1", headers=self.ada)
        self.assertEqual((status, body["has_more"], body["dossiers"][0]["domain"]),
                         (200, True, "a.test"))
        status, body = self.call("GET", "/dossiers?q=&offset=2&limit=200", headers=self.ada)
        self.assertEqual(([d["domain"] for d in body["dossiers"]], body["has_more"]),
                         (["c.example"], False))
        status, body = self.call("GET", "/dossiers?offset=" + "9" * 5000, headers=self.ada)
        self.assertEqual((status, body["dossiers"]), (200, []))
        for query in ("limit=0", "limit=201", "limit=1e2", "limit=4.0", "limit=+4", "limit=",
                      "offset=-1", "limit=%D9%A1", "limit=" + "9" * 5000):
            self.error((422, "validation_failed"), "GET", "/dossiers?" + query, headers=self.ada)


async def raw_get(app, target, accept=None):
    sent = []
    scope = {"type": "http", "method": "GET", "path": unquote(target),
             "raw_path": target.encode(), "query_string": b"",
             "headers": [] if accept is None else [(b"accept", accept.encode())]}

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        sent.append(message)

    await app(scope, receive, send)
    return sent[0]["status"], dict(sent[0]["headers"]), sent[1]["body"]


class Screens(Base):
    def get(self, target, accept=None):
        return asyncio.run(raw_get(self.app, target, accept))

    def test_every_screen_is_reachable_by_url(self):
        browser = "text/html,application/xhtml+xml,*/*;q=0.8"
        for path in ("/", "/dossiers/a.test", "/dossiers/a.test/evidence", "/contested",
                     "/signup", "/login", "/dossiers/WWW.A.test."):
            status, headers, body = self.get(path, browser)
            self.assertEqual((status, headers[b"content-type"]),
                             (200, b"text/html; charset=utf-8"), path)
            self.assertIn(b"/static/app.js", body)

    def test_dossier_path_is_json_without_text_html(self):
        for accept in (None, "*/*", "application/json"):
            status, headers, _ = self.get("/dossiers/a.test", accept)
            self.assertEqual((status, headers[b"content-type"], headers[b"vary"]),
                             (401, b"application/json; charset=utf-8", b"Accept"))

    def test_list_stays_json(self):
        self.assertEqual(self.get("/dossiers", "text/html")[0], 401)

    def test_assets_ship_with_the_service_and_nothing_is_external(self):
        for path, kind in (("/static/app.js", b"text/javascript"), ("/static/app.css", b"text/css")):
            status, headers, body = self.get(path)
            self.assertEqual(status, 200)
            self.assertTrue(headers[b"content-type"].startswith(kind))
            self.assertNotIn(b"https://", body.replace(b"https?:", b""))
        self.assertEqual(self.get("/static/../server.py")[0], 404)
        self.assertEqual(self.get("/static/index.js")[0], 404)

    def test_page_can_be_driven_and_audited_but_not_framed(self):
        policy = self.get("/", "text/html")[1][b"content-security-policy"]
        self.assertIn(b"frame-ancestors 'none'", policy)
        self.assertNotIn(b"default-src", policy)

    def test_untrusted_text_is_never_written_as_markup(self):
        script = self.get("/static/app.js")[2]
        for sink in (b"innerHTML", b"outerHTML", b"insertAdjacentHTML", b"document.write", b"eval("):
            self.assertNotIn(sink, script)


if __name__ == "__main__":
    unittest.main()
