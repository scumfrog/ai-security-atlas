import pytest

from pipelines.classification.rules import Classifier
from pipelines.store import Knowledge

EVASION = [["Abuse", "Adversarial Machine Learning", "Attacks", "Evasion", "Useful links"]]


@pytest.fixture(scope="module")
def classifier(knowledge: Knowledge) -> Classifier:
    return Classifier(knowledge.rules, knowledge.taxonomy)


def test_keywords_win_over_fallback_headings(classifier: Classifier) -> None:
    outcome = classifier.classify("Defeating Prompt Injections by Design", None, EVASION)
    assert outcome.primary == "llm-security"
    assert "h-evasion" not in outcome.rules


def test_fallback_heading_applies_without_keywords(classifier: Classifier) -> None:
    outcome = classifier.classify("NewtonFool", None, EVASION)
    assert outcome.primary == "model-security"
    assert outcome.rules == ["h-evasion"]


def test_several_domains_per_resource(classifier: Classifier) -> None:
    outcome = classifier.classify("Scanner for AI agent skills & MCP servers", None, [["Misc"]])
    domains = {outcome.primary, *outcome.secondary}
    assert {"agentic-ai-security", "ai-protocol-security", "ai-supply-chain-security"} <= domains


def test_phrases_match_whole_words(classifier: Classifier) -> None:
    assert "k-mcp" not in classifier.classify("Amcpx library", None, [["Misc"]]).rules


def test_unknown_resources_stay_unclassified(classifier: Classifier) -> None:
    outcome = classifier.classify("nanoGPT", "Trains medium-sized GPTs.", [["Text", "Tools"]])
    assert outcome.primary is None
    assert outcome.rules == []
