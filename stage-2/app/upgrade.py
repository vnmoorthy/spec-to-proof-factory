"""Candidates for a dossier imported from a stage-1 export.

"Each imported field gains one candidate for every value that text the providers served to
the dossier's last stage-1 build that completed ``ready`` supports for that field, once for
each page whose served text supports it." The texts are read from the retained raw answers.
Pure functions, no I/O.
"""

from __future__ import annotations

import json

from . import select, support
from .claims import claimed_field

# Which served text of a page gives its candidate when several support the value.
_FULL, _CLAIM, _SNIPPET = 0, 1, 2


def _dict(value) -> dict:
    return value if isinstance(value, dict) else {}


def _list(value) -> list:
    return value if isinstance(value, list) else []


def _payloads(record: dict):
    for attempt in _list(record.get("attempts")):
        raw = _dict(_dict(attempt).get("raw"))
        status = raw.get("status")
        if not isinstance(status, int) or not 200 <= status < 300:
            continue
        try:
            yield _dict(json.loads(raw.get("body") or ""))
        except (ValueError, TypeError, RecursionError):
            continue


def served_texts(record: dict) -> list:
    """``(url, text, provider, rank, claim)`` for every page text in one call's answers;
    ``claim`` is ``(field, claimed value)`` for a research excerpt, else None."""
    provider, operation = record.get("provider"), record.get("operation")
    found = []

    def add(url, text, rank, claim=None):
        if isinstance(url, str) and url and isinstance(text, str) and text:
            found.append((url, text, provider, rank, claim))

    for payload in _payloads(record):
        if operation == "research":
            output = _dict(payload.get("output"))
            content = _dict(output.get("content"))
            for claim in _list(_dict(output.get("trust")).get("claims")):
                name = claimed_field(_dict(claim).get("path"))
                for cited in _list(_dict(claim).get("citations")):
                    for excerpt in _list(_dict(cited).get("excerpts")):
                        add(_dict(cited).get("url"), excerpt, _CLAIM, (name, content.get(name)))
        elif operation == "search":
            for item in map(_dict, _list(payload.get("results"))):
                if provider == "nimble":
                    add(item.get("url"), item.get("content"), _FULL if item.get("content") else _SNIPPET)
                    add(item.get("url"), item.get("description"), _SNIPPET)
                else:
                    add(item.get("url"), item.get("raw_content"), _FULL)
                    add(item.get("url"), item.get("content"), _SNIPPET)
        elif operation == "extract":
            asked = _dict(record.get("request")).get("url")
            if provider == "nimble":
                code = payload.get("status_code")
                if payload.get("status") == "success" and not (isinstance(code, (int, float)) and code >= 400):
                    add(payload.get("url") or asked, _dict(payload.get("data")).get("markdown"), _FULL)
            else:
                for item in map(_dict, _list(payload.get("results"))):
                    add(item.get("url") or asked, item.get("raw_content"), _FULL)
    return found


def _collapsed(text: str) -> str:
    return " ".join(text.split())


def last_ready_texts(dossier: dict, journal: list) -> list:
    """The served texts of the dossier's last stage-1 build that completed ``ready``.

    ``spent_units`` is that of the state exported, so builds past the one at which the
    charges reach it were still running; of the rest, the last with an answered call.
    """
    builds: dict = {}
    for record in journal:
        if record.get("domain") == dossier["domain"]:
            builds.setdefault(record.get("build"), []).append(record)
    total, chosen = 0, None
    for number in sorted(builds):
        records = builds[number]
        total += sum(r.get("charged_units") or 0 for r in records)
        if total > dossier["spent_units"]:
            break
        if any(r.get("outcome") == "ok" for r in records):
            chosen = number
        if total == dossier["spent_units"]:
            break
    return [text for record in builds.get(chosen, []) for text in served_texts(record)]


def fields_from_journal(domain: str, dossier: dict, journal: list) -> dict:
    """Stage-2 fields for an imported stage-1 dossier (its fields are already validated)."""
    old, at = dossier["fields"], dossier["researched_at"]
    per_field: dict = {name: {} for name in support.FIELDS}  # field -> (url, value) -> (rank, candidate)
    texts = last_ready_texts(dossier, journal) if at is not None else []
    meta: dict = {}  # url -> (kind, published_at) as the served page headers record them
    prose: dict = {}  # url -> the prose of its full texts
    for url, text, _, rank, _ in texts:
        if rank == _FULL:
            kind, published = meta.get(url, (None, None))
            meta[url] = (kind or select.declared_kind(text), published or select.published_of(text))
            prose.setdefault(url, []).append(_collapsed(support.prose(text)))

    def offer(field, value, url, excerpt, provider, rank):
        kind, published = meta.get(url, (None, None))
        held = per_field[field].get((url, value))
        if held is None or rank < held[0]:
            per_field[field][(url, value)] = (rank, {
                "value": value, "url": url, "excerpt": excerpt, "provider": provider, "kind": kind,
                "published_at": published, "retrieved_at": at, "selected": False})

    for url, text, provider, rank, claim in sorted(texts, key=lambda t: (t[3], t[0], t[2] or "", t[1])):
        if provider not in select.PROVIDERS:
            continue
        for (field, value), excerpt in select.page_values(domain, text).items():
            # A research excerpt counts for its own field and claimed value (RUL-3 b) ...
            if claim is not None and (field != claim[0] or not support.claim_matches(field, claim[1], value)):
                continue
            # A partial text may cut a sentence short: where the whole page is held, the
            # excerpt must be in it; a snippet alone counts only for a finished sentence.
            if rank != _FULL:
                if url in prose:
                    if not any(excerpt in body for body in prose[url]):
                        continue
                elif rank == _SNIPPET and not excerpt.rstrip("\"”’)").endswith((".", "!", "?")):
                    continue
            offer(field, value, url, excerpt, provider, rank)
    # What the exported dossier cited stays a candidate.
    if at is not None:
        for field, entry in old.items():
            for citation in entry["citations"]:
                value = entry["value"].strip() if isinstance(entry["value"], str) else entry["value"]
                offer(field, value, citation["url"], citation["excerpt"], citation["provider"], _SNIPPET + 1)
    return {name: select.field_from([c for _, c in per_field[name].values()]) for name in support.FIELDS}
