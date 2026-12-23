"""Rule-based vague language detection tests."""

from __future__ import annotations

import pytest

from app.services.vague_detector import (
    detect_vague_phrases,
    rule_keys_for_text,
    vague_categories_for_text,
)


def _phrases(text: str) -> list[str]:
    return [item.phrase.lower() for item in detect_vague_phrases(text)]


def test_detects_test_one_vague_phrases():
    text = "I want a modern website for my business. Make it attractive and fast. I need it ASAP."
    findings = detect_vague_phrases(text)
    phrases = [item.phrase for item in findings]
    assert "modern" in phrases
    assert "attractive" in phrases
    assert "fast" in phrases
    assert "ASAP" in phrases
    assert [item.id for item in findings] == [f"V{i:03d}" for i in range(1, len(findings) + 1)]
    for item in findings:
        assert item.source == "rule_based"
        assert item.explanation
        assert item.needs_clarification
        assert item.suggested_question
        assert item.related_requirement


def test_asap_explanation_mentions_deadline_and_question_asks_for_date():
    findings = detect_vague_phrases("I need this ASAP.")
    assert len(findings) == 1
    finding = findings[0]
    assert finding.phrase == "ASAP"
    assert "deadline" in finding.explanation.lower()
    assert "exact" in finding.suggested_question.lower()


def test_detects_common_vague_keywords():
    cases = {
        "Make it clean.": "clean",
        "Keep it simple.": "simple",
        "It should be user-friendly.": "user-friendly",
        "Hire a professional designer.": "professional",
        "We need advanced analytics.": "advanced",
        "The quote must be affordable.": "affordable",
        "The site must be fully functional.": "fully functional",
        "Keep the data secure.": "secure",
        "The app must be scalable.": "scalable",
        "We expect high quality.": "high quality",
    }
    for text, expected in cases.items():
        phrases = _phrases(text)
        assert expected in phrases, f"{expected!r} not detected in {text!r}: {phrases}"


def test_detects_similar_to_popular_websites_and_premium_brand_expectations():
    popular = detect_vague_phrases(
        "Something clean, preferably similar to some popular fashion websites."
    )
    phrases = [item.phrase.lower() for item in popular]
    assert any("similar to some popular fashion websites" in phrase for phrase in phrases)

    premium = detect_vague_phrases(
        "Make it look like something a premium brand would launch."
    )
    assert len(premium) == 1
    assert "premium brand" in premium[0].phrase.lower()
    assert premium[0].related_requirement == "Visual design expectations"


def test_does_not_flag_premium_subscriptions_as_premium_brand():
    findings = detect_vague_phrases(
        "Build a free subscription platform with paid premium subscriptions."
    )
    assert not any("premium brand" in item.phrase.lower() for item in findings)


def test_detailed_request_has_no_vague_phrases():
    text = (
        "Build a three-page portfolio website with Home, About and Contact pages. Use React. "
        "The deadline is January 15, 2027. The client will provide the logo and content."
    )
    assert detect_vague_phrases(text) == []
    assert vague_categories_for_text(text) == set()


def test_categories_and_rule_keys():
    text = "I need a modern website. Make it secure and fast. Let me know the cost, affordable please."
    categories = vague_categories_for_text(text)
    assert {"design", "security", "performance", "budget"}.issubset(categories)
    keys = rule_keys_for_text("I want it modern and fast.")
    assert keys == {"modern", "fast"}


@pytest.mark.parametrize("text", ["", "   ", "A normal sentence with no vague words."])
def test_no_vague_phrases_for_neutral_text(text):
    assert detect_vague_phrases(text) == []
