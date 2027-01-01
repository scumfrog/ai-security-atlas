"""Compile every typed relationship into one list of edges."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import asdict, dataclass
from typing import Any

from pipelines import models as m
from pipelines.store import Knowledge


@dataclass(frozen=True)
class Edge:
    source: str
    type: str
    target: str
    review_status: str
    origin: str
    statement: str
    sources: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {**asdict(self), "sources": list(self.sources)}


def _stored(groups: list[m.RelationshipGroup]) -> Iterator[Edge]:
    for group in groups:
        for target in group.targets:
            yield Edge(
                group.source,
                group.type.value,
                target,
                group.review_status.value,
                group.provenance.origin.value,
                group.provenance.statement,
                tuple(group.provenance.sources),
            )


def _patterns(patterns: list[m.Pattern]) -> Iterator[Edge]:
    for pattern in patterns:
        for relation, kind, targets in (
            (m.RelationType.COMPOSED_OF, "component", pattern.components),
            (m.RelationType.EXPOSED_TO, "threat", pattern.threats),
            (m.RelationType.REQUIRES, "control", pattern.controls),
        ):
            for target in targets:
                yield Edge(
                    f"pattern:{pattern.id}",
                    relation.value,
                    f"{kind}:{target}",
                    pattern.review_status.value,
                    pattern.provenance.origin.value,
                    "Declared in the architecture pattern.",
                )


def _official(knowledge: Knowledge) -> Iterator[Edge]:
    for framework in knowledge.frameworks:
        for requirement in framework.requirements:
            for target in requirement.mitigates:
                yield Edge(
                    f"requirement:{framework.id}/{target}",
                    m.RelationType.MITIGATED_BY.value,
                    f"requirement:{framework.id}/{requirement.id}",
                    m.ReviewStatus.VERIFIED.value,
                    m.Origin.OFFICIAL_CATALOG.value,
                    f"Published by {framework.publisher} in {framework.name} {framework.version}.",
                    (framework.catalog_source.url,),
                )
    for incident in knowledge.incidents:
        for target in incident.employs:
            yield Edge(
                f"incident:{incident.id}",
                m.RelationType.EMPLOYS.value,
                target,
                incident.review_status.value,
                incident.provenance.origin.value,
                incident.provenance.statement,
                (incident.url,),
            )


def _demonstrated(knowledge: Knowledge, stored: list[Edge]) -> Iterator[Edge]:
    """Incident -> threat, when the incident employs a technique the threat is mapped to."""
    parents = {
        f"requirement:{f.id}/{r.id}": f"requirement:{f.id}/{r.parent}"
        for f in knowledge.frameworks
        for r in f.requirements
        if r.parent
    }
    threats: dict[str, list[str]] = {}
    for edge in stored:
        if edge.type == m.RelationType.MAPS_TO.value:
            threats.setdefault(edge.target, []).append(edge.source)
    for incident in knowledge.incidents:
        via: dict[str, list[str]] = {}
        for technique in incident.employs:
            for candidate in (technique, parents.get(technique)):
                for threat in threats.get(candidate or "", []):
                    via.setdefault(threat, []).append(technique.rsplit("/", 1)[1])
        for threat, techniques in sorted(via.items()):
            listed = ", ".join(dict.fromkeys(techniques))
            yield Edge(
                f"incident:{incident.id}",
                m.RelationType.DEMONSTRATES.value,
                threat,
                m.ReviewStatus.PENDING_REVIEW.value,
                m.Origin.RULE_DERIVED.value,
                f"Derived: the case employs {listed}, which this threat is mapped to.",
                (incident.url,),
            )


def compile_edges(knowledge: Knowledge) -> list[Edge]:
    """All edges, sorted. A curated edge replaces a rule-derived one with the same ends.

    A rejected edge, or an edge of a rejected resource, is left out. That is how an editor
    overrules the derivation without changing the rule.
    """
    hidden = {
        f"resource:{r.id}"
        for r in knowledge.resources
        if r.review_status is m.ReviewStatus.REJECTED
    }
    stored = list(_stored(knowledge.relationships))
    edges: dict[tuple[str, str, str], Edge] = {}
    for edge in [
        *stored,
        *_patterns(knowledge.patterns),
        *_official(knowledge),
        *_demonstrated(knowledge, stored),
    ]:
        key = (edge.source, edge.type, edge.target)
        current = edges.get(key)
        if current is None or current.origin == m.Origin.RULE_DERIVED.value:
            edges[key] = edge
    return [
        edges[key]
        for key in sorted(edges)
        if edges[key].review_status != m.ReviewStatus.REJECTED.value
        and not hidden & {edges[key].source, edges[key].target}
    ]
