"""URL normalization, identity keys and stable identifiers.

`normalize` decides which link a record shows. `identity_key` decides which links are the
same resource. Neither removes query parameters except a short list of tracking ones.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from pipelines.normalization.text import slugify

TRACKING_PARAMETERS = frozenset(
    {
        "fbclid",
        "gclid",
        "mc_cid",
        "mc_eid",
        "igshid",
        "utm_source",
        "utm_medium",
        "utm_campaign",
        "utm_term",
        "utm_content",
        "utm_id",
    }
)

_ARXIV_ID = re.compile(r"(\d{2})(\d{2})\.(\d{4,5})(?:v\d+)?", re.ASCII)
_IACR_PATH = re.compile(r"/(\d{4})/(\d{1,5})(?:\.pdf)?/?", re.ASCII)
_DATE_PATH = re.compile(r"/((?:19|20)\d{2})/(\d{2})(?:/(\d{2}))?/", re.ASCII)
_DOI_HOSTS = {
    "doi.org",
    "dx.doi.org",
    "dl.acm.org",
    "link.springer.com",
    "ietresearch.onlinelibrary.wiley.com",
}


def normalize(url: str) -> str:
    """Lowercase scheme and host, drop default ports and tracking parameters, unify arXiv."""
    parts = urlsplit(url.strip())
    scheme = parts.scheme.lower()
    host = (parts.hostname or "").lower()
    port = parts.port
    if port and (scheme, port) not in {("http", 80), ("https", 443)}:
        host = f"{host}:{port}"
    query = parts.query
    if query:
        pairs = parse_qsl(query, keep_blank_values=True)
        kept = [(k, v) for k, v in pairs if k.lower() not in TRACKING_PARAMETERS]
        if len(kept) != len(pairs):
            query = urlencode(kept)
    normalized = urlunsplit((scheme, host, parts.path or "/", query, parts.fragment))
    arxiv = arxiv_id(normalized)
    return f"https://arxiv.org/abs/{arxiv}" if arxiv else normalized


def arxiv_id(url: str) -> str | None:
    """Versionless arXiv identifier, or None."""
    parts = urlsplit(url)
    if (parts.hostname or "").removeprefix("www.") != "arxiv.org":
        return None
    kind, _, rest = parts.path.lstrip("/").partition("/")
    if kind not in {"abs", "pdf", "html"}:
        return None
    match = _ARXIV_ID.fullmatch(rest.rstrip("/").removesuffix(".pdf"))
    return f"{match[1]}{match[2]}.{match[3]}" if match else None


def doi(url: str) -> str | None:
    """DOI for resolvers and publisher pages whose path contains it."""
    parts = urlsplit(url)
    if (parts.hostname or "").removeprefix("www.") not in _DOI_HOSTS:
        return None
    index = parts.path.find("/10.")
    if index < 0:
        return None
    return parts.path[index + 1 :].rstrip("/").removesuffix(".pdf").lower()


def identity_key(url: str) -> str:
    """Key that is equal for two links to the same resource."""
    normalized = normalize(url)
    if arxiv := arxiv_id(normalized):
        return f"arxiv:{arxiv}"
    if found := doi(normalized):
        return f"doi:{found}"
    parts = urlsplit(normalized)
    host = parts.netloc.removeprefix("www.")
    path = parts.path.rstrip("/")
    if host == "github.com":
        # Owner and repository names are case-insensitive; deeper paths are not.
        segments = path.strip("/").split("/")
        head = [segment.lower() for segment in segments[:2]]
        if len(head) == 2:
            head[1] = head[1].removesuffix(".git")
        path = "/" + "/".join(head + segments[2:])
    query = f"?{parts.query}" if parts.query else ""
    fragment = f"#{parts.fragment}" if parts.fragment else ""
    return f"url:{host}{path}{query}{fragment}"


def stable_id(url: str) -> str:
    """Readable identifier that depends only on the identity of the URL.

    arXiv papers use their number. Everything else ends in a hash of the identity key, so two
    different resources never share an id even when their readable parts coincide.
    """
    key = identity_key(url)
    kind, _, value = key.partition(":")
    if kind == "arxiv":
        return f"arxiv-{value.replace('.', '-')}"
    digest = hashlib.sha256(key.encode()).hexdigest()[:8]
    if kind == "url" and value.startswith("github.com/"):
        kind, value = "github", value.removeprefix("github.com/")
    elif kind == "url":
        kind, value = "web", value.partition("/")[0]
    return f"{kind}-{slugify(value, 60)}-{digest}"


@dataclass(frozen=True)
class DatedUrl:
    value: str
    basis: str


def publication_date(url: str) -> DatedUrl | None:
    """Publication date encoded by the publisher in the identifier or path, never guessed."""
    if arxiv := arxiv_id(url):
        return DatedUrl(f"20{arxiv[:2]}-{arxiv[2:4]}", "arxiv-identifier")
    parts = urlsplit(url)
    if parts.hostname == "eprint.iacr.org" and (match := _IACR_PATH.fullmatch(parts.path)):
        return DatedUrl(match[1], "iacr-identifier")
    match = _DATE_PATH.search(parts.path if parts.path.endswith("/") else parts.path + "/")
    if match and 1 <= int(match[2]) <= 12 and (match[3] is None or 1 <= int(match[3]) <= 31):
        return DatedUrl("-".join(filter(None, match.groups())), "url-path")
    return None
