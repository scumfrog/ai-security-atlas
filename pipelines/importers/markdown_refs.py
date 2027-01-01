"""Extract every reference from a Markdown document using its syntax tree.

Nothing is fetched. Every link, image and raw HTML reference yields one `Reference`, so the
migration can account for all of them.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from html.parser import HTMLParser
from typing import Literal

from markdown_it import MarkdownIt
from markdown_it.token import Token

from pipelines.normalization.text import clean_text, strip_symbols

Container = Literal["list-item", "table-row", "paragraph", "html"]
Kind = Literal["link", "badge-link", "image"]


@dataclass(frozen=True)
class Reference:
    ordinal: int
    line: int
    kind: Kind
    url: str
    text: str
    description: str | None
    heading_path: tuple[str, ...]
    container: Container
    # 0-based position among the text links of its item or row.
    position: int
    # Whether the link is the first content of its item, as in "* [Name](url): text".
    leads: bool
    column: int | None = None


@dataclass
class _Inline:
    """Links and images found in one inline run, with the plain text around them."""

    links: list[tuple[str, str, int, int]] = field(default_factory=list)  # url, text, start, end
    badges: list[tuple[str, str]] = field(default_factory=list)
    images: list[tuple[str, str]] = field(default_factory=list)
    text: str = ""


def _scan_inline(tokens: Sequence[Token]) -> _Inline:
    found = _Inline()
    parts: list[str] = []
    link: tuple[str, int, bool] | None = None  # url, start offset, contains image

    def length() -> int:
        return sum(len(part) for part in parts)

    for token in tokens:
        if token.type == "link_open":
            link = (str(token.attrGet("href") or ""), length(), False)
        elif token.type == "link_close" and link:
            url, start, has_image = link
            text = "".join(parts)[start:]
            # Upstream has badges with a line break inside the image URL; the parser then sees
            # the image syntax as the text of the link.
            if (has_image and not text.strip()) or text.lstrip().startswith("!["):
                found.badges.append((url, ""))
            else:
                found.links.append((url, text, start, length()))
            link = None
        elif token.type == "image":
            found.images.append((str(token.attrGet("src") or ""), token.content))
            if link:
                link = (link[0], link[1], True)
        elif token.type in {"text", "code_inline"}:
            parts.append(token.content)
        elif token.type in {"softbreak", "hardbreak"}:
            parts.append(" ")
        # html_inline is dropped: markup from the source never reaches a record.
    found.text = "".join(parts)
    return found


class _HtmlReferences(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.found: list[tuple[Kind, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        if tag == "a" and values.get("href"):
            self.found.append(("link", str(values["href"])))
        elif tag == "img" and values.get("src"):
            self.found.append(("image", str(values["src"])))


def _description(scan: _Inline, index: int, container: Container) -> str | None:
    """Text that follows a leading link, up to the end of the item."""
    if container != "list-item" or index != 0:
        return None
    tail = clean_text(scan.text[scan.links[0][3] :]).lstrip(" :.-–—").strip()
    return tail or None


def extract(markdown: str) -> list[Reference]:
    """Return every reference in document order."""
    tokens = MarkdownIt("commonmark").enable("table").parse(markdown)
    references: list[Reference] = []
    headings: list[tuple[int, str]] = []
    in_heading = False
    list_depth = 0
    table_column: int | None = None
    row_position = 0

    def add(line: int, kind: Kind, url: str, text: str, container: Container, **extra) -> None:  # type: ignore[no-untyped-def]
        references.append(
            Reference(
                ordinal=len(references) + 1,
                line=line,
                kind=kind,
                url=url,
                text=clean_text(text),
                description=extra.get("description"),
                heading_path=tuple(title for _, title in headings),
                container=container,
                position=extra.get("position", 0),
                leads=extra.get("leads", False),
                column=table_column,
            )
        )

    line = 1
    for token in tokens:
        if token.map:
            line = token.map[0] + 1
        match token.type:
            case "heading_open":
                level = int(token.tag[1])
                while headings and headings[-1][0] >= level:
                    headings.pop()
                headings.append((level, ""))
                in_heading = True
            case "heading_close":
                in_heading = False
            case "list_item_open":
                list_depth += 1
            case "list_item_close":
                list_depth -= 1
            case "tr_open":
                table_column, row_position = -1, 0
            case "td_open" | "th_open":
                table_column = (table_column if table_column is not None else -1) + 1
            case "tr_close":
                table_column = None
            case "html_block":
                parser = _HtmlReferences()
                parser.feed(token.content)
                for kind, url in parser.found:
                    add(line, kind, url, "", "html")
            case "inline":
                scan = _scan_inline(token.children or [])
                if in_heading:
                    headings[-1] = (headings[-1][0], strip_symbols(clean_text(scan.text)))
                container: Container = (
                    "table-row"
                    if table_column is not None
                    else "list-item"
                    if list_depth
                    else "paragraph"
                )
                for index, (url, text, start, _end) in enumerate(scan.links):
                    add(
                        line,
                        "link",
                        url,
                        text,
                        container,
                        description=_description(scan, index, container)
                        if not scan.text[:start].strip()
                        else None,
                        position=row_position + index if table_column is not None else index,
                        leads=not scan.text[:start].strip(),
                    )
                if table_column is not None:
                    row_position += len(scan.links)
                for url, text in scan.badges:
                    add(line, "badge-link", url, text, container)
                for url, text in scan.images:
                    add(line, "image", url, text, container)
    return references
