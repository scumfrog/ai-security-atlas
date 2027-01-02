from pathlib import Path

import pytest
import yaml
from pydantic import ValidationError

from pipelines import models as m
from pipelines.normalization.text import clean_text, slugify, words
from pipelines.store import Knowledge, load_yaml, to_plain


def changed(knowledge: Knowledge, **updates: object) -> dict:
    record = next(r for r in knowledge.resources if r.publication_date)
    return {**to_plain(record), **updates}


@pytest.mark.parametrize(
    "updates",
    [
        {"url": "javascript:alert(1)"},
        {"title": ""},
        {"title": "safe\u202etxt.exe"},
        {"review_status": "approved"},
        {"review_status": "verified"},
        {"publication_date": "2024-13"},
        {"publication_date": None},
        {"primary_category": None},
        {"unexpected": True},
        {"tags": ["a", "a"]},
        {"review_history": []},
    ],
)
def test_invalid_records_are_rejected(knowledge: Knowledge, updates: dict) -> None:
    with pytest.raises(ValidationError):
        m.Resource.model_validate(changed(knowledge, **updates))


def test_import_provenance_is_mandatory(knowledge: Knowledge) -> None:
    data = changed(knowledge)
    data["provenance"] = {**data["provenance"], "upstream": None}
    with pytest.raises(ValidationError):
        m.Resource.model_validate(data)


def test_relationship_types_constrain_their_ends() -> None:
    base = {
        "review_status": "pending-review",
        "provenance": {"origin": "editorial", "statement": "x"},
    }
    m.RelationshipGroup(source="threat:a", type="mitigated-by", targets=["control:b"], **base)
    with pytest.raises(ValidationError, match="cannot link"):
        m.RelationshipGroup(source="control:b", type="mitigated-by", targets=["threat:a"], **base)


@pytest.mark.parametrize(
    "text",
    ["a: 1\na: 2\n", "a: &x [1]\nb: *x\n", "a: !!python/object/apply:os.getcwd []\n"],
)
def test_dangerous_yaml_is_rejected(tmp_path: Path, text: str) -> None:
    path = tmp_path / "x.yaml"
    path.write_text(text)
    with pytest.raises(yaml.YAMLError):
        load_yaml(path)


def test_text_helpers() -> None:
    assert clean_text("a\u200b  b\n\u202ec\x00") == "a b c"
    assert words("Prompt-Injection, (LLM)") == " prompt injection llm "
    assert slugify("Détección de IA!") == "deteccion-de-ia"


def test_a_normative_level_needs_a_source_and_a_scope() -> None:
    cited = {
        "origin": "ai-generated",
        "statement": "x",
        "sources": ["https://example.org/spec"],
    }
    m.Guidance.model_validate({"text": "x"})
    m.Guidance.model_validate(
        {"text": "x", "level": "must", "applies_to": "Servers", "provenance": cited}
    )
    for broken in (
        {"level": "must"},
        {"level": "should", "provenance": cited},
        {"level": "may", "applies_to": "Servers", "provenance": {**cited, "sources": []}},
    ):
        with pytest.raises(ValidationError):
            m.Guidance.model_validate({"text": "x", **broken})
