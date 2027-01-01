import pytest

from pipelines.models import check_url
from pipelines.normalization import urls


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("HTTPS://Example.ORG:443/Path?b=2&a=1", "https://example.org/Path?b=2&a=1"),
        ("https://example.org", "https://example.org/"),
        ("https://e.org/p?id=7&utm_source=x", "https://e.org/p?id=7"),
        ("https://e.org/p?ref=abc&s=35", "https://e.org/p?ref=abc&s=35"),
        ("https://arxiv.org/pdf/2306.05499v3.pdf", "https://arxiv.org/abs/2306.05499"),
        ("https://www.arxiv.org/abs/2412.03993", "https://arxiv.org/abs/2412.03993"),
        ("https://docs.google.com/d/1/edit#gid=14", "https://docs.google.com/d/1/edit#gid=14"),
    ],
)
def test_normalize(raw: str, expected: str) -> None:
    assert urls.normalize(raw) == expected
    assert urls.normalize(expected) == expected


@pytest.mark.parametrize(
    ("left", "right"),
    [
        ("https://github.com/Azure/PyRIT", "https://github.com/azure/pyrit/"),
        ("https://github.com/a/b.git", "https://github.com/a/b"),
        ("https://arxiv.org/abs/1602.02697", "https://arxiv.org/pdf/1602.02697v4"),
        ("https://dl.acm.org/doi/abs/10.1145/33.1", "https://doi.org/10.1145/33.1"),
        ("https://www.e.org/a/", "https://e.org/a"),
    ],
)
def test_same_resource(left: str, right: str) -> None:
    assert urls.identity_key(left) == urls.identity_key(right)
    assert urls.stable_id(left) == urls.stable_id(right)


@pytest.mark.parametrize(
    ("left", "right"),
    [
        ("https://e.org/a?id=1", "https://e.org/a?id=2"),
        ("https://github.com/a/b/tree/main/X", "https://github.com/a/b/tree/main/x"),
        ("https://github.com/a-b/c", "https://github.com/a/b-c"),
    ],
)
def test_different_resources(left: str, right: str) -> None:
    assert urls.stable_id(left) != urls.stable_id(right)


def test_publication_date_comes_only_from_the_publisher() -> None:
    assert urls.publication_date("https://arxiv.org/abs/2310.06474").value == "2023-10"
    assert urls.publication_date("https://eprint.iacr.org/2023/1526").value == "2023"
    assert urls.publication_date("https://e.org/blog/2024/06/26/post/").value == "2024-06-26"
    assert urls.publication_date("https://github.com/a/b") is None
    assert urls.publication_date("https://mdpi.com/1999-4893/15/5/155") is None


@pytest.mark.parametrize(
    "url",
    [
        "javascript:alert(1)",
        "data:text/html,x",
        "file:///etc/passwd",
        "//e.org/x",
        "https://user:pass@e.org/",
        "https://e.org/a b",
        "https://e.org/\x07",
    ],
)
def test_unsafe_urls_are_rejected(url: str) -> None:
    with pytest.raises(ValueError):
        check_url(url)
