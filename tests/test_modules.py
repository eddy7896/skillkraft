"""Each module teaches, practises and evaluates: concepts, runnable examples, 10 + 10 questions."""

import pytest
from conftest import CONTENT, add_user, settings_for, sign_in
from sqlalchemy import text

from skillkraft_core import db
from skillkraft_core.content import load_evaluations, load_exercises, load_modules
from skillkraft_runner.sandbox import run_tests
from skillkraft_runner.worker import process_one

MODULES = load_modules(CONTENT)
PRACTICE = load_exercises(CONTENT)
UNSEEN = load_evaluations(CONTENT)


def test_every_session_has_something_to_do():
    assert {m.session for m in MODULES.values()} == set(range(1, 31))
    assert [m.session for m in MODULES.values()] == sorted(m.session for m in MODULES.values())


def _questions_are_sound(module):
    questions = [*module.quiz, *module.exam]
    assert len({q.question for q in questions}) == len(questions), "an evaluation must not repeat a practice question"
    assert all(len(set(q.options)) == 4 and q.answer in range(4) for q in questions)
    assert len({q.answer for q in questions}) > 1


def test_every_browser_module_has_the_agreed_shape():
    browser = [m for m in MODULES.values() if not m.labs]
    assert len(browser) == 13
    for module in browser:
        assert len(module.concepts) >= 3 and len(module.examples) >= 3
        assert len(module.quiz) == 7 and sum(e.module == module.slug for e in PRACTICE.values()) == 3
        assert len(module.exam) == 8 and sum(e.module == module.slug for e in UNSEEN.values()) == 2
        _questions_are_sound(module)


def test_every_laptop_module_has_labs_and_either_a_full_quiz_or_none():
    laptop = [m for m in MODULES.values() if m.labs]
    assert len(laptop) == 19
    for module in laptop:
        assert len(module.concepts) >= 3 and not module.examples
        assert all(lab.title and lab.goal and len(lab.steps) >= 3 and lab.check for lab in module.labs)
        assert not any(e.module == module.slug for e in [*PRACTICE.values(), *UNSEEN.values()])
        assert (len(module.quiz), len(module.exam)) in ((7, 10), (0, 0))
        if module.quiz:
            _questions_are_sound(module)


def test_a_laptop_module_shows_its_labs_without_an_editor(owner, client):
    sign_in(client, "l01", add_user(owner, "l01"))
    with owner.begin() as conn:
        conn.execute(text("INSERT INTO releases (session) VALUES (10)"))
    module = next(m for m in MODULES.values() if m.session == 10)
    learn = client.get(f"/modules/{module.slug}/learn").text
    assert "Step 1 of 4" in learn
    lab = client.get(f"/modules/{module.slug}/practise?step=1").text
    assert module.labs[0].title in lab and "Open the task" not in lab
    assert module.title in client.get("/courses/software-testing/modules").text


@pytest.mark.parametrize("slug", sorted(MODULES))
def test_every_example_passes_as_shown(slug):
    for example in MODULES[slug].examples:
        outcome = run_tests(example.source, example.test, settings_for("skillkraft_runner"))
        assert outcome.status == "passed", f"{example.title}: {outcome.output}"


def test_an_example_can_be_edited_and_run_without_being_scored(owner, client):
    csrf = sign_in(client, "l01", add_user(owner, "l01"))
    data = {
        "csrf": csrf,
        "source": "def f():\n    return 41\n",
        "test": "from solution import f\ndef test_f():\n    assert f() == 42\n",
    }
    assert client.post("/modules/first-test/examples/0/run", data=data).status_code == 200
    runner = db.make_engine(settings_for("skillkraft_runner").database_url)
    process_one(runner, PRACTICE, settings_for("skillkraft_runner"))
    shown = client.get("/submissions/1").text
    assert "Some tests failed" in shown and "assert 41 == 42" in shown and "Score" not in shown
    with owner.connect() as conn:
        assert conn.execute(text("SELECT score FROM submissions")).scalar_one() is None
    assert client.post("/modules/first-test/examples/99/run", data=data).status_code == 404


def test_practice_questions_explain_only_after_an_answer(owner, client):
    csrf = sign_in(client, "l01", add_user(owner, "l01"))
    question = MODULES["first-test"].quiz[0]
    page = client.get("/modules/first-test/practise?step=4").text
    assert question.options[0] in page.replace("&#39;", "'") and question.explanation not in page
    wrong = (question.answer + 1) % 4
    sent = client.post("/modules/first-test/questions/0", data={"csrf": csrf, "choice": str(wrong)})
    assert "Not quite" in sent.text and question.explanation in sent.text
    right = client.post("/modules/first-test/questions/0", data={"csrf": csrf, "choice": str(question.answer)})
    assert "Correct" in right.text
    assert "1 of 10" in client.get("/courses/software-testing/modules").text
    assert client.post("/modules/first-test/questions/7", data={"csrf": csrf, "choice": "0"}).status_code == 404
    assert client.get("/modules/boundaries/practise").status_code == 404


def test_learn_shows_one_thing_at_a_time(owner, client):
    sign_in(client, "l01", add_user(owner, "l01"))
    concepts = MODULES["first-test"].concepts
    first = client.get("/modules/first-test/learn?step=1").text
    assert "Step 1 of 7" in first and concepts[0].text[:30] in first and concepts[1].text[:30] not in first
    example = client.get("/modules/first-test/learn?step=5").text
    assert example.count("Run example") == 1 and concepts[0].text[:30] not in example
    assert "Step 7 of 7" in client.get("/modules/first-test/learn?step=99").text


def test_practise_shows_the_writing_tasks_first_then_the_questions(owner, client):
    csrf = sign_in(client, "l01", add_user(owner, "l01"))
    quiz = MODULES["first-test"].quiz
    first = client.get("/modules/first-test/practise").text
    assert "Question 1 of 10" in first and "Open the task" in first and 'name="choice"' not in first
    question = client.get("/modules/first-test/practise?step=4").text
    assert "Question 4 of 10" in question and question.count('name="choice"') == 4
    assert "/modules/first-test/questions/0" in question
    reply = client.post("/modules/first-test/questions/0", data={"csrf": csrf, "choice": str(quiz[0].answer)}).text
    assert 'id="question-0"' in reply and "/modules/first-test/questions/0" in reply
    assert "practise?step=1" in client.get("/exercises/first-test").text


def test_the_dashboard_says_what_to_do_next_and_locks_unreleased_modules(owner, client):
    csrf = sign_in(client, "l01", add_user(owner, "l01"))
    home = client.get("/courses/software-testing/modules").text
    assert "Start here" in home and "/modules/first-test/learn" in home
    assert "Boundary values" in home and "/modules/boundaries" not in home
    example = MODULES["first-test"].examples[0]
    data = {"csrf": csrf, "source": example.source, "test": example.test}
    client.post("/modules/first-test/examples/0/run", data=data)
    after = client.get("/courses/software-testing/modules").text
    assert "Continue where you left off" in after and "/modules/first-test/learn?step=6" in after
