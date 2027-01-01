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
    assert stats["resources"] == len(knowledge.resources) == first["resources.json"]["count"]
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
