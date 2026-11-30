# Stage 1 design and interfaces

Python 3.12, one uvicorn process (Starlette; no pydantic), in-memory state, one asyncio event loop; provider calls run in a thread pool. Layout in `stage-1/`: `Dockerfile`, `RUN.md`, `requirements.txt` (lists `webrouter[search,extract,research]>=0.12.0`), `app/`, `tests/`.

## Modules and owners
- `app/support.py` (surface): Appendix A, pure, no I/O.
  - `FIELDS: tuple[str, ...]` in §4 order
  - `normalise_domain(raw: str) -> str | None` (§4 Domains; None = invalid)
  - `company_name(domain) -> str`
  - `prose(text: str) -> str` (header stripped, RUL-2)
  - `sentences(prose: str) -> list[str]` (A.1, whitespace runs collapsed)
  - `supported_value(domain, field, excerpt) -> str | int | None` (A.2-A.5; None = supports nothing)
  - `decide(domain, sources) -> dict[field, {"value","status","citations"}]`; `sources` is an ordered list of `{"url","text","provider","kind":"page"|"claim"}` (a `claim` text is one research citation excerpt, no header stripping); picks, when several values are supported, the one with most distinct citing (url, excerpt) pairs, ties by first appearance; at most 5 citations per field, deduplicated. Excerpts over 500 characters are skipped.
- `app/server.py` (surface): routes, auth, validation, error bodies, JSON codec (`ensure_ascii=True`; lone surrogates and deep nesting must never 5xx), scrypt hashing in threads, RUL-4/5/11/12. Dockerfile, RUN.md, requirements.txt.
- `app/store.py` (core): class `Store`, synchronous methods called on the event loop (no awaits inside, so serialisable): users, tokens, clock, dossiers, idempotency, export/import. Exact methods:
  - `reset(fixture_parsed)`, `now() -> datetime`, `set_clock(dt) -> bool` (False = earlier than now)
  - `add_user(email, password_hash, display_name, id=None) -> user | None` (None = email taken); `user_by_email(email)`; `issue_token(user_id) -> str`; `user_by_token(token)`
  - `idem_lookup(user_id, method, path, key) -> (body_key, response) | None`; `idem_store(user_id, method, path, key, body_key, response)`
  - `ensure_dossier(domain) -> (summary, created)`; `get_dossier(domain)`; `list_dossiers(q, limit, offset) -> (items, has_more)`
  - `start_refresh(domain) -> summary | None`
  - `export_state() -> dict`, `import_state(obj) -> bool` (False = invalid; nothing changed)
  - `epoch` (RUL-9)
  - Server detects `created` / refresh start and calls `builder.start(store, domain, epoch)`, which returns immediately.
- `app/gateway.py`, `app/builder.py` (core): the only module that imports `web_router`; reservation ledger per build (cap 80), journal of every call with raw response; build plan below.

## Baseline build plan (adversary may supply a better one, as a work item)
1. nimble search `lite`, query = exact domain (RUL-6).
2. Concurrently nimble `lite` searches whose queries name the company by name and each field's phrasing (1 unit each), plus, when Tavily is configured (TAVILY_API_KEY and TAVILY_BASE_URL), optionally one Tavily `lite` (8).
3. `nimble` research for all six fields (25) started alongside.
4. Extract every distinct URL found (1 each, nimble), plus URLs research cites, until 80 is reached; `deep` searches (15) only when extracts fail or budget remains with unknown fields.
5. `support.decide` over full texts and research claims.
Constraints: 10 s end to end when each answer takes 1 s; live (NIMBLE_BASE_URL unset or host sdk.nimbleway.com) calls wait at least 30 s and gathering is not cut in the first 120 s; hard end at 300 s. SDK-internal retries off or accounted. A provider error must never raise out of a build. Extract with no page is charged (§9). `failed` only when no provider call succeeded.

## Test double for the band's own work
Adversary owns `fake` provider tooling (tests only, under its own worktree) and first reports WebRouter's behaviour (see the handoff). The supplied harness double is used only through the verifier's runs.
