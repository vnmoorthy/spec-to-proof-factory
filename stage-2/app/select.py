"""Candidates, the selection rule and field status (stage 2). Pure functions, no I/O.

A candidate is one value for one field, supported by one excerpt of one page. Support is
decided by ``support`` (Appendix A) alone.
"""

from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from urllib.parse import urlsplit

from . import support

KINDS = ("own", "filing", "news", "aggregator")
_AUTHORITY = {"own": 0, "filing": 0, "news": 1, "aggregator": 2, None: 2}  # lower ranks higher
PROVIDERS = ("nimble", "tavily", "kernel", "browserbase")
_RFC3339 = re.compile(r"\d{4}-\d{2}-\d{2}[Tt ]\d{2}:\d{2}:\d{2}(\.\d+)?([Zz]|[+-]\d{2}:\d{2})\Z")
_EPOCH = datetime(1, 1, 1, tzinfo=timezone.utc)


def headers(text: str) -> dict:
    """The page's header lines (§4, Pages), name to trimmed value; the first of a name counts."""
    lines = support._LINE_BREAK.split(text)
    found: dict = {}
    if not support._is_header_line(lines[0]):
        return found
    for line in lines:
        if line == "":
            break
        if support._is_header_line(line):
            name, _, value = line.partition(":")
            found.setdefault(name, value.strip())
    return found


def declared_kind(text: str):
    value = headers(text).get("Kind")
    return value if value in KINDS else None


def kind_of(domain: str, url: str, text: str) -> str:
    declared = declared_kind(text)
    if declared:
        return declared
    try:
        host = urlsplit(url).hostname or ""
    except ValueError:
        host = ""
    return "own" if support.normalise_domain(host) == domain else "aggregator"


def _instant(value: str):
    if not isinstance(value, str) or not _RFC3339.match(value):
        return None
    try:
        return datetime.fromisoformat(value.upper().replace("Z", "+00:00"))
    except ValueError:
        return None


def published_of(text: str):
    """The ``Published`` header when it is an RFC 3339 timestamp, as written; else None."""
    value = headers(text).get("Published")
    return value if value is not None and _instant(value) is not None else None


def page_values(domain: str, text: str) -> dict:
    """(field, value) -> the first sentence of ``text`` (a page, header and all) that supports it."""
    found: dict = {}
    named = support._name_patterns(domain)[1]
    for sentence in support._naming_sentences(domain, support.prose(text)):
        if len(sentence) > support.MAX_EXCERPT or not named.search(sentence):
            continue
        for field in support.FIELDS:
            value = support._value_in(domain, field, sentence)
            if value is not None:
                if isinstance(value, str):
                    value = value.strip()
                found.setdefault((field, value), sentence)
    return found


def rank_key(candidate: dict):
    """Sorts highest first: authority, recency, URL, provider, value."""
    published = candidate["published_at"]
    instant = _instant(published) if published is not None else None
    if instant is None:
        recency = (1, timedelta(0))
    else:
        recency = (0, -(instant - _EPOCH))
    provider = candidate["provider"]
    return (
        _AUTHORITY[candidate["kind"]],
        recency,
        candidate["url"],
        PROVIDERS.index(provider) if provider in PROVIDERS else len(PROVIDERS),
        candidate["value"],  # one field's values share a type
    )


def field_from(candidates: list) -> dict:
    """The field as §Candidates, §The selection rule and §Status describe it."""
    ranked = [dict(c) for c in sorted(candidates, key=rank_key)]
    if not ranked:
        return {"value": None, "status": "unknown", "citations": [], "candidates": []}
    value = ranked[0]["value"]
    for position, candidate in enumerate(ranked):
        candidate["selected"] = position == 0
    return {
        "value": value,
        "status": "known" if all(c["value"] == value for c in ranked) else "contested",
        "citations": [{"url": c["url"], "excerpt": c["excerpt"], "provider": c["provider"]}
                      for c in ranked if c["value"] == value],
        "candidates": ranked,
    }


def assemble(domain: str, sources: list, retrieved_at: str) -> dict:
    """All six fields from the pages a build gathered.

    ``sources``: ordered ``{"url", "text", "provider"}`` page texts; entries of another
    ``kind`` (research claims) add no candidate of their own (RUL-24).
    """
    per_field: dict = {name: {} for name in support.FIELDS}  # field -> (url, value) -> candidate
    for source in sources:
        url, text = source.get("url"), source.get("text")
        if source.get("kind", "page") != "page" or not url or not isinstance(url, str) or not isinstance(text, str):
            continue
        values = page_values(domain, text)
        if not values:
            continue
        kind, published = kind_of(domain, url, text), published_of(text)
        for (field, value), excerpt in values.items():
            per_field[field].setdefault((url, value), {
                "value": value, "url": url, "excerpt": excerpt, "provider": source["provider"],
                "kind": kind, "published_at": published, "retrieved_at": retrieved_at, "selected": False,
            })
    return {name: field_from(list(per_field[name].values())) for name in support.FIELDS}
