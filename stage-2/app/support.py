"""Appendix A: when an excerpt supports a value. Pure functions, no I/O.

Section numbers in comments refer to the stage 1 requirements.
"""

import re
import unicodedata
from functools import lru_cache

FIELDS = (
    "legal_name",
    "hq_city",
    "ceo",
    "founded_year",
    "headcount_range",
    "funding_total",
)

MAX_EXCERPT = 500
MAX_CITATIONS = 5

# A.4, matched exactly as written.
SUFFIXES = (
    "Inc.", "Corp.", "LLC", "LLP", "L.P.", "Ltd", "Limited", "Pty Ltd", "plc", "PLC",
    "GmbH", "AG", "KG", "SE", "AS", "A/S", "ASA", "AB", "Oy", "Oyj", "B.V.", "N.V.",
    "S.A.", "S.A.S.", "S.L.", "S.r.l.", "S.p.A.", "s.r.o.", "a.s.", "K.K.",
)
_DOTTED_SUFFIXES = tuple(s for s in SUFFIXES if s.endswith("."))

_HEADCOUNT_RANGES = (
    (10, "1-10"), (50, "11-50"), (200, "51-200"), (500, "201-500"),
    (1000, "501-1000"), (5000, "1001-5000"), (10000, "5001-10000"),
)

_LINE_BREAK = re.compile(r"\r\n|\r|\n")
_LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")
_NUMBER_CHUNK = re.compile(r"[0-9]+(?:[.,][0-9]+)*")
_WELL_FORMED = re.compile(r"(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:\.[0-9]+)?")
_AMOUNT_PREFIX = re.compile(r"US\$|USD|\$", re.IGNORECASE)
_SHORT_SCALE = re.compile(r"mn|bn|k|m", re.IGNORECASE)
_WORD_SCALE = re.compile(r" (?:thousand|million|billion)", re.IGNORECASE)
_DOLLARS = re.compile(r" (?:US )?dollars", re.IGNORECASE)
_SCALES = {
    "": 1, "k": 10**3, "thousand": 10**3, "m": 10**6, "mn": 10**6, "million": 10**6,
    "bn": 10**9, "billion": 10**9,
}


# ---------------------------------------------------------------- domains (§4)

def normalise_domain(raw):
    """The normalised domain, or None when it is not a valid host name."""
    if not isinstance(raw, str):
        return None
    domain = raw.strip().lower()
    if domain.endswith("."):
        domain = domain[:-1]
    if domain.startswith("www."):
        domain = domain[4:]
    if len(domain) > 253:
        return None
    labels = domain.split(".")
    if len(labels) < 2 or not all(_LABEL.fullmatch(label) for label in labels):
        return None
    return domain


def company_name(domain):
    return domain.split(".")[0].replace("-", " ")


# ---------------------------------------------------------------- pages (§4, A.1)

def _is_word_char(ch):
    return ch.isalnum()


def _bounded(text, start, end):
    """No letter or digit directly before `start` or after `end`."""
    return (start == 0 or not _is_word_char(text[start - 1])) and (
        end >= len(text) or not _is_word_char(text[end])
    )


def _is_capitalised_word(word):
    return (
        len(word) >= 2
        and unicodedata.category(word[0]) == "Lu"
        and all(unicodedata.category(c) == "Ll" or unicodedata.category(c)[0] == "M" for c in word[1:])
        and any(unicodedata.category(c) == "Ll" for c in word[1:])
    )


def _is_uppercase_word(word):
    letters = [c for c in word if unicodedata.category(c)[0] != "M"]
    return len(letters) >= 2 and all(unicodedata.category(c) == "Lu" for c in letters)


def _is_header_line(line):
    name, colon, rest = line.partition(":")
    if not colon or (rest and not rest[0].isspace()):
        return False
    return all(_is_capitalised_word(part) for part in name.split("-"))


def prose(text):
    """The page text without its header lines."""
    lines = _LINE_BREAK.split(text)
    if not _is_header_line(lines[0]):
        return text
    for index, line in enumerate(lines):
        if line == "":
            return "\n".join(lines[index + 1:])
    return ""


def _ends_suffix(line, dot):
    """Whether the '.' at `dot` ends a legal-form suffix written as a whole word."""
    for suffix in _DOTTED_SUFFIXES:
        start = dot + 1 - len(suffix)
        if start >= 0 and line.startswith(suffix, start) and _bounded(line, start, dot + 1):
            return True
    return False


_SENTENCE_END = re.compile(r"[.!?]")
_CLOSERS = '"”’)'


def sentences(text):
    """A.1 sentences of some prose, each with whitespace runs written as one space."""
    found = []
    for line in _LINE_BREAK.split(text):
        begin = 0
        for match in _SENTENCE_END.finditer(line):
            end = match.end()
            while end < len(line) and line[end] in _CLOSERS:
                end += 1
            if end >= len(line) or not line[end].isspace():
                continue
            if match.group() == "." and _ends_suffix(line, match.start()):
                continue
            found.append(line[begin:end])
            begin = end
        found.append(line[begin:])
    return [collapsed for collapsed in (" ".join(s.split()) for s in found) if collapsed]


# ---------------------------------------------------------------- matching (A.2, A.3)

def _whole(phrases):
    """Case-insensitive whole-word pattern; longest alternative first."""
    body = "|".join(re.escape(p) for p in sorted(phrases, key=len, reverse=True))
    # A lookahead finds overlapping occurrences as well.
    return re.compile(rf"(?<![^\W_])(?=((?:{body})(?![^\W_])))", re.IGNORECASE)


def _spans(pattern, text):
    return [match.span(1) for match in pattern.finditer(text)]


_STATEMENTS = {
    "legal_name": ("legal name", "registered name", "registered as", "registered company",
                   "legal entity", "name of record"),
    "hq_city": ("headquartered in", "headquarters in", "head office in", "based in",
                "registered office in", "registered seat in"),
    "ceo": ("chief executive officer", "chief executive", "CEO"),
    "founded_year": ("founded", "founding", "established", "incorporated"),
    "headcount_range": ("employs", "employees", "staff", "people", "headcount", "workforce"),
    "funding_total": ("raised", "funding", "invested", "investment"),
}
_STATEMENT_PATTERNS = {field: _whole(phrases) for field, phrases in _STATEMENTS.items()}
_NEGATION = _whole((
    "in talks to", "plans to", "planning to", "wants to", "expects to", "hopes to",
    "aims to", "seeking", "could", "would", "might", "reportedly", "rumoured", "former",
    "formerly", "will become", "not",
))


@lru_cache(maxsize=256)
def _name_patterns(domain):
    """(the company's name, the name or the domain)"""
    name = company_name(domain)
    return _whole((name,)), _whole((name, domain))


@lru_cache(maxsize=256)
def _mention_pattern(domain):
    """Matches every line that may hold a sentence naming the company, and more."""
    loose = r"\s+".join(re.escape(word) for word in company_name(domain).split())
    return re.compile(f"{loose}|{re.escape(domain)}", re.IGNORECASE)


def _naming_sentences(domain, body):
    """The sentences of some prose that can name the company, without splitting the rest."""
    mention = _mention_pattern(domain)
    return [
        sentence
        for line in _LINE_BREAK.split(body) if mention.search(line)
        for sentence in sentences(line)
    ]


# ---------------------------------------------------------------- value formats (A.4)

def _words(text):
    """(start, end, is_capitalised, is_uppercase) for each maximal run of letters and digits."""
    found = []
    start = None
    for index, ch in enumerate(text + " "):
        if ch.isalnum() or (start is not None and unicodedata.category(ch)[0] == "M"):
            if start is None:
                start = index
        elif start is not None:
            word = text[start:index]
            found.append((start, index, _is_capitalised_word(word), _is_uppercase_word(word)))
            start = None
    return found


def _legal_names(domain, text):
    starts = {}
    words = {w[0]: w for w in _words(text)}
    any_name = _name_patterns(domain)[1]
    for match in any_name.finditer(text):
        start = match.start()
        # Both the name and the domain may match here; try each of them.
        for candidate in (company_name(domain), domain):
            found = re.compile(re.escape(candidate), re.IGNORECASE).match(text, start)
            if not found or not _bounded(text, start, found.end()):
                continue
            position = found.end()
            while position < len(text):
                suffix_end = _suffix_after(text, position)
                if suffix_end is not None:
                    starts[start] = min(suffix_end, starts.get(start, suffix_end))
                    break
                word = words.get(position + 1)
                if text[position] != " " or word is None or not (word[2] or word[3]):
                    break
                position = word[1]
    return [text[start:end] for start, end in starts.items()]


def _suffix_after(text, position):
    """End of ', Suffix' or ' Suffix' starting at `position` (shortest), else None."""
    if text.startswith(",", position):
        position += 1
    if not text.startswith(" ", position):
        return None
    begin = position + 1
    ends = [
        begin + len(s) for s in SUFFIXES
        if text.startswith(s, begin)
        and (begin + len(s) >= len(text) or not _is_word_char(text[begin + len(s)]))
    ]
    return min(ends, default=None)


def _places(text):
    words = _words(text)
    by_start = {w[0]: w for w in words}
    by_end = {w[1]: w for w in words}
    found = []
    for _, phrase_end in _spans(_STATEMENT_PATTERNS["hq_city"], text):
        start = phrase_end + 1
        word = by_start.get(start)
        if not text.startswith(" ", phrase_end) or word is None or not word[2]:
            continue
        before = by_end.get(start - 1)
        if before is not None and before[2]:
            continue  # part of a longer run
        end = word[1]
        while end < len(text) and text[end] in " -":
            following = by_start.get(end + 1)
            if following is None or not following[2]:
                break
            end = following[1]
        found.append(text[start:end])
    return found


def _people(domain, text):
    spans = sorted(
        _spans(_name_patterns(domain)[0], text) + _spans(_STATEMENT_PATTERNS["ceo"], text)
    )
    pieces, done = [], 0
    for start, end in spans:
        if start >= done:
            pieces.append(text[done:start])
            pieces.append("\x00")
        done = max(done, end)
    pieces.append(text[done:])
    remaining = "".join(pieces)

    runs = []
    for start, end, capitalised, _ in _words(remaining):
        if not capitalised:
            continue
        if runs and start == runs[-1][1] + 1 and remaining[start - 1] == " ":
            runs[-1][1] = end
            runs[-1][2] += 1
        else:
            runs.append([start, end, 1])
    return [remaining[start:end] for start, end, count in runs if count in (2, 3)]


def _number_at(text, start):
    """End of the well-formed number that begins at `start`, else None."""
    match = _NUMBER_CHUNK.match(text, start)
    if match is None or not _WELL_FORMED.fullmatch(match.group()):
        return None
    return match.end()


def _amounts(text):
    """(start, end, number, scale) for every amount in the text."""
    def free_after(end):
        return end >= len(text) or not _is_word_char(text[end])

    def free_before(start):
        return start == 0 or not _is_word_char(text[start - 1])

    found = []
    # `$`, `US$` or `USD`, an optional space, a number, an optional scale.
    for prefix in _AMOUNT_PREFIX.finditer(text):
        if not free_before(prefix.start()):
            continue
        begin = prefix.end() + (1 if text.startswith(" ", prefix.end()) else 0)
        number_end = _number_at(text, begin)
        if number_end is None:
            continue
        options = []
        for pattern in (_WORD_SCALE, _SHORT_SCALE):
            scale = pattern.match(text, number_end)
            if scale and free_after(scale.end()):
                options.append((scale.end(), scale.group().strip().lower()))
        if free_after(number_end):
            options.append((number_end, ""))
        if options:
            end, scale = max(options)
            found.append((prefix.start(), end, text[begin:number_end], scale))
    # A number, an optional word scale, then `dollars` or `US dollars`.
    for chunk in _NUMBER_CHUNK.finditer(text):
        if not free_before(chunk.start()) or not _WELL_FORMED.fullmatch(chunk.group()):
            continue
        position, scale = chunk.end(), ""
        word = _WORD_SCALE.match(text, position)
        if word:
            position, scale = word.end(), word.group().strip().lower()
        unit = _DOLLARS.match(text, position)
        if unit and free_after(unit.end()):
            found.append((chunk.start(), unit.end(), chunk.group(), scale))
    return found


def _plain_numbers(text):
    """Number texts that are not next to a letter and not part of an amount."""
    amounts = _amounts(text)
    found = []
    for chunk in _NUMBER_CHUNK.finditer(text):
        start, end = chunk.span()
        if not _bounded(text, start, end) or not _WELL_FORMED.fullmatch(chunk.group()):
            continue
        if any(a_start < end and start < a_end for a_start, a_end, _, _ in amounts):
            continue
        found.append(chunk.group())
    return found


# ---------------------------------------------------------------- normalisation (A.5)

def _years(text):
    return [
        int(n) for n in _plain_numbers(text)
        if len(n) == 4 and n.isdigit() and 1800 <= int(n) <= 2099
    ]


def _range_of(count):
    return next((label for top, label in _HEADCOUNT_RANGES if count <= top), "10001+")


def _headcounts(text):
    found = []
    for number in _plain_numbers(text):
        if "." in number:
            continue
        digits = number.replace(",", "").lstrip("0")
        if not digits:
            continue
        # Any number this long is far beyond the last bound.
        count = int(digits) if len(digits) <= 6 else 10**6
        found.append(_range_of(count))
    return found


def _dollars(text):
    found = []
    for _, _, number, scale in _amounts(text):
        whole, _, fraction = number.replace(",", "").partition(".")
        if len(whole) + len(fraction) > MAX_EXCERPT:
            continue
        value, remainder = divmod(int(whole + fraction) * _SCALES[scale], 10 ** len(fraction))
        if remainder == 0:
            found.append(value)
    return found


def _values(domain, field, text):
    if field == "legal_name":
        return _legal_names(domain, text)
    if field == "hq_city":
        return _places(text)
    if field == "ceo":
        return _people(domain, text)
    if field == "founded_year":
        return _years(text)
    if field == "headcount_range":
        return _headcounts(text)
    if field == "funding_total":
        return _dollars(text)
    return []


# ---------------------------------------------------------------- support (A.2)

def _single_sentence(excerpt):
    """The excerpt with whitespace collapsed, if it is exactly one sentence."""
    text = " ".join(excerpt.split())
    return text if sentences(text) == [text] else None


def _value_in(domain, field, text):
    """Conditions 2 to 5 of A.2 for a text already known to be one sentence."""
    if not _name_patterns(domain)[1].search(text):
        return None
    if not _STATEMENT_PATTERNS[field].search(text) or _NEGATION.search(text):
        return None
    values = _values(domain, field, text)
    if not values or any(v != values[0] for v in values):
        return None
    return values[0]


def supported_value(domain, field, excerpt):
    """The value the excerpt supports for the field, or None."""
    text = _single_sentence(excerpt)
    if text is None or field not in _STATEMENT_PATTERNS:
        return None
    return _value_in(domain, field, text)


# ---------------------------------------------------------------- research claims

# A claimed value may be spelt in any way; this reads numbers with an optional scale.
_CLAIM_NUMBER = re.compile(
    r"([0-9]+(?:,[0-9]{3})*(?:\.[0-9]+)?)\s*(thousand|million|billion|mn|mm|bn|k|m|b)?(?![^\W\d_])",
    re.IGNORECASE,
)
_CLAIM_SCALES = {**_SCALES, "mm": 10**6, "b": 10**9}


def _claim_numbers(claimed):
    found = []
    for number, scale in _CLAIM_NUMBER.findall(claimed[:MAX_EXCERPT]):
        whole, _, fraction = number.replace(",", "").partition(".")
        value, remainder = divmod(
            int(whole + fraction) * _CLAIM_SCALES[scale.lower()], 10 ** len(fraction)
        )
        found.append(value if remainder == 0 else None)
    return found


def _loose(text):
    return " ".join(text.replace(",", " ").split()).rstrip(".").casefold()


def claim_matches(field, claimed, value):
    """Whether a research claim's value is the (normalised) supported value."""
    if isinstance(claimed, bool) or not isinstance(claimed, (str, int, float)):
        return False
    if field in ("founded_year", "funding_total", "headcount_range"):
        if not isinstance(claimed, str):
            if field == "headcount_range":
                return claimed >= 1 and _range_of(claimed) == value
            return claimed == value
        if field == "founded_year":
            return str(value) in re.findall(r"(?<![0-9])[0-9]{4}(?![0-9])", claimed)
        if field == "funding_total":
            return value in _claim_numbers(claimed)
        if "".join(claimed.replace(",", "").split()) == value:
            return True
        numbers = _claim_numbers(claimed)
        return bool(numbers) and all(
            n is not None and n >= 1 and _range_of(n) == value for n in numbers
        )
    if not isinstance(claimed, str):
        return False
    if field == "hq_city" and _loose(claimed.split(",")[0]) == _loose(value):
        return True  # "Lisbon, Portugal" claims the city Lisbon
    return _loose(claimed) == _loose(value)


# ---------------------------------------------------------------- deciding a dossier

def decide(domain, sources):
    """Fields of a dossier from evidence.

    `sources` is an ordered list of {"url", "text", "provider", "kind"}. A "page" text is
    the full text a provider served for the page. A "claim" text is the excerpt of one
    research citation, and the source also has the claim's "field" and "claimed_value":
    it counts only for that field, and only when the excerpt supports that value. From
    pages, only whole sentences are cited.
    """
    # Provider answers are untrusted: a source without a URL and a text cites nothing.
    usable = [
        s for s in sources
        if isinstance(s.get("url"), str) and s["url"] and isinstance(s.get("text"), str)
    ]
    pages = [s for s in usable if s["kind"] == "page"]
    claims = [s for s in usable if s["kind"] != "page"]

    held = {}  # url -> the prose of each gathered page
    candidates = []  # (url, excerpt, provider, claim or None), page-derived first
    for source in pages:
        url = source["url"]
        body = prose(source["text"])
        held.setdefault(url, []).append(body)
        candidates.extend(
            (url, s, source["provider"], None) for s in _naming_sentences(domain, body)
        )
    for source in claims:
        url = source["url"]
        text = _single_sentence(source["text"])
        if text is None or source.get("field") not in FIELDS:
            continue
        # An excerpt is judged as delivered, but when we hold the page it must occur
        # in that page's prose: neither invented nor taken from the header.
        if url in held and not any(text in " ".join(body.split()) for body in held[url]):
            continue
        candidates.append((url, text, source["provider"], source))

    named = _name_patterns(domain)[1]
    support = {field: {} for field in FIELDS}  # field -> value -> {(url, excerpt): provider}
    for url, text, provider, claim in candidates:
        if len(text) > MAX_EXCERPT or not named.search(text):
            continue
        for field in FIELDS if claim is None else (claim["field"],):
            value = _value_in(domain, field, text)
            if value is None:
                continue
            if claim is not None and not claim_matches(field, claim.get("claimed_value"), value):
                continue
            support[field].setdefault(value, {}).setdefault((url, text), provider)

    fields = {}
    for field in FIELDS:
        values = support[field]
        if not values:
            fields[field] = {"value": None, "status": "unknown", "citations": []}
            continue
        # max() keeps the first of equals, which is the first to appear.
        value = max(values, key=lambda v: len(values[v]))
        fields[field] = {
            "value": value,
            "status": "known",
            "citations": [
                {"url": url, "excerpt": excerpt, "provider": provider}
                for (url, excerpt), provider in list(values[value].items())[:MAX_CITATIONS]
            ],
        }
    return fields
