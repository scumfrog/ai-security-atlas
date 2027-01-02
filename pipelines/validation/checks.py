"""Referential integrity. Shape and types are already guaranteed by the models."""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Iterable

from pipelines import models as m
from pipelines.normalization import urls
from pipelines.store import Knowledge

# Machine-written content cannot claim a human review. When a person approves it, they change
# the origin to `editorial` and say so in the statement.
MACHINE_ORIGINS = {m.Origin.AI_GENERATED, m.Origin.RULE_DERIVED}
REVIEWED = {m.ReviewStatus.REVIEWED, m.ReviewStatus.VERIFIED}


def entity_index(knowledge: Knowledge) -> set[str]:
    """Every reference a relationship may point to."""
    index: set[str] = set()
    for kind, items in (
        ("resource", knowledge.resources),
        ("threat", knowledge.threats),
        ("control", knowledge.controls),
        ("component", knowledge.components),
        ("pattern", knowledge.patterns),
        ("framework", knowledge.frameworks),
        ("incident", knowledge.incidents),
        ("vulnerability", knowledge.vulnerabilities),
        ("source", knowledge.sources),
        ("domain", knowledge.taxonomy.domains),
    ):
        index.update(f"{kind}:{item.id}" for item in items)
    for framework in knowledge.frameworks:
        index.update(f"requirement:{framework.id}/{r.id}" for r in framework.requirements)
    index.update(f"topic:{topic}" for topic in topic_ids(knowledge.taxonomy))
    return index


def topic_ids(taxonomy: m.Taxonomy) -> set[str]:
    return {f"{d.id}/{t.id}" for d in taxonomy.domains for t in d.topics}


def _duplicates(kind: str, ids: Iterable[str]) -> list[str]:
    return [f"{kind}: duplicate identifier '{i}'" for i, n in Counter(ids).items() if n > 1]


def _unknown(owner: str, what: str, values: Iterable[str], known: set[str]) -> list[str]:
    return [f"{owner}: unknown {what} '{value}'" for value in values if value not in known]


def _taxonomy(knowledge: Knowledge) -> list[str]:
    domains = knowledge.taxonomy.domains
    ids = {d.id for d in domains}
    problems = _duplicates("taxonomy", (d.id for d in domains))
    problems += _duplicates("taxonomy number", (str(d.number) for d in domains))
    for domain in domains:
        problems += _duplicates(f"taxonomy {domain.id}", (t.id for t in domain.topics))
        problems += _unknown(f"taxonomy {domain.id}", "related domain", domain.related, ids)
    topics = topic_ids(knowledge.taxonomy)
    threats = {t.id for t in knowledge.threats}
    rules = [*knowledge.rules.headings, *knowledge.rules.keywords]
    problems += _duplicates("classification rule", (rule.id for rule in rules))
    for rule in rules:
        problems += _unknown(f"rule {rule.id}", "topic", rule.topics, topics)
        problems += _unknown(f"rule {rule.id}", "threat", rule.threats, threats)
    return problems


def _resources(knowledge: Knowledge) -> list[str]:
    problems = _duplicates("resource", (r.id for r in knowledge.resources))
    domains = {d.id for d in knowledge.taxonomy.domains}
    topics = topic_ids(knowledge.taxonomy)
    sources = {s.id for s in knowledge.sources}
    owners: dict[str, str] = {}
    for path, record in knowledge.resource_files:
        owner = f"resource {record.id}"
        if path.stem != record.id:
            problems.append(f"{owner}: stored in {path.name}")
        key = urls.identity_key(record.url)
        if key in owners:
            problems.append(f"{owner}: same URL as {owners[key]}")
        owners[key] = record.id
        categories = [c for c in (record.primary_category, *record.secondary_categories) if c]
        problems += _unknown(owner, "domain", categories, domains)
        problems += _unknown(owner, "topic", record.topics, topics)
        problems += [
            f"{owner}: topic '{t}' is outside the domains of the record"
            for t in record.topics
            if t.split("/", 1)[0] not in categories
        ]
        problems += _unknown(owner, "source", [record.source], sources)
        actions = {event.action for event in record.review_history}
        if record.review_status in REVIEWED and not actions & {"reviewed", "verified"}:
            problems.append(f"{owner}: {record.review_status.value} without a review event")
    return problems


def _curated(knowledge: Knowledge) -> list[str]:
    problems: list[str] = []
    domains = {d.id for d in knowledge.taxonomy.domains}
    topics = topic_ids(knowledge.taxonomy)
    threats = {t.id for t in knowledge.threats}
    controls = {c.id for c in knowledge.controls}
    components = {c.id for c in knowledge.components}
    for kind, items in (
        ("threat", knowledge.threats),
        ("control", knowledge.controls),
        ("component", knowledge.components),
        ("pattern", knowledge.patterns),
        ("incident", knowledge.incidents),
        ("vulnerability", knowledge.vulnerabilities),
    ):
        problems += _duplicates(kind, (item.id for item in items))
        for item in items:
            owner = f"{kind} {item.id}"
            problems += _unknown(owner, "domain", getattr(item, "domains", []), domains)
            problems += _unknown(owner, "topic", getattr(item, "topics", []), topics)
            problems += _human_review(owner, item.review_status, item.provenance)
    for pattern in knowledge.patterns:
        owner = f"pattern {pattern.id}"
        for item in pattern.considerations:
            provenance = item.provenance or pattern.provenance
            problems += _human_review(f"{owner}, '{item.text}'", item.review_status, provenance)
        problems += _unknown(owner, "component", pattern.components, components)
        problems += _unknown(owner, "threat", pattern.threats, threats)
        problems += _unknown(owner, "control", pattern.controls, controls)
        for boundary in pattern.trust_boundaries:
            problems += _unknown(
                f"{owner}, boundary '{boundary.name}'",
                "component of this pattern",
                boundary.between,
                set(pattern.components),
            )
    return problems


def _human_review(owner: str, status: m.ReviewStatus, provenance: m.Provenance) -> list[str]:
    if provenance.origin in MACHINE_ORIGINS and status in REVIEWED:
        return [f"{owner}: {provenance.origin.value} content cannot be '{status.value}'"]
    return []


def _sources(knowledge: Knowledge) -> list[str]:
    problems = _duplicates("source", (s.id for s in knowledge.sources))
    return problems + _duplicates("source host", (h for s in knowledge.sources for h in s.hosts))


def _frameworks(knowledge: Knowledge) -> list[str]:
    problems = _duplicates("framework", (f.id for f in knowledge.frameworks))
    domains = {d.id for d in knowledge.taxonomy.domains}
    for framework in knowledge.frameworks:
        owner = f"framework {framework.id}"
        known = {r.id for r in framework.requirements}
        problems += _duplicates(owner, (r.id for r in framework.requirements))
        problems += _unknown(owner, "domain", framework.domains, domains)
        if (framework.coverage == "reference-only") == bool(known):
            problems.append(f"{owner}: coverage does not match its requirements")
        for requirement in framework.requirements:
            links = [*requirement.groups, *requirement.mitigates]
            links += [requirement.parent] if requirement.parent else []
            problems += _unknown(f"{owner} {requirement.id}", "requirement", links, known)
    return problems


def _relationships(knowledge: Knowledge) -> list[str]:
    problems: list[str] = []
    index = entity_index(knowledge)
    for incident in knowledge.incidents:
        problems += _unknown(f"incident {incident.id}", "reference", incident.employs, index)
    for group in knowledge.relationships:
        owner = f"relationship {group.source} {group.type.value}"
        problems += _unknown(owner, "entity", [group.source, *group.targets], index)
        problems += _human_review(owner, group.review_status, group.provenance)
    return problems + _pattern_links(knowledge) + _whole_categories(knowledge)


def _whole_categories(knowledge: Knowledge) -> list[str]:
    """One control never does everything that a framework category asks for (ADR 017)."""
    categories = {
        f"requirement:{f.id}/{r.id}"
        for f in knowledge.frameworks
        for r in f.requirements
        if r.kind == "category"
    }
    return [
        f"relationship {g.source} implements: {target} is a whole category"
        for g in knowledge.relationships
        if g.type is m.RelationType.IMPLEMENTS
        for target in g.targets
        if target in categories
    ]


def _pattern_links(knowledge: Knowledge) -> list[str]:
    """A stored link of a pattern only records its review: the pattern must declare it too."""
    declared = {
        m.RelationType.COMPOSED_OF: {
            (p.id, f"component:{x}") for p in knowledge.patterns for x in p.components
        },
        m.RelationType.EXPOSED_TO: {
            (p.id, f"threat:{x}") for p in knowledge.patterns for x in p.threats
        },
        m.RelationType.REQUIRES: {
            (p.id, f"control:{x}") for p in knowledge.patterns for x in p.controls
        },
    }
    return [
        f"relationship {g.source} {g.type.value}: the pattern does not declare {target}"
        for g in knowledge.relationships
        if g.type in declared
        for target in g.targets
        if (g.source.removeprefix("pattern:"), target) not in declared[g.type]
    ]


def _manifest(knowledge: Knowledge) -> list[str]:
    path = knowledge.layout.manifest
    if not path.exists():
        return ["migration manifest is missing: run the importer"]
    data = json.loads(path.read_text("utf-8"))
    problems = []
    if data["upstream"]["revision"] != knowledge.upstream.revision:
        problems.append("migration manifest belongs to another upstream revision")
    known = {r.id for r in knowledge.resources}
    for row in data["references"]:
        owner = f"manifest reference {row['ordinal']}"
        if row["outcome"] in {"imported", "duplicate"}:
            problems += _unknown(owner, "record", [row["record"]], known)
        elif row["reason"] not in data["exclusion_reasons"]:
            problems.append(f"{owner}: no documented outcome")
    return problems


def validate(knowledge: Knowledge) -> list[str]:
    """Return every problem found, so one run shows everything that needs fixing."""
    return [
        problem
        for check in (
            _taxonomy,
            _sources,
            _resources,
            _curated,
            _frameworks,
            _relationships,
            _manifest,
        )
        for problem in check(knowledge)
    ]
