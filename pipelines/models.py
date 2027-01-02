"""Knowledge model: the single definition every record is validated against.

JSON Schemas in `schemas/` are generated from these classes (`atlas schemas`).
"""

from __future__ import annotations

import re
from datetime import date
from enum import StrEnum
from typing import Annotated, Literal
from urllib.parse import urlsplit

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, model_validator

SCHEMA_VERSION = "1.0"

# --------------------------------------------------------------------------- scalars


def check_url(value: str) -> str:
    """Allow only absolute http(s) URLs without credentials, whitespace or control characters."""
    if any(ch.isspace() or ord(ch) < 0x20 or ord(ch) == 0x7F for ch in value):
        raise ValueError("URL contains whitespace or control characters")
    parts = urlsplit(value)
    if parts.scheme not in {"http", "https"}:
        raise ValueError(f"URL scheme not allowed: {parts.scheme or '(none)'}")
    if not parts.hostname:
        raise ValueError("URL has no host")
    if parts.username or parts.password:
        raise ValueError("URL must not carry credentials")
    return value


# Bidirectional overrides and zero-width characters can disguise text. U+200D is allowed
# because emoji sequences in imported titles use it legitimately.
_FORBIDDEN_CHARS = frozenset("\u200b\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069\ufeff")


def _check_text(value: str) -> str:
    for ch in value:
        if ch in _FORBIDDEN_CHARS or (ord(ch) < 0x20 and ch != "\n") or ord(ch) == 0x7F:
            raise ValueError(f"text contains forbidden character U+{ord(ch):04X}")
    return value


_PARTIAL_DATE = re.compile(r"(\d{4})(?:-(\d{2})(?:-(\d{2}))?)?", re.ASCII)


def _check_partial_date(value: str) -> str:
    match = _PARTIAL_DATE.fullmatch(value)
    if not match:
        raise ValueError("expected YYYY, YYYY-MM or YYYY-MM-DD")
    year, month, day = match.groups()
    date(int(year), int(month or 1), int(day or 1))
    return value


SafeUrl = Annotated[str, Field(max_length=2048), AfterValidator(check_url)]
Text = Annotated[str, Field(min_length=1, max_length=4000), AfterValidator(_check_text)]
Title = Annotated[str, Field(min_length=1, max_length=400), AfterValidator(_check_text)]
PartialDate = Annotated[str, AfterValidator(_check_partial_date)]
Slug = Annotated[str, Field(pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$", max_length=120)]
TopicId = Annotated[str, Field(pattern=r"^[a-z0-9-]+/[a-z0-9-]+$", max_length=160)]
EntityRef = Annotated[str, Field(pattern=r"^[a-z]+:[A-Za-z0-9][A-Za-z0-9./:_-]*$", max_length=200)]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, validate_default=True)


# ----------------------------------------------------------------------------- enums


class ResourceType(StrEnum):
    RESEARCH_PAPER = "research-paper"
    SECURITY_TOOL = "security-tool"
    SOFTWARE = "software"
    MODEL = "model"
    DATASET = "dataset"
    BENCHMARK = "benchmark"
    FRAMEWORK = "framework"
    GUIDANCE = "guidance"
    ADVISORY = "advisory"
    ARTICLE = "article"
    BOOK = "book"
    COURSE = "course"
    CURATED_LIST = "curated-list"
    PRESENTATION = "presentation"
    VIDEO = "video"
    REFERENCE = "reference"


class ReviewStatus(StrEnum):
    IMPORTED = "imported"
    PENDING_REVIEW = "pending-review"
    REVIEWED = "reviewed"
    VERIFIED = "verified"
    NEEDS_UPDATE = "needs-update"
    REJECTED = "rejected"


class LifecycleStatus(StrEnum):
    ACTIVE = "active"
    HISTORICAL = "historical"
    SUPERSEDED = "superseded"
    DEPRECATED = "deprecated"
    UNAVAILABLE = "unavailable"


class Evidence(StrEnum):
    ORIGINAL_RESEARCH = "original-research"
    PEER_REVIEWED = "peer-reviewed"
    PREPRINT = "preprint"
    OFFICIAL_DOCUMENTATION = "official-documentation"
    VENDOR_RESEARCH = "vendor-research"
    COMMUNITY_RESEARCH = "community-research"
    OPINION = "opinion"
    SECURITY_ADVISORY = "security-advisory"
    INDEPENDENTLY_VERIFIED = "independently-verified"
    DOCUMENTED_INCIDENT = "documented-incident"
    UNVERIFIED = "unverified"
    NOT_ASSESSED = "not-assessed"


class Confidence(StrEnum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    UNASSESSED = "unassessed"


class Maturity(StrEnum):
    RESEARCH = "research"
    EXPERIMENTAL = "experimental"
    PRODUCTION = "production"
    UNKNOWN = "unknown"


class SourceType(StrEnum):
    ACADEMIC = "academic"
    PREPRINT_SERVER = "preprint-server"
    STANDARDS_BODY = "standards-body"
    GOVERNMENT = "government"
    VENDOR = "vendor"
    COMMUNITY = "community"
    CODE_HOSTING = "code-hosting"
    MEDIA = "media"
    REFERENCE = "reference"
    UNCLASSIFIED = "unclassified"


class Origin(StrEnum):
    UPSTREAM_IMPORT = "upstream-import"
    OFFICIAL_CATALOG = "official-catalog"
    AI_GENERATED = "ai-generated"
    RULE_DERIVED = "rule-derived"
    EDITORIAL = "editorial"


DateBasis = Literal["arxiv-identifier", "iacr-identifier", "url-path", "manual"]

Audience = Literal[
    "security-architect",
    "security-engineer",
    "appsec-engineer",
    "red-team",
    "researcher",
    "devsecops",
    "threat-intelligence",
    "governance",
]

# ------------------------------------------------------------------------- provenance


class ReviewEvent(Strict):
    date: date
    actor: Text
    action: Literal["imported", "created", "updated", "reviewed", "verified", "rejected"]
    note: Text | None = None


class Provenance(Strict):
    """Where a curated record or relationship comes from."""

    origin: Origin
    statement: Text
    sources: list[SafeUrl] = []


class UpstreamPlacement(Strict):
    """One appearance of the resource in the upstream document."""

    heading_path: list[Text]
    anchor_text: Title
    original_url: Annotated[str, Field(max_length=2048)]
    role: Literal["primary", "contextual"]


class UpstreamProvenance(Strict):
    repository: SafeUrl
    first_imported_revision: Annotated[str, Field(pattern=r"^[0-9a-f]{40}$")]
    first_listed: date | None = None
    present: bool = True
    placements: Annotated[list[UpstreamPlacement], Field(min_length=1)]


class ImportedValues(Strict):
    """Last values written by the importer; the base of the three-way merge on re-import."""

    title: Title
    description: Text | None = None


class ResourceProvenance(Strict):
    origin: Origin
    statement: Text
    upstream: UpstreamProvenance | None = None
    imported: ImportedValues | None = None

    @model_validator(mode="after")
    def _upstream_import_is_traceable(self) -> ResourceProvenance:
        if self.origin is Origin.UPSTREAM_IMPORT and not (self.upstream and self.imported):
            raise ValueError("upstream-import provenance requires 'upstream' and 'imported'")
        return self


# --------------------------------------------------------------------------- entities


class Classification(Strict):
    status: Literal["classified", "unclassified"]
    method: Literal["deterministic-rules", "manual", "ai-proposed"]
    rules: list[Slug] = []


class LicenseInfo(Strict):
    record: Text
    resource: Text | None = None


class Resource(Strict):
    schema_version: Literal["1.0"] = SCHEMA_VERSION
    id: Slug
    title: Title
    url: SafeUrl
    alternative_urls: list[SafeUrl] = []
    description: Text | None = None
    resource_type: ResourceType
    primary_category: Slug | None = None
    secondary_categories: list[Slug] = []
    topics: list[TopicId] = []
    tags: list[Slug] = []
    authors: list[Text] = []
    organization: Text | None = None
    source: Slug
    publication_date: PartialDate | None = None
    publication_date_basis: (
        Literal["arxiv-identifier", "iacr-identifier", "url-path", "manual"] | None
    ) = None
    last_updated: PartialDate | None = None
    date_added: date
    last_verified: date | None = None
    review_status: ReviewStatus
    lifecycle_status: LifecycleStatus = LifecycleStatus.ACTIVE
    evidence: Evidence
    confidence: Confidence = Confidence.UNASSESSED
    technical_maturity: Maturity = Maturity.UNKNOWN
    audience: list[Audience] = []
    license: LicenseInfo
    classification: Classification
    provenance: ResourceProvenance
    notes: list[Text] = []
    review_history: Annotated[list[ReviewEvent], Field(min_length=1)]

    @model_validator(mode="after")
    def _consistency(self) -> Resource:
        if (self.publication_date is None) != (self.publication_date_basis is None):
            raise ValueError("publication_date and publication_date_basis go together")
        if (self.classification.status == "classified") != (self.primary_category is not None):
            raise ValueError("classified records need a primary_category and only they have one")
        if self.primary_category in self.secondary_categories:
            raise ValueError("primary_category repeated in secondary_categories")
        if self.review_status is ReviewStatus.VERIFIED and self.last_verified is None:
            raise ValueError("verified records need last_verified")
        for name in ("alternative_urls", "secondary_categories", "topics", "tags"):
            values = getattr(self, name)
            if len(values) != len(set(values)):
                raise ValueError(f"duplicate values in {name}")
        return self


class Curated(Strict):
    """Fields shared by curated entities."""

    id: Slug
    name: Title
    summary: Text
    review_status: ReviewStatus
    provenance: Provenance


class Threat(Curated):
    domains: Annotated[list[Slug], Field(min_length=1)]
    topics: list[TopicId] = []


class Control(Curated):
    domains: Annotated[list[Slug], Field(min_length=1)]
    topics: list[TopicId] = []
    function: Literal["prevent", "detect", "respond", "govern"]
    verification: Text


class Component(Curated):
    layer: Literal["model", "data", "application", "agent", "protocol", "platform", "human"]


class TrustBoundary(Strict):
    name: Title
    between: Annotated[list[Slug], Field(min_length=2, max_length=2)]
    concern: Text


class Guidance(Strict):
    """One recommendation of a pattern. ADR 015 explains the levels."""

    text: Text
    # `must`, `should` and `may` are the words of the cited source. The rest is our own advice.
    level: Literal["must", "should", "may", "design-guidance"] = "design-guidance"
    applies_to: Text | None = None
    review_status: ReviewStatus = ReviewStatus.PENDING_REVIEW
    provenance: Provenance | None = None  # null: the provenance of the pattern

    @model_validator(mode="after")
    def _normative_needs_a_source(self) -> Guidance:
        cited = self.provenance is not None and self.provenance.sources
        if self.level != "design-guidance" and not (cited and self.applies_to):
            raise ValueError(f"'{self.level}' needs a source and `applies_to`")
        return self


class Pattern(Curated):
    domains: Annotated[list[Slug], Field(min_length=1)]
    components: Annotated[list[Slug], Field(min_length=1)]
    trust_boundaries: Annotated[list[TrustBoundary], Field(min_length=1)]
    assumptions: Annotated[list[Text], Field(min_length=1)]
    threats: Annotated[list[Slug], Field(min_length=1)]
    controls: Annotated[list[Slug], Field(min_length=1)]
    considerations: Annotated[list[Guidance], Field(min_length=1)]
    residual_risks: Annotated[list[Text], Field(min_length=1)]


class Requirement(Strict):
    """An identifiable element of a framework: technique, mitigation, risk or category."""

    id: Annotated[str, Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9.:_-]*$", max_length=60)]
    title: Title
    kind: Literal[
        "tactic", "technique", "mitigation", "risk", "category", "subcategory", "weakness"
    ]
    url: SafeUrl
    parent: str | None = None
    groups: list[str] = []
    mitigates: list[str] = []


class CatalogSource(Strict):
    url: SafeUrl
    revision: Text | None = None
    retrieved: date


class Framework(Strict):
    id: Slug
    name: Title
    publisher: Title
    version: Text
    url: SafeUrl
    summary: Text
    coverage: Literal["catalogued", "partial", "reference-only"]
    title_basis: Literal["official", "atlas-label"] = "official"
    license_note: Text
    catalog_source: CatalogSource
    domains: list[Slug] = []
    requirements: list[Requirement] = []


class Incident(Strict):
    """A documented case. `kind` separates events in the wild from research exercises."""

    id: Slug
    name: Title
    kind: Literal["incident", "exercise"]
    target: Title | None = None
    occurred: PartialDate | None = None
    url: SafeUrl
    references: list[SafeUrl] = []
    employs: list[EntityRef] = []
    review_status: ReviewStatus
    provenance: Provenance


class Vulnerability(Curated):
    """Reserved for curated CVEs and advisories; there are no records yet."""

    identifiers: Annotated[list[Text], Field(min_length=1)]
    affected_products: Annotated[list[Text], Field(min_length=1)]
    published: PartialDate | None = None
    references: Annotated[list[SafeUrl], Field(min_length=1)]


class Source(Strict):
    id: Slug
    name: Title
    hosts: Annotated[list[str], Field(min_length=1)]
    source_type: SourceType
    default_evidence: Evidence = Evidence.NOT_ASSESSED
    default_resource_type: ResourceType = ResourceType.ARTICLE


class Topic(Strict):
    id: Slug
    name: Title


class Domain(Strict):
    id: Slug
    number: int
    name: Title
    summary: Text
    audience: list[Audience] = []
    related: list[Slug] = []
    topics: Annotated[list[Topic], Field(min_length=1)]


class Taxonomy(Strict):
    version: Annotated[str, Field(pattern=r"^\d+\.\d+\.\d+$")]
    domains: Annotated[list[Domain], Field(min_length=1)]


# ---------------------------------------------------------------------- relationships


class RelationType(StrEnum):
    DESCRIBES = "describes"
    DOCUMENTS = "documents"
    AFFECTS = "affects"
    MITIGATED_BY = "mitigated-by"
    PROTECTS = "protects"
    IMPLEMENTS = "implements"
    PARTIALLY_IMPLEMENTS = "partially-implements"
    SUPPORTS = "supports"
    IMPACT_LIMITED_BY = "impact-limited-by"
    DETECTED_BY = "detected-by"
    MAPS_TO = "maps-to"
    RELATED_TO = "related-to"
    ENABLES = "enables"
    EMPLOYS = "employs"
    DEMONSTRATES = "demonstrates"
    EVALUATES = "evaluates"
    MEASURES = "measures"
    SUPERSEDES = "supersedes"
    COMPOSED_OF = "composed-of"
    EXPOSED_TO = "exposed-to"
    REQUIRES = "requires"


# Allowed (source kind, target kind) pairs per relationship type. ADR 014 says when to use
# `maps-to`, `related-to` or `enables`, and `mitigated-by` or `impact-limited-by`. ADR 016
# adds `detected-by`, and ADR 017 grades what a control does for a framework entry.
RELATION_SIGNATURES: dict[RelationType, set[tuple[str, str]]] = {
    RelationType.DESCRIBES: {
        ("resource", kind)
        for kind in ("threat", "control", "pattern", "incident", "vulnerability", "component")
    },
    RelationType.DOCUMENTS: {("resource", "framework")},
    RelationType.AFFECTS: {("threat", "component"), ("vulnerability", "component")},
    RelationType.MITIGATED_BY: {("threat", "control"), ("requirement", "requirement")},
    RelationType.PROTECTS: {("control", "component")},
    RelationType.IMPLEMENTS: {("control", "requirement")},
    RelationType.PARTIALLY_IMPLEMENTS: {("control", "requirement")},
    RelationType.SUPPORTS: {("control", "requirement")},
    RelationType.IMPACT_LIMITED_BY: {("threat", "control")},
    RelationType.DETECTED_BY: {("threat", "control")},
    RelationType.MAPS_TO: {("threat", "requirement")},
    RelationType.RELATED_TO: {("threat", "requirement"), ("control", "requirement")},
    RelationType.ENABLES: {("requirement", "threat")},
    RelationType.EMPLOYS: {("incident", "requirement")},
    RelationType.DEMONSTRATES: {("incident", "threat")},
    RelationType.EVALUATES: {("resource", "control"), ("resource", "threat")},
    RelationType.MEASURES: {("resource", "topic")},
    RelationType.SUPERSEDES: {("resource", "resource")},
    RelationType.COMPOSED_OF: {("pattern", "component")},
    RelationType.EXPOSED_TO: {("pattern", "threat")},
    RelationType.REQUIRES: {("pattern", "control")},
}


class RelationshipGroup(Strict):
    """Edges that share source, type and provenance. Split a group to review one edge."""

    source: EntityRef
    type: RelationType
    targets: Annotated[list[EntityRef], Field(min_length=1)]
    review_status: ReviewStatus
    provenance: Provenance

    @model_validator(mode="after")
    def _signature(self) -> RelationshipGroup:
        allowed = RELATION_SIGNATURES[self.type]
        kind = self.source.split(":", 1)[0]
        for target in self.targets:
            pair = (kind, target.split(":", 1)[0])
            if pair not in allowed:
                raise ValueError(f"{self.type.value} cannot link {pair[0]} to {pair[1]}")
        if len(self.targets) != len(set(self.targets)):
            raise ValueError("duplicate targets")
        return self


# --------------------------------------------------------------------- classification


class RuleEffect(Strict):
    topics: list[TopicId] = []
    tags: list[Slug] = []
    threats: list[Slug] = []


class HeadingRule(RuleEffect):
    """Applies when every listed heading appears, in order, in the upstream heading path."""

    id: Slug
    headings: Annotated[list[Text], Field(min_length=1)]
    # `fallback` rules classify only when no keyword rule assigned a topic.
    strength: Literal["always", "fallback"] = "always"


class KeywordRule(RuleEffect):
    """Applies when any phrase occurs, as whole words, in the title or description."""

    id: Slug
    phrases: Annotated[list[Text], Field(min_length=1)]
    unless: list[Text] = []


class RuleSet(Strict):
    version: Annotated[str, Field(pattern=r"^\d+\.\d+\.\d+$")]
    headings: list[HeadingRule]
    keywords: list[KeywordRule]


class UpstreamConfig(Strict):
    """Pinned upstream revision; the importer reads nothing else about time or version."""

    repository: SafeUrl
    website: SafeUrl
    branch: str
    revision: Annotated[str, Field(pattern=r"^[0-9a-f]{40}$")]
    revision_date: date
    imported_on: date
    license: Text
    readme_sha256: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
