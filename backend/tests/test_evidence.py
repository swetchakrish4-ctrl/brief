"""Evidence verification tests."""

from __future__ import annotations

from app.schemas.analysis import (
    AnalysisData,
    ConfirmedFinding,
    DependencyItem,
    MissingFinding,
    ResponsibilityItem,
    TimelineItem,
    UnclearFinding,
)
from app.services.evidence import validate_evidence
from app.utils.text_utils import is_quote_supported, sentence_around

SOURCE = (
    "I need a modern website with product pages and payment options. "
    "The deadline is January 15, 2027. The client will provide the logo and content."
)


def test_quote_matching_is_case_and_whitespace_insensitive():
    assert is_quote_supported("modern website", SOURCE)
    assert is_quote_supported("MODERN   WEBSITE", SOURCE)
    assert is_quote_supported("The client will provide\nthe logo", SOURCE)
    assert is_quote_supported("product pages ... payment options", SOURCE)
    assert not is_quote_supported("mobile app", SOURCE)
    assert not is_quote_supported("", SOURCE)
    assert not is_quote_supported(None, SOURCE)


def test_quote_matching_handles_curly_quotes():
    source = "The client said \u201cfast and clean\u201d design."
    assert is_quote_supported('"fast and clean"', source)
    assert is_quote_supported("fast and clean", source)


def test_sentence_around_returns_exact_sentence():
    sentence = sentence_around(SOURCE, SOURCE.index("January 15"), SOURCE.index("2027") + 4)
    assert sentence == "The deadline is January 15, 2027."


def test_valid_confirmed_and_unclear_findings_are_verified():
    draft = AnalysisData(
        confirmed=[
            ConfirmedFinding(
                title="Product pages",
                description="The client requested product pages.",
                source_quote="product pages",
                category="feature",
            )
        ],
        unclear=[
            UnclearFinding(
                title="Design style",
                description="Design is vague.",
                reason="Subjective wording.",
                source_quote="modern website",
                suggested_question="Which style do you mean?",
            )
        ],
    )
    result = validate_evidence(draft, SOURCE)
    assert len(result.confirmed) == 1
    assert result.confirmed[0].evidence_status == "verified"
    assert result.confirmed[0].title == "Product pages"
    assert len(result.unclear) == 1
    assert result.unclear[0].evidence_status == "verified"
    assert result.unclear[0].source_quote == "modern website"
    assert result.verified == 2
    assert result.rejected == 0
    assert result.warnings == []


def test_fabricated_confirmed_quote_downgrades_to_unclear():
    draft = AnalysisData(
        confirmed=[
            ConfirmedFinding(
                title="Online booking",
                description="The client wants online booking.",
                source_quote="online booking system",
                category="feature",
            )
        ]
    )
    result = validate_evidence(draft, SOURCE)
    assert result.confirmed == []
    assert len(result.unclear) == 1
    finding = result.unclear[0]
    assert finding.title == "Online booking"
    assert finding.source_quote is None
    assert finding.evidence_status == "unverified"
    assert finding.suggested_question
    assert result.rejected == 1
    assert any("moved to unclear" in warning for warning in result.warnings)


def test_empty_confirmed_quote_is_downgraded_without_counting_rejected_quote():
    draft = AnalysisData(
        confirmed=[
            ConfirmedFinding(title="Logo", description="Logo needed.", source_quote="")
        ]
    )
    result = validate_evidence(draft, SOURCE)
    assert result.confirmed == []
    assert len(result.unclear) == 1
    assert result.unclear[0].evidence_status == "unverified"
    assert result.rejected == 0


def test_unclear_quote_that_is_not_in_source_is_removed():
    draft = AnalysisData(
        unclear=[
            UnclearFinding(
                title="Design",
                description="Design is vague.",
                reason="Subjective wording.",
                source_quote="make it pop",
                suggested_question="What style do you want?",
            )
        ]
    )
    result = validate_evidence(draft, SOURCE)
    finding = result.unclear[0]
    assert finding.source_quote is None
    assert finding.evidence_status == "unverified"
    assert result.rejected == 1
    assert any("removed" in warning for warning in result.warnings)


def test_missing_finding_never_keeps_a_quote():
    draft = AnalysisData(
        missing=[
            MissingFinding(
                title="Launch date",
                reason="No date given.",
                impact="Cannot plan.",
                priority="high",
                suggested_question="What is the launch date?",
                source_quote="next week",
            )
        ]
    )
    result = validate_evidence(draft, SOURCE)
    finding = result.missing[0]
    assert finding.source_quote is None
    assert finding.evidence_status == "not_applicable"


def test_timeline_confirmed_date_requires_supported_quote():
    draft = AnalysisData(
        timeline=[
            TimelineItem(
                item="Project deadline",
                date="January 15, 2027",
                status="confirmed",
                source_quote="The deadline is January 15, 2027.",
            ),
            TimelineItem(
                item="Launch",
                date="March 1, 2027",
                status="confirmed",
                source_quote="We launch on March 1, 2027.",
            ),
        ]
    )
    result = validate_evidence(draft, SOURCE)
    valid, invalid = result.timeline
    assert valid.status == "confirmed"
    assert valid.date == "January 15, 2027"
    assert valid.source_quote == "The deadline is January 15, 2027."
    assert invalid.status == "to_be_confirmed"
    assert invalid.date is None
    assert invalid.source_quote is None
    assert result.rejected == 1
    assert any("timeline" in warning for warning in result.warnings)


def test_confirmed_responsibility_and_dependency_need_supported_quote():
    draft = AnalysisData(
        responsibilities=[
            ResponsibilityItem(
                party="client",
                responsibility="Provide the logo",
                status="confirmed",
                source_quote="The client will provide the logo and content.",
            ),
            ResponsibilityItem(
                party="client",
                responsibility="Write all product descriptions",
                status="confirmed",
                source_quote="The client will write all product descriptions",
            ),
        ],
        dependencies=[
            DependencyItem(
                name="Brand logo",
                why_needed="Needed for the header.",
                status="explicitly_stated",
                source_quote="The client will provide the logo and content.",
            ),
            DependencyItem(
                name="Payment account",
                why_needed="Needed to accept payments.",
                status="explicitly_stated",
                source_quote="We already have a payment account",
            ),
        ],
    )
    result = validate_evidence(draft, SOURCE)
    assert result.responsibilities[0].status == "confirmed"
    assert result.responsibilities[1].status == "suggested"
    assert result.responsibilities[1].source_quote is None
    assert result.dependencies[0].status == "explicitly_stated"
    assert result.dependencies[1].status == "suggested"
    assert result.dependencies[1].source_quote is None
    assert any("responsibility" in warning for warning in result.warnings)
    assert any("dependency" in warning for warning in result.warnings)
