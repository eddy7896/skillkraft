"""The learner's workspace: courses first, then the course as a journey of sessions and a list of modules."""

import re

from conftest import CONTENT, add_user, sign_in
from sqlalchemy import text

from skillkraft_core.content import load_modules

MODULES = load_modules(CONTENT)
COURSE = "/courses/software-testing"


def _learner(owner, client):
    sign_in(client, "l01", add_user(owner, "l01"))


def test_the_workspace_lists_the_courses(owner, client):
    _learner(owner, client)
    home = client.get("/").text
    assert "Your workspace" in home and "Software Testing" in home and f'href="{COURSE}"' in home
    assert 'class="path"' not in home


def test_a_course_shows_every_session_as_a_journey(owner, client):
    _learner(owner, client)  # session 2 is released
    page = client.get(COURSE).text
    assert f'href="{COURSE}/modules"' in page and 'aria-current="page">Sessions' in page
    assert len(re.findall(r'<li class="stop ', page)) == 30
    assert page.count('aria-current="step"') == 1 and "You are here" in page
    assert 'href="/modules/first-test/learn"' in page
    assert 'href="/modules/boundaries/learn"' not in page  # still locked
    assert MODULES["boundaries"].title in page


def test_the_modules_tab_groups_the_modules_by_stage(owner, client):
    _learner(owner, client)
    page = client.get(f"{COURSE}/modules").text
    assert 'aria-current="page">Modules' in page
    for module in MODULES.values():
        assert module.title in page
    assert "Foundations" in page and "Web testing" in page


def test_the_course_needs_a_login_and_must_exist(owner, client):
    assert client.get(COURSE, follow_redirects=False).headers["location"] == "/login"
    _learner(owner, client)
    assert client.get("/courses/cooking").status_code == 404


def test_the_journey_is_closed_during_an_evaluation(owner, client):
    _learner(owner, client)
    with owner.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO evaluations (title, minutes, module, slugs, started_at) "
                "VALUES ('t', 30, 'boundaries', '{}', now())"
            )
        )
    for path in (COURSE, f"{COURSE}/modules"):
        assert client.get(path, follow_redirects=False).headers["location"] == "/evaluation"


def test_you_are_here_matches_what_to_do_next(owner, client):
    _learner(owner, client)
    with owner.begin() as conn:
        conn.execute(text("INSERT INTO releases (session) VALUES (1)"))
    page = client.get(COURSE).text
    here = page[page.index('aria-current="step"') :].split("</li>")[0]
    assert "Writing your first test" in page[: page.index('class="tabs"')] and "Session 2" in here
