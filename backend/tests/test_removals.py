from app.services.removals import removed_terms


def test_later_removal_is_found():
    assert removed_terms("I need a shop site with a blog. Actually remove the blog.") == ["blog"]


def test_brought_back_is_not_removed():
    assert removed_terms("No blog. Wait, keep the blog.") == []


def test_no_budget_is_not_a_removed_feature():
    assert removed_terms("I have no budget yet.") == []


def test_other_removal_phrases():
    assert removed_terms("A blog and a gallery. Forget about the blog. The gallery is not needed.") == ["blog", "gallery"]


def test_removed_feature_is_scrubbed_from_titles():
    from app.services.removals import scrub

    assert scrub("Website with Blog", ["blog"]) == "Website"
    assert scrub("Requested: Website, Blog, Budget.", ["blog"]) == "Requested: Website, Budget."
