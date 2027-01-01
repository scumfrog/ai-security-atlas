"""The gate must hold whatever a model answers."""

import json

import pytest

from pipelines import models as m
from pipelines.enrichment.gate import MAX_ANSWER_BYTES, RejectedAnswer, build_request, propose
from pipelines.enrichment.interfaces import EnrichmentRequest
from pipelines.store import Knowledge


class FakeProvider:
    name = "fake"
    model = "test"

    def __init__(self, answer: str) -> None:
        self.answer = answer

    def complete(self, request: EnrichmentRequest) -> str:
        return self.answer


def _answer(record: str, **changes: object) -> str:
    base = {
        "record_id": record,
        "primary_category": "llm-security",
        "topics": ["llm-security/prompt-injection"],
        "relationships": [{"type": "describes", "target": "threat:prompt-injection"}],
        "rationale": "The title names the attack.",
    }
    return json.dumps(base | changes)


def test_a_valid_answer_waits_for_review(knowledge: Knowledge) -> None:
    resource = knowledge.resources[0]
    pending = propose(FakeProvider(_answer(resource.id)), resource, knowledge)
    (group,) = pending.relationships
    assert group.review_status is m.ReviewStatus.PENDING_REVIEW
    assert group.provenance.origin is m.Origin.AI_GENERATED
    assert "fake/test" in group.provenance.statement


@pytest.mark.parametrize(
    "changes",
    [
        {"record_id": "another-record"},
        {"primary_category": "invented-domain"},
        {"topics": ["llm-security/invented"]},
        {"relationships": [{"type": "describes", "target": "threat:invented"}]},
        {"relationships": [{"type": "mitigated-by", "target": "control:egress-control"}]},
        {"review_status": "verified"},
        {"rationale": "x" * MAX_ANSWER_BYTES},
    ],
)
def test_bad_proposals_are_rejected(knowledge: Knowledge, changes: dict[str, object]) -> None:
    resource = knowledge.resources[0]
    with pytest.raises(RejectedAnswer):
        propose(FakeProvider(_answer(resource.id, **changes)), resource, knowledge)


@pytest.mark.parametrize("answer", ["", "Sure! Here it is: {}", "[]", "null"])
def test_free_text_is_rejected(knowledge: Knowledge, answer: str) -> None:
    with pytest.raises(RejectedAnswer):
        propose(FakeProvider(answer), knowledge.resources[0], knowledge)


def test_requests_leave_out_editorial_text(knowledge: Knowledge) -> None:
    resource = next(r for r in knowledge.resources if r.notes)
    sent = build_request(resource, knowledge).model_dump_json()
    assert all(note not in sent for note in resource.notes)
    assert all(e.note not in sent for e in resource.review_history if e.note)
