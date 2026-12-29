from evals.runner.run import (
    KNOWLEDGE,
    ROOT,
    Case,
    Result,
    read_cases,
    report,
    scores,
    without_example,
)

CASES = read_cases(ROOT / "evals/domains", paraphrases=True)


def test_the_agent_does_not_see_the_example_that_holds_the_answer(tmp_path):
    for case in CASES:
        folder = without_example(case, tmp_path)
        if case.example is None:
            assert folder == KNOWLEDGE
            continue
        name = f"domains/{case.domain}/examples/{case.example}"
        assert (KNOWLEDGE / name).exists() and not (folder / name).exists()
        index = f"domains/{case.domain}/INDEX.md"
        assert case.example in (KNOWLEDGE / index).read_text()
        assert case.example not in (folder / index).read_text()


def test_each_question_has_its_own_id_and_says_what_is_right():
    ids = [case.id for case in CASES]
    assert len(ids) == len(set(ids))
    for case in CASES:
        assert case.expect.get("answer") or case.expect == {"behavior": "explains_not_available"}


def test_a_reply_that_asks_back_gets_no_points_for_numbers():
    case = Case("ads.x", "ads", "How much?", {"answer": ["SELECT 1"]}, right=["a fact"])
    result = Result(case, status="clarify", domains=["finance"], problem="It asks back.")
    assert {score.name: score.value for score in scores(result)} == {
        "correct": False, "numbers": 0, "domain": False,
    }  # fmt: skip


def test_a_question_that_could_not_be_asked_is_not_scored(capsys):
    case = Case("ads.x", "ads", "How much?", {"answer": ["SELECT 1"]}, right=["a fact"])
    good = Result(case, status="answer", domains=["ads"])
    broken = Result(case, problem="No credits.")
    assert scores(broken) == []
    report([good, broken, broken])
    said = capsys.readouterr().out
    assert "1 of 1 replies correct. Right domain: 1 of 1." in said
    assert "No reply to 2 questions" in said and said.count("No credits.") == 1
