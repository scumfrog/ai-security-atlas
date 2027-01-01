"""The importer against the real snapshot: complete, deterministic and respectful of edits."""

import json
from collections import Counter
from datetime import date

import pytest

from pipelines import models as m
from pipelines.importers import snapshot, upstream
from pipelines.importers.markdown_refs import extract
from pipelines.paths import Layout
from pipelines.store import Knowledge, dump_yaml, load_yaml, to_plain, write_text
from pipelines.validation import checks


def tree(layout: Layout) -> dict[str, bytes]:
    files = [*layout.knowledge.rglob("*.yaml"), layout.manifest]
    return {str(p.relative_to(layout.root)): p.read_bytes() for p in files}


def test_first_import_then_reimport(workspace: Layout) -> None:
    first = upstream.run(Knowledge(workspace))
    assert len(first.created) == len(first.records) > 0
    before = tree(workspace)
    second = upstream.run(Knowledge(workspace))
    assert (second.created, second.updated, second.changed_files) == ([], [], 0)
    assert tree(workspace) == before
    assert checks.validate(Knowledge(workspace)) == []


def test_repository_is_up_to_date_with_its_snapshot(knowledge: Knowledge) -> None:
    result = upstream.plan(knowledge, *upstream.load_snapshot(knowledge))
    assert (result.created, result.updated, result.removed_upstream) == ([], [], [])
    expected = upstream.manifest(result, knowledge.upstream)
    assert json.loads(knowledge.layout.manifest.read_text("utf-8")) == expected


def test_every_upstream_reference_is_accounted_for(knowledge: Knowledge) -> None:
    markdown, _ = upstream.load_snapshot(knowledge)
    rows = json.loads(knowledge.layout.manifest.read_text("utf-8"))["references"]
    assert [(r["line"], r["url"]) for r in rows] == [(r.line, r.url) for r in extract(markdown)]
    ids = {r.id for r in knowledge.resources}
    for row in rows:
        if row["outcome"] == "excluded":
            assert row["reason"] in upstream.EXCLUSIONS
        else:
            assert row["record"] in ids


def test_migration_regression(knowledge: Knowledge) -> None:
    """Numbers of the pinned revision. Update them on purpose when the snapshot changes."""
    rows = json.loads(knowledge.layout.manifest.read_text("utf-8"))["references"]
    assert Counter(r["outcome"] for r in rows) == {
        "imported": 597,
        "duplicate": 16,
        "excluded": 666,
    }


@pytest.fixture
def small(workspace: Layout) -> Layout:
    """A workspace whose upstream document has three entries."""
    write_document(workspace, ["[One](https://e.org/1): First.", "[Two](https://e.org/2)"])
    upstream.run(Knowledge(workspace))
    return workspace


def write_document(layout: Layout, items: list[str]) -> None:
    import hashlib

    text = "# T\n\n## Misc\n\n" + "".join(f"* {item}\n" for item in items)
    write_text(layout.snapshot / "README.md", text)
    path = layout.knowledge / "upstream.yaml"
    config = load_yaml(path)
    config["readme_sha256"] = hashlib.sha256(text.encode()).hexdigest()
    write_text(path, dump_yaml({k: str(v) for k, v in config.items()}))


def record(layout: Layout, url: str) -> m.Resource:
    return next(r for r in Knowledge(layout).resources if r.url == url)


def save(layout: Layout, resource: m.Resource) -> None:
    path = layout.knowledge / "resources" / f"{resource.id}.yaml"
    write_text(path, dump_yaml(to_plain(resource)))


def test_editorial_work_survives_upstream_changes(small: Layout) -> None:
    one = record(small, "https://e.org/1")
    save(
        small,
        one.model_copy(
            update={
                "title": "Edited title",
                "primary_category": "llm-security",
                "classification": m.Classification(status="classified", method="manual"),
                "review_status": m.ReviewStatus.REVIEWED,
                "review_history": [
                    *one.review_history,
                    m.ReviewEvent(date=date(2027, 1, 2), actor="editor", action="reviewed"),
                ],
            }
        ),
    )
    write_document(small, ["[Uno](https://e.org/1): Second.", "[Deux jailbreak](https://e.org/2)"])
    upstream.run(Knowledge(small))
    edited, followed = record(small, "https://e.org/1"), record(small, "https://e.org/2")
    assert edited.title == "Edited title"
    assert edited.description == "Second."
    assert edited.primary_category == "llm-security"
    assert edited.review_status is m.ReviewStatus.REVIEWED
    assert edited.provenance.imported.title == "Uno"
    assert followed.title == "Deux jailbreak"
    assert followed.primary_category == "llm-security"


def test_removed_references_are_marked_not_deleted(small: Layout) -> None:
    write_document(small, ["[One](https://e.org/1): First."])
    result = upstream.run(Knowledge(small))
    gone = record(small, "https://e.org/2")
    assert result.removed_upstream == [gone.id]
    assert gone.provenance.upstream.present is False
    assert upstream.run(Knowledge(small)).changed_files == 0


def test_tampered_snapshot_is_refused(small: Layout) -> None:
    write_text(small.snapshot / "README.md", "# Something else\n")
    with pytest.raises(ValueError, match="readme_sha256"):
        upstream.run(Knowledge(small))


def test_sync_report_writes_nothing(small: Layout) -> None:
    before = tree(small)
    text = "# T\n\n## Misc\n\n* [One renamed](https://e.org/1): First.\n* [New](https://e.org/3)\n"
    report = snapshot.compare(Knowledge(small), "f" * 40, text)
    assert [r["url"] for r in report.added] == ["https://e.org/3"]
    assert [r["url"] for r in report.removed] == ["https://e.org/2"]
    assert [b["text"] for b, _ in report.modified] == ["One"]
    assert tree(small) == before
