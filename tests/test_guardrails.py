from src.guardrails import check_citations, check_overpromising, collect_warnings


def test_citation_outside_the_evidence_is_flagged():
    assert check_citations("Stockouts are the main issue [2]", 3) == []
    assert len(check_citations("Stockouts are the main issue [9]", 3)) == 1


def test_overpromising_words_are_flagged():
    assert check_overpromising("We guarantee a sales increase")
    assert not check_overpromising("We will review stockout data")


def test_empty_output_lists_missing_sections():
    warnings = collect_warnings({}, {}, evidence_count=0)
    assert "Missing follow-up email." in warnings
    assert "Missing action items." in warnings
