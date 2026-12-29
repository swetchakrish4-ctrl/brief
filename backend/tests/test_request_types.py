import pytest

from app.services.analysis_service import _merge_contradictions
from app.services.fallback_engine import run_fallback_analysis


@pytest.mark.parametrize("text", [
    "Need a logo.",
    "Edit our wedding video, maybe add subtitles, ASAP.",
    "I want a mobile app for my gym to book classes.",
])
def test_short_and_non_website_requests_do_not_crash(text):
    assert run_fallback_analysis(text) is not None


def test_page_count_contradiction():
    found = _merge_contradictions([], "A single page site. We also need five separate pages.")
    assert len(found) == 1


def test_no_false_page_contradiction():
    assert _merge_contradictions([], "We need five pages.") == []
