"""Reading a research claim's path."""

from __future__ import annotations

import re

from .support import FIELDS


def claimed_field(path) -> str | None:
    """The field a claim's path (``ceo``, ``$.ceo``, ``/ceo/0`` ...) names."""
    for token in re.split(r"[^A-Za-z_]+", path if isinstance(path, str) else ""):
        if token in FIELDS:
            return token
    return None
