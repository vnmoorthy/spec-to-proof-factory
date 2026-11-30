"""All service state, held in memory (RUL-10).

Every method is synchronous and must be called on the event-loop thread. No method
awaits, so each call is atomic and concurrent requests behave as some serial order.
"""

from __future__ import annotations

import copy
import secrets
from datetime import datetime, timezone

from . import select, upgrade

TRACK = "dossier"
FORMAT_VERSION = 1

FIELDS = ("legal_name", "hq_city", "ceo", "founded_year", "headcount_range", "funding_total")
_INT_FIELDS = frozenset({"founded_year", "funding_total"})
_PROVIDERS = frozenset(select.PROVIDERS)


def unknown_fields() -> dict:
    return {name: {"value": None, "status": "unknown", "citations": [], "candidates": []} for name in FIELDS}


class Store:
    def __init__(self) -> None:
        self.epoch = 0
        self._clock: datetime | None = None  # None: follow system time (§3.4)
        self._clear()

    def _clear(self) -> None:
        self._users: dict[str, dict] = {}
        self._emails: dict[str, str] = {}
        self._tokens: dict[str, str] = {}
        self._dossiers: dict[str, dict] = {}  # by normalised domain
        self._idem: dict[tuple, tuple] = {}
        self._journal: list[dict] = []  # one record per provider call, raw answer included
        self._builds: dict[str, dict] = {}  # running builds by domain; never exported
        self._counters = {"user": 0, "dossier": 0, "build": 0}

    # -- reset and clock -------------------------------------------------

    def reset(self, fixture: dict) -> None:
        """`fixture` is already validated by the caller:
        {"now": aware datetime,
         "users": [{"id", "email", "password_hash", "display_name"}, ...]}
        """
        self.epoch += 1
        self._clear()
        self._clock = fixture["now"]
        for user in fixture.get("users", []):
            self.add_user(user["email"], user["password_hash"], user["display_name"], id=user["id"])

    def now(self) -> datetime:
        return self._clock if self._clock is not None else datetime.now(timezone.utc)

    def now_text(self) -> str:
        return self.now().isoformat()

    def set_clock(self, moment: datetime) -> bool:
        if moment < self.now():
            return False
        self._clock = moment
        return True

    # -- users and tokens ------------------------------------------------

    def add_user(self, email: str, password_hash: str, display_name: str, id: str | None = None):
        if email in self._emails or (id is not None and id in self._users):
            return None
        if id is None:
            while True:
                self._counters["user"] += 1
                id = f"u_{self._counters['user']}"
                if id not in self._users:
                    break
        user = {"id": id, "email": email, "password_hash": password_hash, "display_name": display_name}
        self._users[id] = user
        self._emails[email] = id
        return dict(user)

    def user_by_email(self, email: str):
        user_id = self._emails.get(email)
        return None if user_id is None else dict(self._users[user_id])

    def issue_token(self, user_id: str) -> str:
        token = secrets.token_urlsafe(32)
        self._tokens[token] = user_id
        return token

    def user_by_token(self, token: str):
        user_id = self._tokens.get(token)
        return None if user_id is None else dict(self._users[user_id])

    # -- idempotency (§7) ------------------------------------------------

    def idem_lookup(self, user_id: str, method: str, path: str, key: str):
        found = self._idem.get((user_id, method, path, key))
        return None if found is None else (found[0], copy.deepcopy(found[1]))

    def idem_store(self, user_id: str, method: str, path: str, key: str, body_key: str, response: dict) -> None:
        """`body_key` is the caller's canonical text of the compared body."""
        self._idem.setdefault((user_id, method, path, key), (body_key, copy.deepcopy(response)))

    # -- dossiers --------------------------------------------------------

    @staticmethod
    def _summary(dossier: dict) -> dict:
        return {key: dossier[key] for key in ("dossier_id", "domain", "state")}

    def _begin_build(self, dossier: dict, at: datetime | None) -> None:
        self._counters["build"] += 1
        self._builds[dossier["domain"]] = {
            "number": self._counters["build"],
            "started_at": (at or self.now()).isoformat(),
            "spent_before": dossier["spent_units"],
            "claimed": False,
        }
        dossier["state"] = "building"

    def ensure_dossier(self, domain: str, at: datetime | None = None):
        """(summary, created). A created dossier has its first build pending."""
        dossier = self._dossiers.get(domain)
        if dossier is not None:
            return self._summary(dossier), False
        self._counters["dossier"] += 1
        dossier = {
            "dossier_id": f"d_{self._counters['dossier']}",
            "domain": domain,
            "state": "building",
            "outcome": None,  # state of the last build that ended
            "researched_at": None,
            "spent_units": 0,
            "fields": unknown_fields(),
        }
        self._dossiers[domain] = dossier
        self._begin_build(dossier, at)
        return self._summary(dossier), True

    def start_refresh(self, domain: str, at: datetime | None = None):
        """Summary, or None when there is no dossier. A running build is not restarted."""
        dossier = self._dossiers.get(domain)
        if dossier is None:
            return None
        if domain not in self._builds:
            self._begin_build(dossier, at)
        return self._summary(dossier)

    def get_dossier(self, domain: str):
        dossier = self._dossiers.get(domain)
        if dossier is None:
            return None
        keys = ("dossier_id", "domain", "state", "researched_at", "spent_units", "fields")
        return {key: copy.deepcopy(dossier[key]) for key in keys}

    def list_dossiers(self, q: str | None, limit: int, offset: int):
        needle = (q or "").casefold()
        matches = []
        for domain in sorted(self._dossiers):
            dossier = self._dossiers[domain]
            name = dossier["fields"]["legal_name"]["value"]
            if needle and needle not in domain.casefold() and needle not in (name or "").casefold():
                continue
            matches.append({
                "dossier_id": dossier["dossier_id"],
                "domain": domain,
                "state": dossier["state"],
                "legal_name": name,
                "researched_at": dossier["researched_at"],
                "spent_units": dossier["spent_units"],
            })
        page = matches[offset:offset + limit]
        return page, offset + len(page) < len(matches)

    # -- builds (called by the builder and gateway) ----------------------

    def claim_build(self, domain: str, epoch: int):
        """The pending build of `domain`, handed out once; otherwise None."""
        build = self._builds.get(domain)
        if epoch != self.epoch or build is None or build["claimed"]:
            return None
        build["claimed"] = True
        return {"number": build["number"], "started_at": build["started_at"]}

    def _live(self, domain: str, epoch: int, number: int) -> bool:
        build = self._builds.get(domain)
        return epoch == self.epoch and build is not None and build["number"] == number

    def open_call(self, domain: str, epoch: int, number: int, provider: str, operation: str,
                  request: dict, units: int):
        """Write-ahead record of a provider call, reserving its full cost (§9).
        `spent_units` moves when the call is settled by close_call, so it never falls (RUL-7).
        None when the build is stale: the call must not be made (RUL-9)."""
        if not self._live(domain, epoch, number):
            return None
        record = {
            "seq": len(self._journal) + 1,
            "domain": domain,
            "build": number,
            "provider": provider,
            "operation": operation,
            "request": copy.deepcopy(request),
            "reserved_units": units,
            "charged_units": 0,
            "started_at": self.now_text(),
            "ended_at": None,
            "outcome": "in_flight",
            "attempts": [],
        }
        self._journal.append(record)
        return record["seq"]

    def note_response(self, epoch: int, seq: int, raw: dict) -> None:
        """Append one raw answer (a research run has several) to a call's record."""
        if epoch == self.epoch:
            self._journal[seq - 1]["attempts"].append({"at": self.now_text(), "raw": raw})

    def close_call(self, epoch: int, seq: int, outcome: str, refund: bool = False) -> None:
        if epoch != self.epoch:
            return
        record = self._journal[seq - 1]
        if record["ended_at"] is not None:
            return
        record["outcome"] = outcome
        record["ended_at"] = self.now_text()
        if not refund:
            record["charged_units"] = record["reserved_units"]
            self._dossiers[record["domain"]]["spent_units"] += record["charged_units"]

    def journal(self, domain: str | None = None) -> list:
        return copy.deepcopy([r for r in self._journal if domain is None or r["domain"] == domain])

    def finish_build(self, domain: str, epoch: int, number: int, ready: bool, fields: dict | None = None) -> bool:
        if not self._live(domain, epoch, number):
            return False
        build = self._builds.pop(domain)
        dossier = self._dossiers[domain]
        dossier["state"] = dossier["outcome"] = "ready" if ready else "failed"
        if ready:
            dossier["fields"] = copy.deepcopy(fields)
            dossier["researched_at"] = build["started_at"]
        return True

    # -- export and import (§10) -----------------------------------------

    def export_state(self) -> dict:
        dossiers = []
        for domain in sorted(self._dossiers):
            dossier = copy.deepcopy(self._dossiers[domain])
            build = self._builds.get(domain)
            if build is not None:  # as it was before the running build
                dossier["state"] = dossier["outcome"] or "failed"
                dossier["outcome"] = dossier["state"]
                dossier["spent_units"] = build["spent_before"]
            dossiers.append(dossier)
        journal = copy.deepcopy(self._journal)
        for record in journal:
            if record["ended_at"] is None:
                record["outcome"] = "unobserved"
                record["charged_units"] = record["reserved_units"]
                record["ended_at"] = record["started_at"]
        return {
            "track": TRACK,
            "format_version": FORMAT_VERSION,
            "state": {
                "counters": dict(self._counters),
                "users": [dict(self._users[i]) for i in sorted(self._users)],
                "tokens": [{"token": t, "user_id": u} for t, u in sorted(self._tokens.items())],
                "dossiers": dossiers,
                "idempotency": [
                    {"user_id": k[0], "method": k[1], "path": k[2], "key": k[3],
                     "body_key": v[0], "response": copy.deepcopy(v[1])}
                    for k, v in sorted(self._idem.items())
                ],
                "journal": journal,
            },
        }

    def import_state(self, envelope) -> bool:
        """Replace all state with an export. False: invalid, nothing changed."""
        try:
            loaded = _load(envelope)
        except (KeyError, TypeError, ValueError, AttributeError, RecursionError):
            return False
        self.epoch += 1
        self._clear()
        self.__dict__.update(loaded)
        return True


# -- import validation ---------------------------------------------------

def _need(condition: bool) -> None:
    if not condition:
        raise ValueError("invalid state")


def _is(value, kind) -> bool:
    return isinstance(value, kind) and not (kind is int and isinstance(value, bool))


def _take(obj, **kinds) -> dict:
    _need(isinstance(obj, dict))
    for name, kind in kinds.items():
        _need(_is(obj[name], kind))
    return {name: copy.deepcopy(obj[name]) for name in kinds}


def _timestamp(value) -> None:
    _need(isinstance(value, str) and datetime.fromisoformat(value).tzinfo is not None)


def _load_candidate(raw, name: str) -> dict:
    kind = int if name in _INT_FIELDS else str
    item = _take(raw, value=kind, url=str, excerpt=str, provider=str, retrieved_at=str, selected=bool)
    _need(item["provider"] in _PROVIDERS and 1 <= len(item["excerpt"]) <= 500)
    _need(raw["kind"] is None or raw["kind"] in select.KINDS)
    _need(raw["published_at"] is None or isinstance(raw["published_at"], str))
    _timestamp(item["retrieved_at"])
    item.update(kind=raw["kind"], published_at=raw["published_at"])
    return item


def _load_fields(fields) -> dict:
    """Validated fields. Stage-1 fields have no ``candidates``; stage-2 fields all do."""
    _need(isinstance(fields, dict) and set(fields) == set(FIELDS))
    stage_two = all(isinstance(fields[n], dict) and "candidates" in fields[n] for n in FIELDS)
    _need(stage_two or not any("candidates" in fields[n] for n in FIELDS))
    result = {}
    for name in FIELDS:
        entry = fields[name]
        value, status, citations = entry["value"], entry["status"], entry["citations"]
        _need(isinstance(citations, list))
        if value is None:
            _need(status == "unknown" and not citations)
        else:
            _need(status in (("known", "contested") if stage_two else ("known",)) and citations
                  and _is(value, int if name in _INT_FIELDS else str))
        cited = []
        for citation in citations:
            item = _take(citation, url=str, excerpt=str, provider=str)
            _need(item["provider"] in _PROVIDERS and 1 <= len(item["excerpt"]) <= 500)
            cited.append(item)
        result[name] = {"value": value, "status": status, "citations": cited}
        if stage_two:
            _need(isinstance(entry["candidates"], list) and bool(entry["candidates"]) == (value is not None))
            result[name]["candidates"] = [_load_candidate(c, name) for c in entry["candidates"]]
    return result


def _load(envelope) -> dict:
    _need(isinstance(envelope, dict) and envelope["track"] == TRACK)
    version = envelope["format_version"]
    _need(_is(version, int) and version == FORMAT_VERSION)
    state = envelope["state"]
    _need(isinstance(state, dict))
    for name in ("users", "tokens", "dossiers", "idempotency", "journal"):
        _need(isinstance(state[name], list))
    counters = _take(state["counters"], user=int, dossier=int, build=int)

    users, emails = {}, {}
    for raw in state["users"]:
        user = _take(raw, id=str, email=str, password_hash=str, display_name=str)
        _need(user["id"] not in users and user["email"] not in emails)
        users[user["id"]] = user
        emails[user["email"]] = user["id"]

    tokens = {}
    for raw in state["tokens"]:
        item = _take(raw, token=str, user_id=str)
        _need(item["user_id"] in users and item["token"] not in tokens)
        tokens[item["token"]] = item["user_id"]

    dossiers, ids = {}, set()
    for raw in state["dossiers"]:
        dossier = _take(raw, dossier_id=str, domain=str, state=str, spent_units=int)
        _need(dossier["state"] in ("ready", "failed") and dossier["spent_units"] >= 0)
        outcome, researched = raw["outcome"], raw["researched_at"]
        _need(outcome in (None, "ready", "failed"))
        if researched is not None:
            _timestamp(researched)
        _need(dossier["domain"] not in dossiers and dossier["dossier_id"] not in ids)
        ids.add(dossier["dossier_id"])
        dossier.update(outcome=outcome, researched_at=researched, fields=_load_fields(raw["fields"]))
        dossiers[dossier["domain"]] = dossier

    idem = {}
    for raw in state["idempotency"]:
        item = _take(raw, user_id=str, method=str, path=str, key=str, body_key=str, response=dict)
        key = (item["user_id"], item["method"], item["path"], item["key"])
        _need(item["user_id"] in users and key not in idem)
        idem[key] = (item["body_key"], item["response"])

    journal = []
    for position, raw in enumerate(state["journal"], start=1):
        record = _take(raw, seq=int, domain=str, build=int, provider=str, operation=str, request=dict,
                       reserved_units=int, charged_units=int, started_at=str, ended_at=str,
                       outcome=str, attempts=list)
        _need(record["seq"] == position)
        journal.append(record)

    for domain, dossier in dossiers.items():
        if "candidates" not in dossier["fields"][FIELDS[0]]:  # a stage-1 export
            dossier["fields"] = upgrade.fields_from_journal(domain, dossier, journal)

    return {"_users": users, "_emails": emails, "_tokens": tokens, "_dossiers": dossiers,
            "_idem": idem, "_journal": journal, "_counters": counters}
