from app.schemas.analysis import ConfirmedFinding, ContradictionFinding
from app.services.quality import add_plain_request, demote_conflicts

ITEM = ConfirmedFinding(id="C001", title="Free platform", description="d", source_quote="free platform")
CLASH = ContradictionFinding(title="t", statements=["free platform"], explanation="e")


def test_conflicting_claim_moves_to_unclear():
    confirmed, unclear = demote_conflicts([ITEM], [], [CLASH], "A free platform. Users pay monthly.")
    assert confirmed == [] and len(unclear) == 1


def test_thread_changes_stay_confirmed():
    confirmed, _ = demote_conflicts([ITEM], [], [CLASH], "Paid site.\nClient reply: free platform")
    assert len(confirmed) == 1


def test_one_line_request_is_confirmed():
    assert add_plain_request([], [], "Need an app.")[0].title == "App requested"
    assert add_plain_request([], [], "Maybe I need an app.") == []


def test_stated_deadline_is_kept():
    from app.services.quality import add_deadline

    found = add_deadline([], [], "The deadline is January 15, 2027.")
    assert found[0].source_quote == "deadline is January 15, 2027"
    assert add_deadline(found, [], "The deadline is January 15, 2027.") == found


def test_quote_shows_the_number_in_the_title():
    from app.services.quality import widen_quotes

    text = "Design a logo for my shop. Need three concepts by Friday."
    item = ITEM.model_copy(update={"title": "Logo with three concepts", "source_quote": "Design a logo"})
    quote = widen_quotes([item], text)[0].source_quote
    assert "three concepts" in quote and quote in text


def test_invented_examples_are_removed():
    from app.services.quality import strip_inventions

    item = ITEM.model_copy(update={"description": "Text and media for pages (text, images, etc.)"})
    assert strip_inventions([item], "I will send content.")[0].description == "Content for pages"
