"""Deterministic classification: headings and whole-word phrases, no model and no network."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field

from pipelines import models as m
from pipelines.normalization.text import words

TITLE_WEIGHT = 4
HEADING_WEIGHT = 3
DESCRIPTION_WEIGHT = 2


@dataclass
class Outcome:
    primary: str | None = None
    secondary: list[str] = field(default_factory=list)
    topics: list[str] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    threats: dict[str, str] = field(default_factory=dict)  # threat id -> rule id
    rules: list[str] = field(default_factory=list)


def _contains(haystack: str, phrases: Sequence[str]) -> bool:
    return any(words(phrase) in haystack for phrase in phrases)


def _heading_matches(rule: m.HeadingRule, paths: Sequence[Sequence[str]]) -> bool:
    for path in paths:
        remaining = iter(path)
        if all(any(heading == part for part in remaining) for heading in rule.headings):
            return True
    return False


class Classifier:
    def __init__(self, rules: m.RuleSet, taxonomy: m.Taxonomy) -> None:
        self.rules = rules
        self.domain_order = {domain.id: domain.number for domain in taxonomy.domains}

    def classify(
        self, title: str, description: str | None, heading_paths: Sequence[Sequence[str]]
    ) -> Outcome:
        in_title, in_description = words(title), words(description or "")
        matched: list[tuple[m.HeadingRule | m.KeywordRule, int]] = []
        for rule in self.rules.keywords:
            if _contains(in_title, rule.unless) or _contains(in_description, rule.unless):
                continue
            if _contains(in_title, rule.phrases):
                matched.append((rule, TITLE_WEIGHT))
            elif _contains(in_description, rule.phrases):
                matched.append((rule, DESCRIPTION_WEIGHT))
        keyword_has_topic = any(rule.topics for rule, _ in matched)
        for rule in self.rules.headings:
            if rule.strength == "fallback" and keyword_has_topic:
                continue
            if _heading_matches(rule, heading_paths):
                matched.append((rule, HEADING_WEIGHT))

        outcome = Outcome()
        scores: dict[str, int] = {}
        for rule, weight in matched:
            outcome.rules.append(rule.id)
            for domain in dict.fromkeys(topic.split("/", 1)[0] for topic in rule.topics):
                scores[domain] = scores.get(domain, 0) + weight
            outcome.topics.extend(t for t in rule.topics if t not in outcome.topics)
            outcome.tags.extend(t for t in rule.tags if t not in outcome.tags)
            for threat in rule.threats:
                outcome.threats.setdefault(threat, rule.id)
        ranked = sorted(scores, key=lambda d: (-scores[d], self.domain_order[d]))
        if ranked:
            outcome.primary, outcome.secondary = ranked[0], ranked[1:]
        outcome.topics.sort(key=lambda t: (self.domain_order[t.split("/", 1)[0]], t))
        outcome.tags.sort()
        outcome.rules.sort()
        return outcome


# ---------------------------------------------------------------------- resource type

_TITLE_TYPES: tuple[tuple[tuple[str, ...], m.ResourceType], ...] = (
    (("awesome", "curated list", "a curation of"), m.ResourceType.CURATED_LIST),
    (("benchmark", "exploitgym", "cybergym"), m.ResourceType.BENCHMARK),
    (("dataset", "ffhq dataset"), m.ResourceType.DATASET),
    (("course", "workshop"), m.ResourceType.COURSE),
    (("owasp agentic ai",), m.ResourceType.FRAMEWORK),
)

_CODING_TOPIC = "ai-assisted-security-research/secure-software-development"

# Domains whose code repositories are tools for security work rather than general software.
_SECURITY_TOOL_DOMAINS = frozenset(
    {
        "model-security",
        "llm-security",
        "agentic-ai-security",
        "ai-protocol-security",
        "ai-supply-chain-security",
        "ai-runtime-security",
        "ai-assisted-security-research",
        "ai-red-teaming-and-evaluation",
        "ai-threat-intelligence",
        "enterprise-ai-security-architecture",
    }
)


def resource_type(
    title: str, description: str | None, source: m.Source, url: str, outcome: Outcome
) -> m.ResourceType:
    """Infer the type from the publisher and the wording of the entry."""
    if "/slides/" in url:
        return m.ResourceType.PRESENTATION
    if source.source_type is m.SourceType.CODE_HOSTING:
        text = words(f"{title} {description or ''}")
        for phrases, kind in _TITLE_TYPES:
            if _contains(text, phrases):
                return kind
        if "deepfake-detection" in " ".join(outcome.topics):
            return m.ResourceType.SECURITY_TOOL
        if outcome.topics == [_CODING_TOPIC]:  # general coding assistants
            return m.ResourceType.SOFTWARE
        if source.id == "github" and outcome.primary in _SECURITY_TOOL_DOMAINS:
            return m.ResourceType.SECURITY_TOOL
        if "/spaces/" in url:
            return m.ResourceType.SOFTWARE
    if source.id == "owasp" and "owasp top 10" in words(title):
        return m.ResourceType.FRAMEWORK
    if "/book/" in url:
        return m.ResourceType.BOOK
    return source.default_resource_type
