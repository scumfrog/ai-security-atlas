"""Plain-text cleaning for untrusted content. Nothing here interprets markup."""

from __future__ import annotations

import unicodedata

# Invisible or direction-changing characters, plus the markers used to split emoji.
_STRIP = frozenset("\u200b\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069\ufeff\u00ad")


def clean_text(value: str) -> str:
    """Collapse whitespace and remove control, bidi and zero-width characters."""
    normalized = unicodedata.normalize("NFC", value)
    kept = (
        " " if ch.isspace() else ch
        for ch in normalized
        if ch.isspace() or (ch not in _STRIP and unicodedata.category(ch) != "Cc")
    )
    return " ".join("".join(kept).split())


def strip_symbols(value: str) -> str:
    """Remove emoji and pictographs; used for headings, whose emoji are decoration."""
    kept = (
        ch
        for ch in value
        if unicodedata.category(ch) not in {"So", "Sk", "Mn", "Me", "Cf"}
        and ch not in {"\u200d", "\ufe0f"}
    )
    return " ".join("".join(kept).split())


def words(value: str) -> str:
    """Lowercase words joined by single spaces and padded, for whole-word phrase matching.

    Linear time and no regular expressions, so imported text cannot cause ReDoS.
    """
    folded = "".join(ch if ch.isalnum() else " " for ch in value.casefold())
    return f" {' '.join(folded.split())} "


def slugify(value: str, max_length: int = 80) -> str:
    decomposed = unicodedata.normalize("NFKD", value.casefold())
    ascii_only = "".join(
        ch if ch.isascii() and ch.isalnum() else " "
        for ch in decomposed
        if unicodedata.category(ch) != "Mn"
    )
    return "-".join(ascii_only.split())[:max_length].strip("-")
