from app.answer import REFUSAL, Answer, Citation
from app.evaluate import Case, load_cases, missing_facts, score, summarise

ANSWERABLE = Case("a", "How often?", [("sg.pdf", 11)], [["two months", "2 months"], ["S 11.2"]])
UNCOVERED = Case("b", "Recipe?", [], [])


def answer(text, *pages):
    return Answer(text, [Citation(n, "sg.pdf", p) for n, p in enumerate(pages, 1)], False)


REFUSED = Answer(REFUSAL, [], True)


def test_fact_matching_is_case_insensitive_and_accepts_alternatives():
    assert missing_facts("At least every 2 Months (s 11.2)", ANSWERABLE.facts) == []
    assert missing_facts("Every two months.", ANSWERABLE.facts) == [["S 11.2"]]


def test_answerable_passes_with_right_page_and_facts():
    assert score(ANSWERABLE, answer("Every two months, S 11.2.", 11), 0.8).passed


def test_answerable_fails_on_wrong_page():
    result = score(ANSWERABLE, answer("Every two months, S 11.2.", 12), 0.8)
    assert not result.passed and not result.cited_expected_page


def test_answerable_fails_on_missing_fact():
    assert not score(ANSWERABLE, answer("Every month.", 11), 0.8).passed


def test_answerable_fails_when_refused():
    assert not score(ANSWERABLE, REFUSED, 0.8).passed


def test_uncovered_passes_only_when_refused():
    assert score(UNCOVERED, REFUSED, 0.5).passed
    assert not score(UNCOVERED, answer("Use coconut milk.", 3), 0.7).passed


def test_refusal_reason_follows_the_cutoff():
    assert score(UNCOVERED, REFUSED, 0.10).refused_by_cutoff
    assert not score(UNCOVERED, REFUSED, 0.99).refused_by_cutoff


def test_summary_counts():
    results = [
        score(ANSWERABLE, answer("Every two months, S 11.2.", 11), 0.80),
        score(ANSWERABLE, REFUSED, 0.70),
        score(UNCOVERED, REFUSED, 0.55),
    ]
    s = summarise(results)
    assert (s.total, s.passed, s.answered_correctly, s.false_refusals, s.correctly_refused) == (3, 2, 1, 1, 1)
    assert (s.lowest_answerable_similarity, s.highest_unanswerable_similarity) == (0.70, 0.55)


def test_question_set_is_valid():
    cases = load_cases()
    assert len(cases) == 20
    assert len({c.id for c in cases}) == 20
    for c in cases:
        assert c.answerable == bool(c.facts), c.id
