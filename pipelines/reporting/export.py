"""Versioned, static JSON exports. The website and external consumers read only these."""

from __future__ import annotations

import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from pipelines import models as m
from pipelines.reporting.graph import Edge, compile_edges
from pipelines.store import Knowledge, to_plain, write_json

EXPORT_VERSION = "1.4"
FRAMEWORK_EDGES = {
    "maps-to",
    "related-to",
    "enables",
    "implements",
    "partially-implements",
    "supports",
    "documents",
}
RECENT_LIMIT = 50
SIMILAR_LIMIT = 6

LICENSES = {
    "knowledge": "CC-BY-SA-4.0, adapted from Offensive AI Compilation",
    "mitre-atlas": "Apache-2.0, copyright MITRE",
}
# Travels in every file, so that each one meets CC BY-SA 4.0 section 3 on its own.
ATTRIBUTION = {
    "license": "CC-BY-SA-4.0",
    "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
    "adapted_from": {
        "title": "Offensive AI Compilation",
        "creators": "José Ignacio Escribano, Miguel Hernández and contributors",
        "url": "https://github.com/jiep/offensive-ai-compilation",
    },
    "changes": (
        "Entries split into records, links normalized, duplicates merged, some titles and links "
        "corrected, everything reclassified; threats, controls, patterns and mappings added."
    ),
    "warranty": "Provided as is, without warranties of any kind; see the license.",
    "endorsement": "Not affiliated with or endorsed by the sources named here.",
    "third_party": [
        {
            "name": "MITRE ATLAS 2026.12",
            "notice": "Copyright 2021-2026 MITRE",
            "license": "Apache-2.0",
            "license_url": "https://www.apache.org/licenses/LICENSE-2.0",
            "url": "https://github.com/mitre-atlas/atlas-data",
            "changes": "Format changed; descriptions left out.",
        },
        {
            "name": (
                "OWASP Top 10 for LLM Applications 2025 and "
                "OWASP Top 10 for Agentic Applications 2026"
            ),
            "notice": "OWASP GenAI Security Project",
            "license": "CC-BY-SA-4.0",
            "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
            "url": "https://genai.owasp.org/",
            "changes": "Identifiers and titles only.",
        },
        {
            "name": "OWASP MCP Top 10 2025 (beta)",
            "notice": "OWASP Foundation. Not covered by the CC BY-SA license of this file.",
            "license": "CC-BY-NC-SA-4.0",
            "license_url": "https://creativecommons.org/licenses/by-nc-sa/4.0/",
            "url": "https://owasp.org/www-project-mcp-top-10/",
            "changes": "Identifiers and titles only.",
        },
        {
            "name": "CWE 4.22",
            "notice": "Copyright 2006-2027 The MITRE Corporation",
            "license": "CWE Terms of Use",
            "license_url": "https://cwe.mitre.org/about/termsofuse.html",
            "url": "https://cwe.mitre.org/",
            "changes": "Identifiers and titles only, for the entries in use.",
        },
    ],
}


def _similar(resources: list[m.Resource]) -> dict[str, list[str]]:
    """Resources that share topics and tags. A navigation aid, not a relationship."""
    by_feature: dict[str, list[str]] = defaultdict(list)
    features = {r.id: [*r.topics, *(f"tag:{t}" for t in r.tags)] for r in resources}
    for identifier, names in features.items():
        for name in names:
            by_feature[name].append(identifier)
    result = {}
    for identifier, names in features.items():
        scores: dict[str, float] = defaultdict(float)
        for name in names:
            # Rare features say more than common ones.
            for other in by_feature[name]:
                scores[other] += 1 / len(by_feature[name])
        scores.pop(identifier, None)
        ranked = sorted(scores, key=lambda other: (-scores[other], other))
        result[identifier] = ranked[:SIMILAR_LIMIT]
    return result


def _related(
    resource: m.Resource, edges: list[Edge], mapped: dict[str, set[str]]
) -> dict[str, Any]:
    related: dict[str, list[str]] = {"threat": [], "control": [], "pattern": [], "framework": []}
    for edge in edges:
        kind, _, identifier = edge.target.partition(":")
        if kind in related and identifier not in related[kind]:
            related[kind].append(identifier)
    frameworks = set(related["framework"])
    for threat in related["threat"]:
        frameworks |= mapped.get(threat, set())
    return {
        "related_threats": related["threat"],
        "related_controls": related["control"],
        "related_patterns": related["pattern"],
        # Documented directly, or reached through the mapping of a related threat.
        "frameworks": sorted(frameworks),
    }


def _resources(knowledge: Knowledge, edges: list[Edge]) -> list[dict[str, Any]]:
    records = [r for r in knowledge.resources if r.review_status is not m.ReviewStatus.REJECTED]
    sources = {s.id: s for s in knowledge.sources}
    audiences = {d.id: d.audience for d in knowledge.taxonomy.domains}
    by_source: dict[str, list[Edge]] = defaultdict(list)
    mapped: dict[str, set[str]] = defaultdict(set)
    for edge in edges:
        by_source[edge.source].append(edge)
        if edge.type == m.RelationType.MAPS_TO.value:
            framework = edge.target.partition(":")[2].partition("/")[0]
            mapped[edge.source.partition(":")[2]].add(framework)
    similar = _similar(records)
    items = []
    for record in sorted(records, key=lambda r: r.id):
        source = sources[record.source]
        items.append(
            {
                **to_plain(record),
                "audience": record.audience or audiences.get(record.primary_category or "", []),
                "source_name": source.name,
                "source_classification": source.source_type.value,
                **_related(record, by_source[f"resource:{record.id}"], mapped),
                "similar_resources": similar[record.id],
            }
        )
    return items


def _recent(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Newest first; records imported on the same day follow their date in the upstream list."""

    def key(item: dict[str, Any]) -> tuple[str, str, str]:
        upstream = item["provenance"]["upstream"] or {}
        return item["date_added"], upstream.get("first_listed") or "", item["id"]

    return sorted(items, key=key, reverse=True)[:RECENT_LIMIT]


def _updated(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    def last_event(item: dict[str, Any]) -> str:
        return max(event["date"] for event in item["review_history"])

    edited = [i for i in items if any(e["action"] != "imported" for e in i["review_history"])]
    return sorted(edited, key=lambda i: (last_event(i), i["id"]), reverse=True)[:RECENT_LIMIT]


def _brief(item: dict[str, Any]) -> dict[str, Any]:
    fields = (
        "id",
        "title",
        "url",
        "resource_type",
        "primary_category",
        "publication_date",
        "date_added",
        "review_status",
        "lifecycle_status",
    )
    return {name: item[name] for name in fields}


def _pattern(pattern: m.Pattern) -> dict[str, Any]:
    """`considerations` stays a list of texts, as in version 1.0. `guidance` has the detail."""
    plain = to_plain(pattern)
    guidance = [
        {**g, "provenance": g["provenance"] or plain["provenance"]} for g in plain["considerations"]
    ]
    return {**plain, "considerations": [g["text"] for g in guidance], "guidance": guidance}


def _stats(knowledge: Knowledge, resources: list[dict[str, Any]], edges: list[Edge]) -> dict:
    primary = Counter(r["primary_category"] for r in resources)
    secondary = Counter(d for r in resources for d in r["secondary_categories"])
    status = Counter(r["review_status"] for r in resources)
    used_sources = {r["source"] for r in resources}
    return {
        "resources": len(resources),
        "domains": len(knowledge.taxonomy.domains),
        "topics": sum(len(d.topics) for d in knowledge.taxonomy.domains),
        "sources": len(used_sources),
        "verified_resources": status[m.ReviewStatus.VERIFIED.value],
        "awaiting_verification": sum(n for s, n in status.items() if s != "verified"),
        "unclassified_resources": primary[None],
        "threats": len(knowledge.threats),
        "controls": len(knowledge.controls),
        "patterns": len(knowledge.patterns),
        "incidents": len(knowledge.incidents),
        "frameworks": len(knowledge.frameworks),
        "relationships": len(edges),
        "verified_relationships": sum(e.review_status == "verified" for e in edges),
        "by_domain": [
            {"id": d.id, "primary": primary[d.id], "secondary": secondary[d.id]}
            for d in knowledge.taxonomy.domains
        ],
        "by_review_status": dict(sorted(status.items())),
        "by_resource_type": dict(Counter(r["resource_type"] for r in resources).most_common()),
        "by_evidence": dict(Counter(r["evidence"] for r in resources).most_common()),
        "by_publication_year": dict(
            sorted(
                Counter(
                    r["publication_date"][:4] for r in resources if r["publication_date"]
                ).items()
            )
        ),
    }


def build(knowledge: Knowledge) -> dict[str, dict[str, Any]]:
    """Every export by file name, deterministic for the same knowledge."""
    edges = compile_edges(knowledge)
    resources = _resources(knowledge, edges)
    plain = {
        "resources": resources,
        "taxonomy": [to_plain(d) for d in knowledge.taxonomy.domains],
        "threats": [to_plain(t) for t in knowledge.threats],
        "controls": [to_plain(c) for c in knowledge.controls],
        "components": [to_plain(c) for c in knowledge.components],
        "patterns": [_pattern(p) for p in knowledge.patterns],
        "frameworks": [to_plain(f) for f in knowledge.frameworks],
        "incidents": [to_plain(i) for i in knowledge.incidents],
        "vulnerabilities": [to_plain(v) for v in knowledge.vulnerabilities],
        "sources": [to_plain(s) for s in sorted(knowledge.sources, key=lambda s: s.id)],
        "relationships": [e.to_dict() for e in edges],
        "framework-mappings": [e.to_dict() for e in edges if e.type in FRAMEWORK_EDGES],
        "recently-added": [_brief(i) for i in _recent(resources)],
        "recently-updated": [_brief(i) for i in _updated(resources)],
        "stats": [_stats(knowledge, resources, edges)],
    }
    revision = hashlib.sha256(
        json.dumps(plain, ensure_ascii=False, sort_keys=True).encode("utf-8")
    ).hexdigest()[:16]
    envelope = {
        "export_version": EXPORT_VERSION,
        "schema_version": m.SCHEMA_VERSION,
        "taxonomy_version": knowledge.taxonomy.version,
        "knowledge_revision": revision,
        "upstream_revision": knowledge.upstream.revision,
        "licenses": LICENSES,
        "attribution": ATTRIBUTION,
    }
    return {
        f"{name}.json": {"export": name, **envelope, "count": len(items), "items": items}
        for name, items in plain.items()
    }


def run(knowledge: Knowledge, directory: Path) -> list[str]:
    """Write the exports and an index with the hash of each file."""
    exports = build(knowledge)
    files = []
    for name, content in exports.items():
        write_json(directory / name, content)
        digest = hashlib.sha256((directory / name).read_bytes()).hexdigest()
        files.append({"file": name, "count": content["count"], "sha256": digest})
    first = next(iter(exports.values()))
    header = {k: v for k, v in first.items() if k not in {"export", "count", "items"}}
    write_json(directory / "index.json", {"export": "index", **header, "files": files})
    return list(exports)
