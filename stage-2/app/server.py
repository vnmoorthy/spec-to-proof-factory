"""The HTTP interface: routing, authentication, validation, error bodies.

A plain ASGI application. Each operation does its checks and its state change in one
synchronous step on the event loop, so concurrent requests behave as some serial order
(§11). The only awaits are reading the body and hashing passwords.
"""

import asyncio
import hashlib
import hmac
import json
import logging
import math
import os
import re
import secrets
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from urllib.parse import parse_qsl, unquote

from app import support
from app.store import Store

log = logging.getLogger("dossier")

MAX_BODY = 8 * 1024 * 1024
MAX_CONTROL_BODY = 512 * 1024 * 1024  # an import carries the whole state

_RFC3339 = re.compile(
    r"[0-9]{4}-[0-9]{2}-[0-9]{2}[Tt ][0-9]{2}:[0-9]{2}:[0-9]{2}(\.[0-9]+)?"
    r"([Zz]|[+-]([01][0-9]|2[0-3]):[0-5][0-9])"
)
_BEARER = re.compile(r"(?i:bearer) +(\S+)")
_DIGITS = re.compile(r"[0-9]+")


class ApiError(Exception):
    def __init__(self, status, code, message):
        super().__init__(message)
        self.status, self.code, self.message = status, code, message


def malformed(message):
    return ApiError(400, "malformed_request", message)


def invalid(message):
    return ApiError(422, "validation_failed", message)


def unauthenticated(message="a valid bearer token is required"):
    return ApiError(401, "unauthenticated", message)


def not_found(message="no such resource"):
    return ApiError(404, "not_found", message)


# ---------------------------------------------------------------- passwords

_SCRYPT = {"n": 2**14, "r": 8, "p": 1}
# Bounded so that many logins at once cannot exhaust memory (16 MiB per hash).
_HASHERS = ThreadPoolExecutor(max_workers=4, thread_name_prefix="scrypt")


def _scrypt(password, salt, n, r, p):
    return hashlib.scrypt(
        password.encode("utf-8", "surrogatepass"), salt=salt, n=n, r=r, p=p, dklen=32
    )


def hash_password(password):
    salt = secrets.token_bytes(16)
    digest = _scrypt(password, salt, **_SCRYPT)
    return "$".join(
        ["scrypt", *(str(_SCRYPT[k]) for k in "nrp"), salt.hex(), digest.hex()]
    )


def verify_password(password, stored):
    try:
        scheme, n, r, p, salt, digest = stored.split("$")
        if scheme != "scrypt":
            return False
        actual = _scrypt(password, bytes.fromhex(salt), int(n), int(r), int(p))
        return hmac.compare_digest(actual, bytes.fromhex(digest))
    except (ValueError, TypeError, OverflowError, MemoryError):
        return False


async def _in_hasher(function, *args):
    return await asyncio.get_running_loop().run_in_executor(_HASHERS, function, *args)


# ---------------------------------------------------------------- parsing

def _reject_constant(name):
    raise ValueError(f"{name} is not JSON")


def parse_object(body):
    """The body as a JSON object, or 400."""
    if body is None:
        raise malformed("the request body is too large")
    try:
        value = json.loads(body.decode("utf-8"), parse_constant=_reject_constant)
    except (ValueError, RecursionError):
        raise malformed("the request body is not valid JSON") from None
    if not isinstance(value, dict):
        raise malformed("the request body must be a JSON object")
    return value


def string_fields(obj, *names):
    """The named required string fields: wrong types are 400 before absences are 422."""
    for name in names:
        if name in obj and not isinstance(obj[name], str):
            raise malformed(f"{name} must be a string")
    for name in names:
        if name not in obj:
            raise invalid(f"{name} is required")
    return [obj[name] for name in names]


def parse_timestamp(text):
    if not _RFC3339.fullmatch(text):
        raise invalid("now must be an RFC 3339 timestamp with an offset")
    try:
        return datetime.fromisoformat(text.upper())
    except ValueError:
        raise invalid("now is not a real date and time") from None


def parse_fixture(obj):
    """Validate a reset fixture (§4). Passwords are still in clear in the result."""
    users = obj.get("users", [])
    if not isinstance(users, list) or not all(isinstance(u, dict) for u in users):
        raise malformed("users must be a list of objects")
    if "now" in obj and not isinstance(obj["now"], str):
        raise malformed("now must be a string")
    names = ("id", "email", "password", "display_name")
    for user in users:
        for name in names:
            if name in user and not isinstance(user[name], str):
                raise malformed(f"{name} must be a string")
    (now,) = string_fields(obj, "now")
    parsed = [dict(zip(names, string_fields(user, *names))) for user in users]
    for name in ("email", "id"):
        if len({u[name] for u in parsed}) != len(parsed):
            raise invalid(f"two users share an {name}")
    return {"now": parse_timestamp(now), "users": parsed}


def integer_parameter(params, name, default, lowest, highest=None):
    if name not in params:
        return default
    text = params[name]
    if not _DIGITS.fullmatch(text):
        raise invalid(f"{name} must be written as decimal digits")
    digits = text.lstrip("0")
    # Longer numbers are beyond any list; this also keeps int() within its limits.
    value = int(digits or "0") if len(digits) <= 18 else 10**18
    if value < lowest or (highest is not None and value > highest):
        raise invalid(f"{name} is out of range")
    return value


def _header_text(raw):
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("latin-1")


def _finite(value):
    """A copy without the non-numbers that JSON cannot write."""
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, dict):
        return {k: _finite(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_finite(v) for v in value]
    return value


def encode(payload):
    options = {"ensure_ascii": True, "separators": (",", ":"), "allow_nan": False}
    try:
        return json.dumps(payload, **options).encode("ascii")
    except ValueError:
        return json.dumps(_finite(payload), **options).encode("ascii")


# ---------------------------------------------------------------- screens

class Asset:
    """A file of the browser interface, shipped in the image."""

    def __init__(self, name, content_type):
        self.content = (Path(__file__).parent / "static" / name).read_bytes()
        self.content_type = content_type.encode("ascii")


_SHELL = Asset("index.html", "text/html; charset=utf-8")
_ASSETS = {
    "/static/app.js": Asset("app.js", "text/javascript; charset=utf-8"),
    "/static/app.css": Asset("app.css", "text/css; charset=utf-8"),
}
_SCREENS = ("/", "/contested", "/signup", "/login")
_SECURITY = [
    # No script or style restrictions: browser test and audit tools evaluate in the page.
    # Untrusted text only ever reaches the page as text (app.js).
    (b"content-security-policy", b"base-uri 'none'; object-src 'none'; frame-ancestors 'none'"),
    (b"x-content-type-options", b"nosniff"),
]


def screen_for(request):
    """The browser answer to this request, or None when it is an API request."""
    if request.method != "GET":
        return None
    path = request.path
    if path in _ASSETS:
        return _ASSETS[path]
    if path in _SCREENS:
        return _SHELL
    parts = path.split("/")
    if len(parts) >= 3 and parts[0] == "" and parts[1] == "dossiers" and parts[2]:
        if len(parts) == 4 and parts[3] == "evidence":
            return _SHELL
        # The browser and the API share this path; the Accept header tells them apart.
        accept = request.headers.get("accept", b"").lower()
        if len(parts) == 3 and b"text/html" in accept:
            return _SHELL
    return None


# ---------------------------------------------------------------- application

class Request:
    def __init__(self, scope, body, received):
        self.method = scope["method"]
        raw = scope.get("raw_path") or scope["path"].encode("utf-8")
        self.path = raw.decode("latin-1").split("?", 1)[0]
        self.query = scope.get("query_string", b"").decode("utf-8", "replace")
        self.headers = {}
        for name, value in scope.get("headers", []):
            self.headers.setdefault(name.decode("latin-1").lower(), value)
        self.body = body
        self.received = received  # (epoch, clock time) when the request arrived


class App:
    def __init__(self, store, start_build):
        self.store = store
        self.start_build = start_build

    async def __call__(self, scope, receive, send):
        if scope["type"] == "lifespan":
            while True:
                message = await receive()
                await send({"type": message["type"] + ".complete"})
                if message["type"] == "lifespan.shutdown":
                    return
        if scope["type"] != "http":
            return
        received = (self.store.epoch, self.store.now())
        limit = MAX_CONTROL_BODY if scope["path"].startswith("/_test/") else MAX_BODY
        chunks, size = [], 0
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            chunk = message.get("body", b"")
            size += len(chunk)
            if size <= limit:
                chunks.append(chunk)
            if not message.get("more_body"):
                break
        body = b"".join(chunks) if size <= limit else None
        try:
            status, payload = await self.dispatch(Request(scope, body, received))
        except ApiError as error:
            status = error.status
            payload = {"error": {"code": error.code, "message": error.message}}
        except Exception:
            log.exception("request failed")
            status = 500
            payload = {"error": {"code": "internal_error", "message": "unexpected error"}}
        headers = []
        if status != 204:
            if isinstance(payload, Asset):
                content, content_type = payload.content, payload.content_type
                headers = list(_SECURITY)
            else:
                content, content_type = encode(payload), b"application/json; charset=utf-8"
            headers += [
                (b"content-type", content_type),
                (b"content-length", str(len(content)).encode("ascii")),
                # One path serves two representations: never reuse a stored answer.
                (b"cache-control", b"no-store"),
                (b"vary", b"Accept"),
            ]
        else:
            content = b""
        await send({"type": "http.response.start", "status": status, "headers": headers})
        await send({"type": "http.response.body", "body": content})

    async def dispatch(self, request):
        screen = screen_for(request)
        if screen is not None:
            return 200, screen
        fixed = {
            ("GET", "/health"): self.health,
            ("POST", "/_test/reset"): self.reset,
            ("POST", "/_test/clock"): self.clock,
            ("GET", "/_test/export"): self.export,
            ("POST", "/_test/import"): self.import_,
            ("POST", "/auth/signup"): self.signup,
            ("POST", "/auth/login"): self.login,
            ("GET", "/dossiers"): self.list_dossiers,
            ("POST", "/dossiers"): self.create_dossier,
        }
        handler = fixed.get((request.method, request.path))
        if handler is not None:
            return await handler(request)
        parts = request.path.split("/")
        if len(parts) >= 3 and parts[0] == "" and parts[1] == "dossiers" and parts[2]:
            if len(parts) == 3 and request.method == "GET":
                return await self.read_dossier(request, unquote(parts[2]))
            if len(parts) == 4 and parts[3] == "refresh" and request.method == "POST":
                return await self.refresh(request, unquote(parts[2]))
        raise not_found()

    # -- control endpoints ------------------------------------------------

    async def health(self, request):
        return 200, {"status": "ok"}

    async def reset(self, request):
        fixture = parse_fixture(parse_object(request.body))
        hashes = await asyncio.gather(
            *(_in_hasher(hash_password, u["password"]) for u in fixture["users"])
        )
        for user, hashed in zip(fixture["users"], hashes):
            del user["password"]
            user["password_hash"] = hashed
        self.store.reset(fixture)
        return 204, None

    async def clock(self, request):
        (now,) = string_fields(parse_object(request.body), "now")
        if not self.store.set_clock(parse_timestamp(now)):
            raise invalid("now is earlier than the clock")
        return 204, None

    async def export(self, request):
        return 200, self.store.export_state()

    async def import_(self, request):
        if not self.store.import_state(parse_object(request.body)):
            raise invalid("not a valid dossier export")
        return 204, None

    # -- authentication (§6) ------------------------------------------------

    def caller(self, request):
        header = request.headers.get("authorization", b"").decode("latin-1")
        match = _BEARER.fullmatch(header.strip())
        user = self.store.user_by_token(match.group(1)) if match else None
        if user is None:
            raise unauthenticated()
        return user

    def _session(self, user):
        return {
            "user_id": user["id"],
            "display_name": user["display_name"],
            "token": self.store.issue_token(user["id"]),
        }

    async def signup(self, request):
        email, password, display_name = string_fields(
            parse_object(request.body), "email", "password", "display_name"
        )
        local, at, domain = email.partition("@")
        if not (local and at and domain) or "@" in domain or any(c.isspace() for c in email):
            raise invalid("email must have the form local@domain")
        if len(password) < 8:
            raise invalid("password must be at least 8 characters")
        if not 1 <= len(display_name) <= 100:
            raise invalid("display_name must be 1 to 100 characters")
        taken = ApiError(409, "email_taken", "that email is already registered")
        if self.store.user_by_email(email) is not None:
            raise taken
        hashed = await _in_hasher(hash_password, password)
        user = self.store.add_user(email, hashed, display_name)
        if user is None:  # registered while the password was being hashed
            raise taken
        return 201, self._session(user)

    async def login(self, request):
        email, password = string_fields(parse_object(request.body), "email", "password")
        while True:
            epoch = self.store.epoch
            user = self.store.user_by_email(email)
            matches = user is not None and await _in_hasher(
                verify_password, password, user["password_hash"]
            )
            if epoch == self.store.epoch:
                break  # otherwise the state was replaced meanwhile: look again
        if not matches:
            raise unauthenticated("wrong email or password")
        return 200, self._session(user)

    # -- dossiers (§7, §8) --------------------------------------------------

    def _idempotency_key(self, request):
        key = _header_text(request.headers.get("idempotency-key", b""))
        if not key:
            raise ApiError(400, "missing_idempotency_key", "Idempotency-Key is required")
        if len(key) > 255:
            raise invalid("Idempotency-Key must be 1 to 255 characters")
        return key

    def _replay(self, user, request, key, body_key):
        """The stored answer for a claimed key, 409 for another body, else None."""
        found = self.store.idem_lookup(user["id"], request.method, request.path, key)
        if found is None:
            return None
        if found[0] != body_key:
            raise ApiError(409, "idempotency_key_reuse", "that key was used with another body")
        return 200, found[1]

    def _build_time(self, request):
        epoch, moment = request.received
        return moment if epoch == self.store.epoch else self.store.now()

    def _launch(self, domain):
        try:
            self.start_build(self.store, domain, self.store.epoch)
        except Exception:
            log.exception("could not start a build")

    async def create_dossier(self, request):
        user = self.caller(request)
        key = self._idempotency_key(request)
        body = parse_object(request.body)
        # Only `domain` takes part in "same body"; unknown fields are ignored.
        try:
            body_key = json.dumps(
                [body["domain"]] if "domain" in body else [], sort_keys=True
            )
        except RecursionError:
            body_key = "unrepeatable"
        replay = self._replay(user, request, key, body_key)
        if replay:
            return replay
        (raw,) = string_fields(body, "domain")
        domain = support.normalise_domain(raw)
        if domain is None:
            raise invalid("domain is not a valid host name")
        summary, created = self.store.ensure_dossier(domain, at=self._build_time(request))
        self.store.idem_store(user["id"], request.method, request.path, key, body_key, summary)
        if created:
            self._launch(domain)
        return (202 if created else 200), summary

    async def refresh(self, request, raw_domain):
        user = self.caller(request)
        key = self._idempotency_key(request)
        replay = self._replay(user, request, key, "")  # any body is ignored
        if replay:
            return replay
        domain = support.normalise_domain(raw_domain)
        if domain is None:
            raise invalid("domain is not a valid host name")
        summary = self.store.start_refresh(domain, at=self._build_time(request))
        if summary is None:
            raise not_found("no dossier for that domain")
        self.store.idem_store(user["id"], request.method, request.path, key, "", summary)
        self._launch(domain)  # a build that is already running is not started again
        return 202, summary

    async def read_dossier(self, request, raw_domain):
        self.caller(request)
        domain = support.normalise_domain(raw_domain)
        if domain is None:
            raise invalid("domain is not a valid host name")
        dossier = self.store.get_dossier(domain)
        if dossier is None:
            raise not_found("no dossier for that domain")
        return 200, dossier

    async def list_dossiers(self, request):
        self.caller(request)
        params = dict(parse_qsl(request.query, keep_blank_values=True))
        limit = integer_parameter(params, "limit", 50, 1, 200)
        offset = integer_parameter(params, "offset", 0, 0)
        items, has_more = self.store.list_dossiers(params.get("q"), limit, offset)
        return 200, {"dossiers": items, "has_more": has_more}


def create_app(store=None, start_build=None):
    if start_build is None:
        from app import builder  # imports the provider library

        start_build = builder.start
    return App(store if store is not None else Store(), start_build)


def main():
    import uvicorn

    logging.basicConfig(level=logging.WARNING)
    uvicorn.run(
        create_app(),
        host="0.0.0.0",
        port=int(os.environ.get("PORT") or 8080),
        access_log=False,
        log_level="warning",
        server_header=False,
        timeout_keep_alive=30,
        # Long headers reach the application and get its own error bodies.
        h11_max_incomplete_event_size=128 * 1024,
        http="h11",
    )


if __name__ == "__main__":
    main()
