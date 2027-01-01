"""Extension points for enrichment.

URL normalization, duplicate detection and rule-based classification already exist in
`pipelines.normalization` and `pipelines.classification`. These protocols cover what may come
later. An implementation returns data; only the importer and people write to `knowledge/`.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date
from typing import Annotated, Literal, Protocol

from pydantic import Field

from pipelines import models as m


class EnrichmentRequest(m.Strict):
    """Everything a model provider receives: public text and the identifiers it may use."""

    record_id: m.Slug
    instructions: str
    untrusted_text: str
    allowed_domains: list[str]
    allowed_topics: list[str]
    allowed_targets: list[str]


class ProposedEdge(m.Strict):
    type: m.RelationType
    target: m.EntityRef


class Proposal(m.Strict):
    """The only answer accepted from a provider."""

    record_id: m.Slug
    primary_category: m.Slug | None = None
    secondary_categories: Annotated[list[m.Slug], Field(default_factory=list, max_length=5)]
    topics: Annotated[list[m.TopicId], Field(default_factory=list, max_length=10)]
    relationships: Annotated[list[ProposedEdge], Field(default_factory=list, max_length=20)]
    rationale: Annotated[m.Text, Field(max_length=1000)]


class Provider(Protocol):
    """A language model, local or remote.

    It gets one request and returns text. It has no tools, credentials or file access.
    """

    name: str
    model: str

    def complete(self, request: EnrichmentRequest) -> str: ...


class Metadata(m.Strict):
    title: m.Title | None = None
    authors: Annotated[list[m.Text], Field(default_factory=list)]
    publication_date: m.PartialDate | None = None


class MetadataExtractor(Protocol):
    def extract(self, resource: m.Resource) -> Metadata: ...


class SourceVerifier(Protocol):
    """Checks that a resource belongs to the source it names."""

    def verify(self, resource: m.Resource, source: m.Source) -> bool: ...


class RelationshipGenerator(Protocol):
    """Proposes edges, framework mappings included."""

    def propose(self, resource: m.Resource) -> Sequence[m.RelationshipGroup]: ...


class LinkStatus(m.Strict):
    url: m.SafeUrl
    state: Literal["reachable", "moved", "missing", "blocked", "unreachable"]
    checked: date
    detail: m.Text | None = None


class LinkChecker(Protocol):
    """Needs every network protection listed in docs/security/threat-model.md."""

    def check(self, url: str) -> LinkStatus: ...


class FreshnessAssessor(Protocol):
    """Says why a record needs another look. Age alone is not a reason."""

    def reasons(self, resource: m.Resource, today: date) -> Sequence[str]: ...
