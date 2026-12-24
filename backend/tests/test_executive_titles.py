from app.enrichment.executive_titles import executive_title_rank, pick_best_executive


def test_founder_ranks_above_ceo() -> None:
    assert executive_title_rank("Founder") > executive_title_rank("CEO")


def test_pick_best_executive_prefers_founder() -> None:
    name, title = pick_best_executive(
        [
            ("Alex Manager", "CEO"),
            ("Jamie Lee", "Co-Founder"),
        ]
    )
    assert name == "Jamie Lee"
    assert title == "Co-Founder"
