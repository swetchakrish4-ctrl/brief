from app.services.removals import superseded_values


def test_changed_values_are_replaced():
    text = "Launch by 10 January. Budget ₹20000.\nMake the deadline 15 January.\nBudget is now ₹30000."
    assert superseded_values(text) == {"10 January": "15 January", "₹20000": "₹30000"}


def test_two_separate_dates_are_kept():
    assert superseded_values("Launch 10 January. The sale starts 15 January.") == {}


def test_email_and_chat_timestamps_are_ignored():
    text = "Date: 12 Dec 2026\nLaunch by 10 January.\nDate: 13 Dec 2026\nMake the deadline 15 January."
    assert superseded_values(text) == {"10 January": "15 January"}
