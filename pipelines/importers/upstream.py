"""Turn the pinned upstream snapshot into knowledge records.

The result depends only on the snapshot, the rules and the existing records, so running it
again changes nothing. Local editorial work wins over upstream:

* title and description follow upstream only while they still equal the last imported value;
* classification is recomputed only while its method is `deterministic-rules`;
* review status, history, notes and every other field are never touched after creation;
* a reference that disappears upstream is marked, never deleted.
"""

from __future__ import annotations

import hashlib
import json
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date
from typing import Any
from urllib.parse import urlsplit

from pipelines import models as m
from pipelines.classification.rules import Classifier, Outcome, resource_type
from pipelines.importers.markdown_refs import Reference, extract
from pipelines.normalization import urls
from pipelines.normalization.text import clean_text, slugify, words
from pipelines.store import Knowledge, dump_yaml, to_plain, write_json, write_models, write_text

MANIFEST_VERSION = "1.0"
RECORD_LICENSE = "CC-BY-SA-4.0"
STATEMENT = (
    "Title, description and headings imported from Offensive AI Compilation (CC BY-SA 4.0); "
    "normalized and classified by deterministic rules."
)
RELATION_STATEMENT = "Proposed by classification rule {rule}; not reviewed by a person."

# Every reason an extracted reference may not become a record.
EXCLUSIONS = {
    "table-of-contents": "Internal anchor of the upstream table of contents.",
    "decorative-image": "Image or badge with no knowledge content of its own.",
    "star-badge": "Link that wraps a GitHub stars badge; repeats the link of its own entry.",
    "maintainer-profile": "Upstream maintainer profile; credited in THIRD_PARTY_NOTICES.md.",
    "upstream-license": "License of the upstream document; recorded in THIRD_PARTY_NOTICES.md.",
    "background-reference": "Encyclopedia link that explains a term inside a sentence.",
    "tool-attribute": "Table cell that describes a tool (algorithm or framework), not an entry.",
    "invalid-url": "The URL does not pass the safety checks of the schema.",
}


@dataclass
class Row:
    """Migration outcome of one upstream reference."""

    reference: Reference
    outcome: str  # imported | duplicate | excluded
    record: str | None = None
    reason: str | None = None


@dataclass
class TitleConflict:
    record: str
    url: str
    titles: list[str]


@dataclass
class ImportResult:
    rows: list[Row] = field(default_factory=list)
    records: list[m.Resource] = field(default_factory=list)
    sources: list[m.Source] = field(default_factory=list)
    relationships: list[m.RelationshipGroup] = field(default_factory=list)
    conflicts: list[TitleConflict] = field(default_factory=list)
    created: list[str] = field(default_factory=list)
    updated: list[str] = field(default_factory=list)
    removed_upstream: list[str] = field(default_factory=list)
    changed_files: int = 0

    def counts(self) -> dict[str, int]:
        return dict(Counter(row.outcome for row in self.rows))


def resolve_url(reference: Reference, config: m.UpstreamConfig) -> str:
    """Repository files are linked relative to the upstream repository."""
    if urlsplit(reference.url).scheme or reference.url.startswith(("#", "//")):
        return reference.url
    return f"{config.repository}/blob/{config.branch}/{reference.url.lstrip('/')}"


def exclusion(reference: Reference) -> str | None:
    """Reason this reference is not a knowledge resource, or None."""
    if reference.kind == "image":
        return "decorative-image"
    if reference.container == "html":
        return "maintainer-profile"
    if "License" in reference.heading_path[1:2]:
        return "upstream-license"
    if reference.kind == "badge-link":
        return "star-badge"
    if reference.url.startswith("#"):
        return "table-of-contents"
    if reference.container == "table-row" and reference.column != 0:
        return "tool-attribute"
    if "wikipedia.org" in reference.url and not reference.leads:
        return "background-reference"
    return None


def _best_title(references: list[Reference]) -> Reference:
    """Prefer the entry with a description, then a full title over an abbreviation."""
    return min(
        references,
        key=lambda r: (not r.leads, r.description is None, len(r.text.split()) < 3, r.ordinal),
    )


def _conflicting_titles(references: list[Reference]) -> list[str]:
    """Titles under one URL that look like different works rather than an alias."""
    full: dict[str, str] = {}
    for reference in references:
        significant = [word for word in words(reference.text).split() if len(word) > 2]
        if reference.leads and (len(significant) >= 3 or reference.description):
            full.setdefault(words(reference.text), reference.text)
    return list(full.values()) if len(full) > 1 else []


def _title(reference: Reference) -> str:
    title = reference.text.replace(":es:", "").replace(":fr:", "").strip(" :")
    return clean_text(title) or reference.url


class SourceIndex:
    def __init__(self, sources: list[m.Source]) -> None:
        self.sources = list(sources)
        self.by_host = {host: source for source in sources for host in source.hosts}

    def for_url(self, url: str) -> m.Source:
        host = (urlsplit(url).hostname or "").removeprefix("www.")
        if host not in self.by_host:
            source = m.Source(
                id=slugify(host), name=host, hosts=[host], source_type=m.SourceType.UNCLASSIFIED
            )
            self.sources.append(source)
            self.by_host[host] = source
        return self.by_host[host]


def _new_record(
    references: list[Reference],
    resolved: list[str],
    config: m.UpstreamConfig,
    sources: SourceIndex,
    first_listed: dict[str, str],
) -> dict[str, Any]:
    """Values the importer would write for these references, ignoring any existing record."""
    best = _best_title(references)
    url = urls.normalize(resolved[references.index(best)])
    title, description = _title(best), best.description
    source = sources.for_url(url)
    dated = urls.publication_date(url)
    originals = [urls.normalize(u) if not urls.arxiv_id(u) else u for u in resolved]
    listed = sorted(first_listed[r.url] for r in references if r.url in first_listed)
    return {
        "id": urls.stable_id(url),
        "url": url,
        "alternative_urls": [u for u in dict.fromkeys(originals) if u != url],
        "title": title,
        "description": description,
        "source": source,
        "publication_date": dated.value if dated else None,
        "publication_date_basis": dated.basis if dated else None,
        "upstream": m.UpstreamProvenance(
            repository=config.repository,
            first_imported_revision=config.revision,
            first_listed=date.fromisoformat(listed[0]) if listed else None,
            placements=[
                m.UpstreamPlacement(
                    heading_path=[h for h in r.heading_path[1:] if h],
                    anchor_text=r.text or r.url,
                    original_url=r.url,
                    role="primary" if r.leads else "contextual",
                )
                for r in references
            ],
        ),
    }


def _classified(outcome: Outcome) -> dict[str, Any]:
    return {
        "primary_category": outcome.primary,
        "secondary_categories": outcome.secondary,
        "topics": outcome.topics,
        "tags": outcome.tags,
        "classification": m.Classification(
            status="classified" if outcome.primary else "unclassified",
            method="deterministic-rules",
            rules=outcome.rules,
        ),
    }


def _effective_text(fresh: dict[str, Any], current: m.Resource | None) -> tuple[str, str | None]:
    """Text to classify: local edits where they exist, otherwise what upstream says now."""
    title, description = fresh["title"], fresh["description"]
    base = current.provenance.imported if current else None
    if current and base:
        title = current.title if current.title != base.title else title
        description = (
            current.description if current.description != base.description else description
        )
    return title, description


def _merge(
    fresh: dict[str, Any], existing: m.Resource | None, outcome: Outcome, config: m.UpstreamConfig
) -> m.Resource:
    source: m.Source = fresh["source"]
    imported = m.ImportedValues(title=fresh["title"], description=fresh["description"])
    if existing is None:
        kind = resource_type(fresh["title"], fresh["description"], source, fresh["url"], outcome)
        return m.Resource(
            id=fresh["id"],
            title=fresh["title"],
            url=fresh["url"],
            alternative_urls=fresh["alternative_urls"],
            description=fresh["description"],
            resource_type=kind,
            source=source.id,
            organization=None,
            publication_date=fresh["publication_date"],
            publication_date_basis=fresh["publication_date_basis"],
            date_added=config.imported_on,
            review_status=m.ReviewStatus.IMPORTED,
            evidence=source.default_evidence,
            technical_maturity=(
                m.Maturity.RESEARCH if kind is m.ResourceType.RESEARCH_PAPER else m.Maturity.UNKNOWN
            ),
            license=m.LicenseInfo(record=RECORD_LICENSE),
            provenance=m.ResourceProvenance(
                origin=m.Origin.UPSTREAM_IMPORT,
                statement=STATEMENT,
                upstream=fresh["upstream"],
                imported=imported,
            ),
            review_history=[
                m.ReviewEvent(
                    date=config.imported_on,
                    actor="upstream-importer",
                    action="imported",
                    note=f"Revision {config.revision[:12]} of Offensive AI Compilation.",
                )
            ],
            **_classified(outcome),
        )

    if existing.provenance.upstream is None:
        # Added here independently and later listed upstream: keep the local record as it is.
        return existing
    updates: dict[str, Any] = {}
    base = existing.provenance.imported
    for name in ("title", "description"):
        if base is not None and getattr(existing, name) == getattr(base, name):
            updates[name] = fresh[name]
    if existing.classification.method == "deterministic-rules":
        updates.update(_classified(outcome))
    upstream = fresh["upstream"].model_copy(
        update={
            "first_imported_revision": existing.provenance.upstream.first_imported_revision,
            "first_listed": existing.provenance.upstream.first_listed
            or fresh["upstream"].first_listed,
        }
    )
    alternatives = dict.fromkeys([*existing.alternative_urls, *fresh["alternative_urls"]])
    updates["alternative_urls"] = [u for u in alternatives if u != existing.url]
    updates["provenance"] = existing.provenance.model_copy(
        update={"upstream": upstream, "imported": imported}
    )
    return m.Resource.model_validate(existing.model_copy(update=updates).model_dump())


def plan(knowledge: Knowledge, markdown: str, first_listed: dict[str, str]) -> ImportResult:
    """Compute the import without writing anything."""
    config = knowledge.upstream
    result = ImportResult()
    sources = SourceIndex(knowledge.sources)
    classifier = Classifier(knowledge.rules, knowledge.taxonomy)
    existing = {record.id: record for record in knowledge.resources}
    threat_ids = {threat.id for threat in knowledge.threats}

    groups: dict[str, list[tuple[Reference, str]]] = defaultdict(list)
    for reference in extract(markdown):
        reason = exclusion(reference)
        resolved = resolve_url(reference, config)
        if reason is None:
            try:
                m.check_url(urls.normalize(resolved))
            except ValueError:
                reason = "invalid-url"
        if reason:
            result.rows.append(Row(reference, "excluded", reason=reason))
            continue
        key = urls.identity_key(resolved)
        groups[key].append((reference, resolved))
        result.rows.append(
            Row(
                reference,
                "imported" if len(groups[key]) == 1 else "duplicate",
                record=urls.stable_id(resolved),
            )
        )

    for items in groups.values():
        references = [reference for reference, _ in items]
        fresh = _new_record(references, [u for _, u in items], config, sources, first_listed)
        current = existing.get(fresh["id"])
        title, description = _effective_text(fresh, current)
        outcome = classifier.classify(title, description, [r.heading_path for r in references])
        record = _merge(fresh, current, outcome, config)
        result.records.append(record)
        if current is None:
            result.created.append(record.id)
        elif to_plain(current) != to_plain(record):
            result.updated.append(record.id)
        if titles := _conflicting_titles(references):
            result.conflicts.append(TitleConflict(record.id, record.url, titles))
        if record.resource_type not in {m.ResourceType.SECURITY_TOOL, m.ResourceType.SOFTWARE}:
            by_rule: dict[str, list[str]] = defaultdict(list)
            for threat, rule in outcome.threats.items():
                if threat in threat_ids:
                    by_rule[rule].append(f"threat:{threat}")
            result.relationships.extend(
                m.RelationshipGroup(
                    source=f"resource:{record.id}",
                    type=m.RelationType.DESCRIBES,
                    targets=targets,
                    review_status=m.ReviewStatus.PENDING_REVIEW,
                    provenance=m.Provenance(
                        origin=m.Origin.RULE_DERIVED,
                        statement=RELATION_STATEMENT.format(rule=rule),
                    ),
                )
                for rule, targets in by_rule.items()
            )

    seen = {record.id for record in result.records}
    for record in knowledge.resources:
        if record.id in seen or record.provenance.upstream is None:
            continue
        if record.provenance.upstream.present:
            upstream = record.provenance.upstream.model_copy(update={"present": False})
            provenance = record.provenance.model_copy(update={"upstream": upstream})
            result.records.append(record.model_copy(update={"provenance": provenance}))
            result.removed_upstream.append(record.id)
    result.sources = sources.sources
    result.relationships.sort(key=lambda g: (g.source, g.targets))
    return result


def manifest(result: ImportResult, config: m.UpstreamConfig) -> dict[str, Any]:
    """One entry per upstream reference: the record it became, or why it did not."""
    return {
        "manifest_version": MANIFEST_VERSION,
        "upstream": to_plain(config),
        "exclusion_reasons": EXCLUSIONS,
        "summary": {
            "references": len(result.rows),
            **{k: result.counts().get(k, 0) for k in ("imported", "duplicate", "excluded")},
        },
        "references": [
            {
                "ordinal": row.reference.ordinal,
                "line": row.reference.line,
                "kind": row.reference.kind,
                "url": row.reference.url,
                "text": row.reference.text,
                "heading_path": [h for h in row.reference.heading_path[1:] if h],
                "outcome": row.outcome,
                "record": row.record,
                "reason": row.reason,
            }
            for row in result.rows
        ],
    }


def load_snapshot(knowledge: Knowledge) -> tuple[str, dict[str, str]]:
    """Read the vendored README after checking it against the pinned hash."""
    snapshot = knowledge.layout.snapshot
    raw = (snapshot / "README.md").read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != knowledge.upstream.readme_sha256:
        raise ValueError(
            "upstream snapshot does not match readme_sha256 in knowledge/upstream.yaml"
        )
    listed_path = snapshot / "first-listed.json"
    listed = json.loads(listed_path.read_text("utf-8")) if listed_path.exists() else {}
    return raw.decode("utf-8"), listed


def run(knowledge: Knowledge) -> ImportResult:
    """Import the snapshot and write records, sources, relationships and the manifest."""
    markdown, first_listed = load_snapshot(knowledge)
    result = plan(knowledge, markdown, first_listed)
    base = knowledge.layout.knowledge
    changed = [
        write_text(base / "resources" / f"{record.id}.yaml", dump_yaml(to_plain(record)))
        for record in result.records
    ]
    known = {source.id for source in knowledge.sources}
    discovered = [source for source in result.sources if source.id not in known]
    if discovered:
        path = base / "sources" / "discovered.yaml"
        previous = [s for s in knowledge.sources if s.source_type is m.SourceType.UNCLASSIFIED]
        merged = sorted([*previous, *discovered], key=lambda s: s.id)
        changed.append(write_models(path, merged))
    changed.append(
        write_models(
            base / "relationships" / "rule-derived.yaml",
            result.relationships,
            "# Generated by the importer. To review an edge, copy it to curated.yaml.\n",
        )
    )
    changed.append(write_json(knowledge.layout.manifest, manifest(result, knowledge.upstream)))
    result.changed_files = sum(changed)
    return result
