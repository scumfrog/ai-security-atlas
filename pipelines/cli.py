"""Command line of the knowledge pipelines: `uv run python -m pipelines <command>`."""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

from pipelines.importers import atlas_catalog, snapshot, upstream
from pipelines.paths import Layout
from pipelines.reporting import export, markdown, schemas
from pipelines.store import Knowledge, write_text
from pipelines.validation import checks


def _import(layout: Layout, _: argparse.Namespace) -> int:
    knowledge = Knowledge(layout)
    result = upstream.run(knowledge)
    report = markdown.migration(result, Knowledge(layout))
    write_text(layout.reports / "migration-report.md", report)
    counts = result.counts()
    print(
        f"{len(result.rows)} references: {counts.get('imported', 0)} unique resources, "
        f"{counts.get('duplicate', 0)} duplicates, {counts.get('excluded', 0)} excluded."
    )
    print(
        f"{len(result.created)} records created, {len(result.updated)} updated, "
        f"{len(result.removed_upstream)} no longer upstream, {result.changed_files} files changed."
    )
    return 0


def _validate(layout: Layout, _: argparse.Namespace) -> int:
    try:
        knowledge = Knowledge(layout)
    except ValueError as error:
        print(f"Schema error: {error}", file=sys.stderr)
        return 1
    problems = checks.validate(knowledge)
    for problem in problems:
        print(f"error: {problem}", file=sys.stderr)
    if problems:
        print(f"{len(problems)} problems found.", file=sys.stderr)
        return 1
    print(
        f"Valid: {len(knowledge.resources)} resources, {len(knowledge.threats)} threats, "
        f"{len(knowledge.controls)} controls, {len(knowledge.incidents)} incidents."
    )
    return 0


def _export(layout: Layout, args: argparse.Namespace) -> int:
    if _validate(layout, args):
        return 1
    files = export.run(Knowledge(layout), layout.exports)
    print(f"{len(files)} exports written to {layout.exports.relative_to(layout.root)}.")
    return 0


def _schemas(layout: Layout, args: argparse.Namespace) -> int:
    changed = schemas.run(layout.schemas, check=args.check)
    if args.check and changed:
        print(f"Out of date: {', '.join(changed)}. Run `make schemas`.", file=sys.stderr)
        return 1
    print(f"{len(changed)} schemas updated.")
    return 0


def _snapshot(layout: Layout, _: argparse.Namespace) -> int:
    knowledge = Knowledge(layout)
    revision = snapshot.fetch(layout.root, knowledge.upstream)
    config = snapshot.update_snapshot(knowledge, revision, date.today())
    print(f"Snapshot pinned at {config.revision}. Run `make import` next.")
    return 0


def _sync(layout: Layout, _: argparse.Namespace) -> int:
    knowledge = Knowledge(layout)
    latest = snapshot.fetch(layout.root, knowledge.upstream)
    report = snapshot.compare(knowledge, latest, snapshot.readme_at(layout.root, latest))
    path = layout.reports / "upstream-sync.md"
    write_text(path, markdown.sync(report))
    print(
        f"{len(report.added)} new, {len(report.modified)} modified, {len(report.removed)} removed. "
        f"See {path.relative_to(layout.root)}."
    )
    return 0


def _catalog_atlas(layout: Layout, args: argparse.Namespace) -> int:
    requirements, cases = atlas_catalog.run(
        Knowledge(layout), args.release, args.revision, date.fromisoformat(args.retrieved)
    )
    print(f"{requirements} ATLAS objects and {cases} case studies written.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m pipelines", description=__doc__)
    parser.add_argument("--root", type=Path, default=Layout().root, help=argparse.SUPPRESS)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("import", help="import the pinned upstream snapshot").set_defaults(
        run=_import
    )
    commands.add_parser("validate", help="validate every knowledge record").set_defaults(
        run=_validate
    )
    commands.add_parser("export", help="write the machine-readable exports").set_defaults(
        run=_export
    )
    schema = commands.add_parser("schemas", help="generate the JSON Schemas")
    schema.add_argument("--check", action="store_true", help="fail when they are out of date")
    schema.set_defaults(run=_schemas)
    commands.add_parser("snapshot", help="pin the latest upstream revision").set_defaults(
        run=_snapshot
    )
    commands.add_parser("sync", help="report upstream changes without applying them").set_defaults(
        run=_sync
    )
    catalog = commands.add_parser("catalog-atlas", help="rebuild the MITRE ATLAS catalog")
    catalog.add_argument("release", type=Path, help="official ATLAS v6 YAML file")
    catalog.add_argument("--revision", required=True, help="commit of the official release")
    catalog.add_argument("--retrieved", required=True, help="download date, YYYY-MM-DD")
    catalog.set_defaults(run=_catalog_atlas)
    args = parser.parse_args(argv)
    return int(args.run(Layout(args.root), args))
