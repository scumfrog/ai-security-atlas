"""The real knowledge base is valid, and the validator catches what it must."""

from copy import copy

import pytest
from jsonschema import Draft202012Validator

from pipelines import models as m
from pipelines.paths import Layout
from pipelines.reporting import export, schemas
from pipelines.reporting.graph import compile_edges
from pipelines.store import Knowledge, load_yaml
from pipelines.validation import checks


def test_repository_is_valid(knowledge: Knowledge) -> None:
    assert checks.validate(knowledge) == []


def test_published_schemas_match_the_models_and_the_data() -> None:
    layout = Layout()
    assert schemas.run(layout.schemas, check=True) == []
    validator = Draft202012Validator(load_yaml(layout.schemas / "resource.schema.json"))
    for path in sorted((layout.knowledge / "resources").glob("*.yaml"))[::20]:
        validator.validate(load_yaml(path))


def test_taxonomy_has_the_fifteen_domains(knowledge: Knowledge) -> None:
    assert [d.number for d in knowledge.taxonomy.domains] == list(range(1, 16))


def broken(knowledge: Knowledge, **attributes: object) -> Knowledge:
    other = copy(knowledge)
    for name, value in attributes.items():
        setattr(other, name, value)
    return other


def test_duplicate_identifiers_fail(knowledge: Knowledge) -> None:
    twice = broken(knowledge, threats=[*knowledge.threats, knowledge.threats[0]])
    assert any("duplicate identifier" in p for p in checks.validate(twice))


def test_dangling_relationships_fail(knowledge: Knowledge) -> None:
    group = knowledge.relationships[0].model_copy(update={"targets": ["threat:missing"]})
    problems = checks.validate(broken(knowledge, relationships=[group]))
    assert any("unknown entity 'threat:missing'" in p for p in problems)


def test_unknown_taxonomy_identifiers_fail(knowledge: Knowledge) -> None:
    path, record = knowledge.resource_files[0]
    bad = record.model_copy(update={"topics": ["nowhere/nothing"]})
    problems = checks.validate(broken(knowledge, resource_files=[(path, bad)]))
    assert any("unknown topic" in p for p in problems)


@pytest.mark.parametrize("status", [m.ReviewStatus.REVIEWED, m.ReviewStatus.VERIFIED])
def test_machine_content_cannot_claim_a_review(
    knowledge: Knowledge, status: m.ReviewStatus
) -> None:
    threat = knowledge.threats[0].model_copy(update={"review_status": status})
    problems = checks.validate(broken(knowledge, threats=[threat, *knowledge.threats[1:]]))
    assert any("cannot be" in p for p in problems)


def test_exports_are_deterministic_and_consistent(knowledge: Knowledge) -> None:
    first, second = export.build(knowledge), export.build(knowledge)
    assert first == second
    stats = first["stats.json"]["items"][0]
    published = [r for r in knowledge.resources if r.review_status is not m.ReviewStatus.REJECTED]
    assert stats["resources"] == len(published) == first["resources.json"]["count"]
    primary = sum(d["primary"] for d in stats["by_domain"])
    assert primary + stats["unclassified_resources"] == stats["resources"]
    assert stats["verified_resources"] == 0


def test_graph_connects_research_to_requirements(knowledge: Knowledge) -> None:
    """The path the product promises: resource, threat, component, control, requirement."""
    edges = compile_edges(knowledge)
    links = {(e.type, e.source.split(":")[0], e.target.split(":")[0]) for e in edges}
    assert {
        ("describes", "resource", "threat"),
        ("affects", "threat", "component"),
        ("mitigated-by", "threat", "control"),
        ("maps-to", "threat", "requirement"),
        ("evaluates", "resource", "control"),
        ("demonstrates", "incident", "threat"),
    } <= links
    index = checks.entity_index(knowledge)
    assert all(e.source in index and e.target in index for e in edges)
    for edge in edges:
        if edge.review_status == "verified":
            assert edge.origin == "official-catalog"


def test_rejected_content_is_not_exported(knowledge: Knowledge) -> None:
    resource = next(
        e.source.split(":")[1] for e in compile_edges(knowledge) if e.type == "describes"
    )
    records = [
        r.model_copy(update={"review_status": m.ReviewStatus.REJECTED}) if r.id == resource else r
        for r in knowledge.resources
    ]
    exports = export.build(broken(knowledge, resources=records))
    assert resource not in str(exports)


def test_a_rejected_edge_overrules_the_derived_one(knowledge: Knowledge) -> None:
    derived = next(e for e in compile_edges(knowledge) if e.type == "demonstrates")
    group = m.RelationshipGroup(
        source=derived.source,
        type=m.RelationType.DEMONSTRATES,
        targets=[derived.target],
        review_status=m.ReviewStatus.REJECTED,
        provenance=m.Provenance(origin=m.Origin.AI_GENERATED, statement="Wrong."),
    )
    others = [
        g
        for g in knowledge.relationships
        if not (g.source == derived.source and g.type is m.RelationType.DEMONSTRATES)
    ]
    edges = compile_edges(broken(knowledge, relationships=[*others, group]))
    ends = {(e.source, e.type, e.target) for e in edges}
    assert (derived.source, derived.type, derived.target) not in ends


def test_every_export_carries_its_attribution(knowledge: Knowledge) -> None:
    """The files are public and the repository is not: each one must stand on its own."""
    for content in export.build(knowledge).values():
        attribution = content["attribution"]
        assert attribution["license_url"].startswith("https://creativecommons.org/licenses/by-sa/")
        assert "Escribano" in attribution["adapted_from"]["creators"]
        assert "MITRE" in attribution["third_party"][0]["notice"]


def test_only_direct_mappings_pass_a_case_on_to_a_threat(knowledge: Knowledge) -> None:
    """The cases of a broader technique are not evidence of the threat (ADR 014)."""
    incident = next(i for i in knowledge.incidents if i.employs)
    threat = f"threat:{knowledge.threats[0].id}"

    def demonstrated(kind: m.RelationType) -> bool:
        group = m.RelationshipGroup(
            source=threat,
            type=kind,
            targets=[incident.employs[0]],
            review_status=m.ReviewStatus.PENDING_REVIEW,
            provenance=m.Provenance(origin=m.Origin.AI_GENERATED, statement="Test."),
        )
        edges = compile_edges(broken(knowledge, relationships=[group]))
        ends = {(e.source, e.type, e.target) for e in edges}
        return (f"incident:{incident.id}", "demonstrates", threat) in ends

    assert demonstrated(m.RelationType.MAPS_TO)
    assert not demonstrated(m.RelationType.RELATED_TO)


def test_a_control_that_only_detects_is_not_counted_as_mitigation(knowledge: Knowledge) -> None:
    """ADR 016. An edge of each type to the same control would contradict itself."""
    edges = compile_edges(knowledge)
    detected = {(e.source, e.target) for e in edges if e.type == "detected-by"}
    acted = {(e.source, e.target) for e in edges if e.type in {"mitigated-by", "impact-limited-by"}}
    assert detected and not detected & acted
    telemetry = {e.type for e in edges if e.target == "control:runtime-telemetry"}
    assert "mitigated-by" not in telemetry


def test_a_control_cannot_implement_a_whole_category(knowledge: Knowledge) -> None:
    def problems(kind: m.RelationType) -> list[str]:
        group = m.RelationshipGroup(
            source="control:ai-bom",
            type=kind,
            targets=["requirement:nist-ai-rmf/GOVERN-6"],
            review_status=m.ReviewStatus.PENDING_REVIEW,
            provenance=m.Provenance(origin=m.Origin.AI_GENERATED, statement="Test."),
        )
        return checks.validate(broken(knowledge, relationships=[group]))

    assert any("whole category" in p for p in problems(m.RelationType.IMPLEMENTS))
    assert not any("whole category" in p for p in problems(m.RelationType.SUPPORTS))


def test_two_entities_have_one_strength_of_link(
    knowledge: Knowledge,
) -> None:
    seen: dict[tuple[str, str], str] = {}
    kinds = {"maps-to", "related-to", "mitigated-by", "impact-limited-by", "detected-by"}
    kinds |= {"implements", "partially-implements", "supports"}
    for edge in compile_edges(knowledge):
        pair = (edge.source, edge.target)
        if edge.type == "enables":
            pair = (edge.target, edge.source)
        elif edge.type not in kinds or not edge.source.startswith(("threat:", "control:")):
            continue
        assert pair not in seen, f"{pair}: {seen.get(pair)} and {edge.type}"
        seen[pair] = edge.type


def test_weaker_framework_links_are_exported_as_mappings(knowledge: Knowledge) -> None:
    items = export.build(knowledge)["framework-mappings.json"]["items"]
    assert {"maps-to", "related-to", "enables", "implements"} <= {e["type"] for e in items}


def test_a_reviewed_link_of_a_pattern_must_still_be_declared_by_it(knowledge: Knowledge) -> None:
    group = next(g for g in knowledge.relationships if g.type is m.RelationType.REQUIRES)
    pattern = group.source.removeprefix("pattern:")
    dropped = group.targets[0].removeprefix("control:")
    edge = next(
        e
        for e in compile_edges(knowledge)
        if (e.source, e.type, e.target) == (group.source, "requires", group.targets[0])
    )
    assert edge.review_status == "reviewed"
    patterns = [
        p.model_copy(update={"controls": [c for c in p.controls if c != dropped]})
        if p.id == pattern
        else p
        for p in knowledge.patterns
    ]
    problems = checks.validate(broken(knowledge, patterns=patterns))
    assert any("does not declare" in p for p in problems)


def test_a_reviewed_link_says_who_approved_it(knowledge: Knowledge) -> None:
    reviewed = [g for g in knowledge.relationships if g.review_status is m.ReviewStatus.REVIEWED]
    assert reviewed
    assert all("Reviewed and approved by " in g.provenance.statement for g in reviewed)


def test_guidance_is_exported_with_its_own_review(knowledge: Knowledge) -> None:
    patterns = export.build(knowledge)["patterns.json"]["items"]
    for pattern in patterns:
        assert pattern["considerations"] == [g["text"] for g in pattern["guidance"]]
        for item in pattern["guidance"]:
            assert item["provenance"]["statement"]
            if item["review_status"] == "reviewed":
                assert "Reviewed and approved by " in item["provenance"]["statement"]


def test_machine_written_guidance_cannot_be_reviewed(knowledge: Knowledge) -> None:
    pattern = knowledge.patterns[0]
    item = m.Guidance(text="x", review_status=m.ReviewStatus.REVIEWED)
    patterns = [
        pattern.model_copy(update={"considerations": [item]}),
        *knowledge.patterns[1:],
    ]
    problems = checks.validate(broken(knowledge, patterns=patterns))
    assert any("cannot be 'reviewed'" in p for p in problems)
