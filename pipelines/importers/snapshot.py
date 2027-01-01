"""Vendor the upstream document at a pinned revision and look for upstream changes.

Git is used only to read: `fetch` updates the remote-tracking ref and `show`/`log` print
objects. The working branch never changes and nothing is ever pushed upstream.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

from pipelines import models as m
from pipelines.importers import upstream
from pipelines.importers.markdown_refs import extract
from pipelines.store import Knowledge, dump_yaml, to_plain, write_json, write_text

REMOTE = "upstream"
HEADER = (
    "# Pinned upstream revision. `make snapshot` updates it; "
    "the importer reads time only from here.\n"
)


def _git(root: Path, *args: str) -> str:
    command = ["git", "-C", str(root), *args]
    done = subprocess.run(  # noqa: S603 - fixed executable, arguments built here, no shell
        command, check=True, capture_output=True, timeout=120
    )
    return done.stdout.decode("utf-8")


def fetch(root: Path, config: m.UpstreamConfig) -> str:
    """Fetch the upstream branch and return its commit."""
    ref = f"refs/remotes/{REMOTE}/{config.branch}"
    _git(
        root,
        "fetch",
        "--no-tags",
        "--quiet",
        f"{config.repository}.git",
        f"+refs/heads/{config.branch}:{ref}",
    )
    return _git(root, "rev-parse", "--verify", f"{ref}^{{commit}}").strip()


def readme_at(root: Path, revision: str) -> str:
    return _git(root, "show", f"{revision}:README.md")


def first_listed(root: Path, revision: str) -> dict[str, str]:
    """Date of the first upstream commit that contained each link now in the document."""
    pending = {r.url for r in extract(readme_at(root, revision)) if r.kind == "link"}
    found: dict[str, str] = {}
    log = _git(root, "log", "--reverse", "--format=%H %cs", revision, "--", "README.md")
    for line in log.splitlines():
        commit, day = line.split()
        text = readme_at(root, commit)
        for url in [url for url in pending if f"({url})" in text or f'"{url}"' in text]:
            found[url] = day
            pending.discard(url)
    return dict(sorted(found.items()))


def update_snapshot(knowledge: Knowledge, revision: str, today: date) -> m.UpstreamConfig:
    """Vendor README and license at `revision` and pin it in knowledge/upstream.yaml."""
    root, target = knowledge.layout.root, knowledge.layout.snapshot
    readme = readme_at(root, revision)
    write_text(target / "README.md", readme)
    write_text(target / "LICENSE.txt", _git(root, "show", f"{revision}:LICENSE.txt"))
    write_json(target / "first-listed.json", first_listed(root, revision))
    previous = knowledge.upstream
    config = previous.model_copy(
        update={
            "revision": revision,
            "revision_date": date.fromisoformat(
                _git(root, "log", "-1", "--format=%cs", revision).strip()
            ),
            "imported_on": previous.imported_on if previous.revision == revision else today,
            "readme_sha256": hashlib.sha256(readme.encode("utf-8")).hexdigest(),
        }
    )
    path = knowledge.layout.knowledge / "upstream.yaml"
    write_text(path, HEADER + dump_yaml(to_plain(config)))
    return config


# ------------------------------------------------------------------------------- sync


@dataclass
class SyncReport:
    pinned: str
    latest: str
    added: list[dict[str, Any]]
    removed: list[dict[str, Any]]
    modified: list[tuple[dict[str, Any], dict[str, Any]]]
    created_records: list[str]
    updated_records: list[str]


def _entry(row: dict[str, Any]) -> tuple[str, str, tuple[str, ...]]:
    return row["url"], row["text"], tuple(row["heading_path"])


def compare(knowledge: Knowledge, latest: str, markdown: str) -> SyncReport:
    """Compare the migration manifest with a newer upstream document, writing nothing."""
    old = json.loads(knowledge.layout.manifest.read_text("utf-8"))["references"]
    config = knowledge.upstream.model_copy(update={"revision": latest})
    proposal = upstream.plan(knowledge, markdown, {})
    new = upstream.manifest(proposal, config)["references"]
    old_keys, new_keys = {_entry(r) for r in old}, {_entry(r) for r in new}
    added = [r for r in new if _entry(r) not in old_keys]
    removed = [r for r in old if _entry(r) not in new_keys]
    # Same URL on both sides means the entry was renamed or moved to another heading.
    modified = []
    for before in list(removed):
        after = next((r for r in added if r["url"] == before["url"]), None)
        if after:
            modified.append((before, after))
            removed.remove(before)
            added.remove(after)
    return SyncReport(
        pinned=knowledge.upstream.revision,
        latest=latest,
        added=added,
        removed=removed,
        modified=modified,
        created_records=proposal.created,
        updated_records=proposal.updated,
    )
