"""SPEC Part 22 scenarios 1-6 through the labelled development fallback engine.

These tests exercise the complete HTTP pipeline without an AI key. The fallback
engine is explicitly labelled in every response (is_ai_generated=false).
"""

from __future__ import annotations

ORDER = {"high": 0, "medium": 1, "low": 2}


def _analyze(client, text: str) -> dict:
    response = client.post("/api/analyze", json={"request_text": text})
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["meta"]["engine"] == "development_fallback"
    assert body["meta"]["is_ai_generated"] is False
    assert "not AI analysis" in body["meta"]["fallback_notice"]
    return body


def _assert_evidence_rules(body: dict, source: str) -> None:
    normalized_source = " ".join(source.split()).lower()
    for item in body["confirmed"]:
        assert item["evidence_status"] == "verified"
        assert " ".join(item["source_quote"].split()).lower() in normalized_source
    for item in body["unclear"]:
        assert item["evidence_status"] in {"verified", "unverified"}
        if item["source_quote"] is not None:
            assert " ".join(item["source_quote"].split()).lower() in normalized_source
    for item in body["missing"]:
        assert item["source_quote"] is None
        assert item["evidence_status"] == "not_applicable"
    for item in body["vague_phrases"]:
        phrase = item["phrase"].lower()
        assert phrase in normalized_source or len(phrase) > 3
    summary = body["summary"]
    assert summary["total_confirmed"] == len(body["confirmed"])
    assert summary["total_unclear"] == len(body["unclear"])
    assert summary["total_missing"] == len(body["missing"])
    assert summary["total_questions"] == len(body["client_questions"])
    assert summary["total_vague_phrases"] == len(body["vague_phrases"])
    assert summary["total_contradictions"] == len(body["potential_contradictions"])
    assert summary["total_dependencies"] == len(body["dependencies"])
    assert summary["total_checklist_items"] == len(body["checklist"])


def test_scenario_1_vague_request(fallback_client):
    text = "I want a modern website for my business. Make it attractive and fast. I need it ASAP."
    body = _analyze(fallback_client, text)
    _assert_evidence_rules(body, text)

    confirmed_titles = [item["title"] for item in body["confirmed"]]
    assert any("website" in title.lower() for title in confirmed_titles)
    assert any("website" in body["project_title"].lower() for body in [body])

    phrases = {item["phrase"].lower(): item for item in body["vague_phrases"]}
    assert "modern" in phrases
    assert "attractive" in phrases
    assert "fast" in phrases
    assert "asap" in phrases
    assert "performance" in phrases["fast"]["explanation"].lower()
    assert "deadline" in phrases["asap"]["explanation"].lower()
    for item in body["vague_phrases"]:
        assert item["explanation"]
        assert item["needs_clarification"]
        assert item["suggested_question"]
        assert item["related_requirement"]

    missing_titles = {item["title"].lower(): item for item in body["missing"]}
    assert "exact launch date" in missing_titles
    assert missing_titles["exact launch date"]["priority"] == "high"
    assert any("design" in title for title in missing_titles)
    assert "budget range" in missing_titles
    assert "website pages and features" in missing_titles

    assert any(t["status"] == "to_be_confirmed" for t in body["timeline"])
    priorities = [q["priority"] for q in body["client_questions"]]
    assert priorities == sorted(priorities, key=lambda value: ORDER[value])
    assert body["client_questions"][0]["priority"] == "high"
    assert any("launch date" in q["question"].lower() for q in body["client_questions"])


def test_scenario_2_detailed_request(fallback_client):
    text = (
        "Build a three-page portfolio website with Home, About and Contact pages. Use React. "
        "The deadline is January 15, 2027. The client will provide the logo and content."
    )
    body = _analyze(fallback_client, text)
    _assert_evidence_rules(body, text)

    titles = [item["title"] for item in body["confirmed"]]
    assert "Portfolio website" in titles
    assert "Pages: Home, About and Contact" in titles
    assert "Technology: React" in titles
    assert "Project deadline" in titles
    assert "Client-provided: logo and content" in titles

    pages = next(item for item in body["confirmed"] if item["title"].startswith("Pages:"))
    assert pages["source_quote"] == "Home, About and Contact pages"
    react = next(item for item in body["confirmed"] if item["title"] == "Technology: React")
    assert react["source_quote"] == "React"
    assert react["category"] == "technical"

    timeline_item = next(item for item in body["timeline"] if item["status"] == "confirmed")
    assert timeline_item["date"] == "January 15, 2027"
    assert timeline_item["source_quote"] == "The deadline is January 15, 2027."

    responsibilities = {item["responsibility"]: item for item in body["responsibilities"]}
    assert responsibilities["Provide the logo"]["status"] == "confirmed"
    assert responsibilities["Provide the content"]["status"] == "confirmed"
    assert responsibilities["Provide the logo"]["source_quote"] == "The client will provide the logo and content."

    deps = {item["name"]: item for item in body["dependencies"]}
    assert deps["Brand logo"]["status"] == "explicitly_stated"
    assert deps["Portfolio text and images"]["status"] == "explicitly_stated"
    assert deps["Domain and hosting access"]["status"] == "suggested"

    # No invented requirements.
    confirmed_text = " ".join(titles).lower()
    for forbidden in ("payment", "blog", "e-commerce", "ecommerce", "mobile", "shopping", "subscription"):
        assert forbidden not in confirmed_text
    deliverables_text = " ".join(item["title"] for item in body["deliverables"]).lower()
    assert "payment" not in deliverables_text
    assert "blog" not in deliverables_text
    missing_text = " ".join(item["title"] for item in body["missing"]).lower()
    assert "payment" not in missing_text
    assert "blog" not in missing_text
    assert "catalogue" not in missing_text
    assert body["vague_phrases"] == []
    assert body["potential_contradictions"] == []


def test_scenario_3_potential_contradiction(fallback_client):
    text = "Build a free subscription platform where users pay ₹199 every month."
    body = _analyze(fallback_client, text)
    _assert_evidence_rules(body, text)

    assert len(body["potential_contradictions"]) == 1
    item = body["potential_contradictions"][0]
    assert "potential contradiction" in item["title"].lower()
    assert "free" in item["title"].lower()
    assert "pricing" in item["explanation"].lower() or "paid" in item["explanation"].lower()
    assert item["statements"]
    for statement in item["statements"]:
        assert statement.lower() in " ".join(text.split()).lower()
    assert "free" in " ".join(item["statements"]).lower()
    assert "pay" in " ".join(item["statements"]).lower()
    assert item["impact"]
    assert item["priority"] == "high"
    assert "free access" in item["suggested_question"].lower()
    assert "paid subscriptions" in item["suggested_question"].lower()

    pricing_questions = [
        q for q in body["client_questions"] if "pricing" in q["question"].lower() or "free access" in q["question"].lower()
    ]
    assert pricing_questions
    assert pricing_questions[0]["priority"] == "high"
    assert any(
        "clarify" in item["task"].lower() and "pricing" in item["task"].lower()
        for item in body["checklist"]
    )
    # No subscription fee or deadline is invented.
    assert not body["timeline"] or all(t["status"] == "to_be_confirmed" for t in body["timeline"])
    assert all(t["date"] is None for t in body["timeline"])


def test_scenario_4_missing_payment_information(fallback_client):
    text = "Create an online shopping website with payment functionality."
    body = _analyze(fallback_client, text)
    _assert_evidence_rules(body, text)

    confirmed_titles = [item["title"] for item in body["confirmed"]]
    assert any("e-commerce" in title.lower() for title in confirmed_titles)
    assert "Payment functionality" in confirmed_titles

    missing_titles = {item["title"]: item for item in body["missing"]}
    payment = missing_titles["Payment provider"]
    assert payment["priority"] == "high"
    assert payment["source_quote"] is None
    assert payment["impact"]
    assert "payment methods" in payment["suggested_question"].lower()
    assert "Exact launch date" in missing_titles
    assert "Product catalogue content" in missing_titles
    assert "Budget range" in missing_titles

    dep_names = {item["name"] for item in body["dependencies"]}
    assert "Payment provider account" in dep_names
    assert "Product images" in dep_names
    assert "Brand logo" in dep_names
    assert all(item["status"] == "suggested" for item in body["dependencies"])

    deliverables = {item["title"]: item for item in body["deliverables"]}
    assert deliverables["Payment integration"]["classification"] == "to_be_confirmed"

    tasks = {item["task"]: item for item in body["checklist"]}
    assert "Confirm payment provider" in tasks
    assert tasks["Confirm payment provider"]["source_classification"] == "to_be_confirmed"
    assert not any("razorpay" in task.lower() or "stripe" in task.lower() for task in tasks)
    assert any("payment provider" in q["question"].lower() for q in body["client_questions"] if q["priority"] == "high")
    assert all(item["status"] == "not_started" for item in body["checklist"])


def test_scenario_5_optional_feature(fallback_client):
    text = "Build a portfolio website. Maybe add a blog if possible."
    body = _analyze(fallback_client, text)
    _assert_evidence_rules(body, text)

    confirmed_titles = [item["title"] for item in body["confirmed"]]
    assert "Portfolio website" in confirmed_titles
    assert not any("blog" in title.lower() for title in confirmed_titles)

    blog_unclear = [item for item in body["unclear"] if "blog" in item["title"].lower()]
    assert len(blog_unclear) == 1
    assert "optional" in blog_unclear[0]["title"].lower()
    assert "optional" in blog_unclear[0]["reason"].lower()
    assert blog_unclear[0]["source_quote"] == "Maybe add a blog if possible."
    assert blog_unclear[0]["suggested_question"].lower().startswith("should the blog")

    blog_deliverable = next(item for item in body["deliverables"] if item["title"] == "Blog")
    assert blog_deliverable["classification"] == "to_be_confirmed"
    assert blog_deliverable["description"].lower().startswith("to be confirmed")

    tasks = {item["task"]: item for item in body["checklist"]}
    assert "Confirm blog (optional)" in tasks
    assert tasks["Confirm blog (optional)"]["source_classification"] == "to_be_confirmed"
    assert not any(task.lower().startswith("implement the blog") for task in tasks)
    assert any("blog" in q["question"].lower() for q in body["client_questions"])
    assert any("optional" in a["description"].lower() for a in body["assumptions"])


def test_scenario_6_very_short_input(fallback_client):
    text = "Need an app."
    body = _analyze(fallback_client, text)
    _assert_evidence_rules(body, text)

    titles = [item["title"] for item in body["confirmed"]]
    assert "App requested" in titles
    assert body["confirmed"][0]["source_quote"] == "app"
    assert len(body["confirmed"]) == 1

    missing_titles = {item["title"]: item for item in body["missing"]}
    assert "Target platform" in missing_titles
    assert missing_titles["Target platform"]["priority"] == "high"
    assert "Exact launch date" in missing_titles
    assert "Budget range" in missing_titles
    assert "App purpose and features" in missing_titles

    questions = body["client_questions"]
    assert len(questions) >= 4
    assert any("platform" in q["question"].lower() for q in questions)
    assert any("what should the app do" in q["question"].lower() for q in questions)
    assert any("launch date" in q["question"].lower() for q in questions)
    assert all(q["priority"] in {"high", "medium", "low"} for q in questions)

    # No invented functionality.
    confirmed_text = " ".join(titles).lower()
    for forbidden in ("payment", "login", "chat", "ecommerce", "e-commerce", "booking"):
        assert forbidden not in confirmed_text
    assert not any("razorpay" in task.lower() for task in (item["task"].lower() for item in body["checklist"]))
    assert any("plan app structure" in item["task"].lower() for item in body["checklist"])


def test_sample_request_full_flow(fallback_client):
    sample = (
        "Hey! I need a modern website for my clothing brand. Something clean and attractive, "
        "preferably similar to some popular fashion websites. It should have product pages, "
        "payment options and maybe a blog. I need it ASAP because we're launching soon. "
        "Make sure it works well on mobile too. Let me know the cost."
    )
    body = _analyze(fallback_client, sample)
    _assert_evidence_rules(body, sample)

    phrases = {item["phrase"].lower() for item in body["vague_phrases"]}
    assert {"modern", "clean", "attractive", "asap"}.issubset(phrases)
    assert any("similar to some popular fashion websites" == phrase for phrase in phrases)

    missing_titles = {item["title"] for item in body["missing"]}
    assert {"Exact launch date", "Payment provider", "Product catalogue content", "Design direction and references"}.issubset(missing_titles)
    unclear_titles = {item["title"] for item in body["unclear"]}
    assert "Blog (optional)" in unclear_titles

    deliverables = {item["title"]: item["classification"] for item in body["deliverables"]}
    assert deliverables["E-commerce website"] == "confirmed"
    assert deliverables["Payment integration"] == "to_be_confirmed"
    assert deliverables["Blog"] == "to_be_confirmed"
    assert deliverables["Mobile-responsive layout"] == "confirmed"

    brief = fallback_client.post("/api/generate-brief", json={"analysis": body})
    assert brief.status_code == 200
    brief_body = brief.json()
    assert brief_body["timeline"] == ["Exact project deadline: To be confirmed."]
    assert brief_body["definition_of_done_note"] == "Suggested acceptance criteria — client approval required."
    payment_deliverable = next(
        item for item in brief_body["deliverables"] if item["title"] == "Payment integration"
    )
    assert payment_deliverable["status"] == "To be confirmed"

    questions = fallback_client.post("/api/generate-questions", json={"analysis": body})
    assert questions.status_code == 200
    q_body = questions.json()
    assert q_body["total"] == len(q_body["high"]) + len(q_body["medium"]) + len(q_body["low"])
    assert q_body["total"] > 0
