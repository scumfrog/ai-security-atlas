from pathlib import Path

import pytest

from pipelines.importers.markdown_refs import Reference, extract
from pipelines.importers.upstream import exclusion

SAMPLE = Path(__file__).parent.parent / "fixtures" / "upstream-sample.md"


@pytest.fixture(scope="module")
def references() -> list[Reference]:
    return extract(SAMPLE.read_text("utf-8"))


def find(references: list[Reference], text: str) -> Reference:
    return next(r for r in references if r.text == text)


def test_every_reference_has_one_outcome(references: list[Reference]) -> None:
    reasons = [exclusion(r) for r in references]
    assert [r.ordinal for r in references] == list(range(1, len(references) + 1))
    assert reasons.count("table-of-contents") == 1
    assert reasons.count("star-badge") == 1
    assert reasons.count("maintainer-profile") == 1
    assert reasons.count("decorative-image") == 3
    assert reasons.count("tool-attribute") == 1
    assert reasons.count("background-reference") == 1


def test_headings_lose_emoji_and_keep_nesting(references: list[Reference]) -> None:
    assert find(references, "Tool").heading_path == ("Sample", "Abuse", "Extraction")


def test_markup_never_reaches_the_description(references: list[Reference]) -> None:
    description = find(references, "Tool").description
    assert description == "Finds stolen models alert(1)."


def test_table_cells_know_their_column(references: list[Reference]) -> None:
    assert find(references, "Kit").column == 0
    assert find(references, "PyTorch").column == 1


def test_badge_with_broken_syntax_is_still_a_badge() -> None:
    broken = "* [A](https://e.org/a): x. [![stars](https://b.net/a](https://e.org/a)"
    assert [r.kind for r in extract(broken)] == ["link", "badge-link"]
