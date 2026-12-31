"""Tutorials: write real tests against public practice targets, without SkillKraft Drive."""

import ast
import json
from xml.etree import ElementTree

from conftest import CONTENT, add_user, sign_in

from skillkraft_core.content import load_tools, load_tutorials

TOOLS = load_tools(CONTENT)
TUTORIALS = load_tutorials(CONTENT)


def code_of(tutorial, suffix=""):
    return [s["code"] for s in tutorial.steps if s.get("code") and s.get("file", "").endswith(suffix)]


def test_each_testing_tool_has_a_tutorial():
    assert {"postman", "newman", "selenium", "appium", "jmeter"} <= {t.tool for t in TUTORIALS.values()}


def test_every_tutorial_is_complete():
    for slug, t in TUTORIALS.items():
        assert t.tool in TOOLS and t.title and t.about and t.minutes > 0 and t.needs, slug
        assert len(t.steps) >= 3 and all(s["title"] and s["do"] for s in t.steps), slug
        assert any(s.get("see") for s in t.steps) and len(t.tasks) >= 2, slug


def test_no_tutorial_needs_the_course_practice_app():
    for t in TUTORIALS.values():
        assert "drive" not in json.dumps(t.steps).lower().replace("driver", ""), t.slug


def test_the_files_to_copy_are_well_formed():
    python = [c for t in TUTORIALS.values() for c in code_of(t, ".py")]
    collections = [c for t in TUTORIALS.values() for c in code_of(t, ".json")]
    plans = [c for t in TUTORIALS.values() for c in code_of(t, ".jmx")]
    assert python and collections and plans
    for source in python:
        ast.parse(source)
    for source in collections:
        assert json.loads(source)["item"]
    for source in plans:
        ElementTree.fromstring(source)


def test_load_is_only_sent_to_the_learners_own_computer():
    # E-TGT-1
    for t in TUTORIALS.values():
        if t.tool != "jmeter":
            continue
        (plan,) = code_of(t, ".jmx")
        properties = ElementTree.fromstring(plan).iter("stringProp")
        hosts = [e.text for e in properties if e.get("name", "").endswith(".domain")]
        assert hosts and set(hosts) == {"localhost"}, t.slug


def test_the_tutorials_need_a_login(client):
    for path in ("/tutorials", f"/tutorials/{next(iter(TUTORIALS))}"):
        response = client.get(path, follow_redirects=False)
        assert response.status_code == 303 and response.headers["location"] == "/login"


def test_a_learner_reads_every_tutorial_and_finds_it_from_the_tool(owner, client):
    sign_in(client, "l01", add_user(owner, "l01"))
    index = client.get("/tutorials").text
    for slug, t in TUTORIALS.items():
        assert f'href="/tutorials/{slug}"' in index
        page = client.get(f"/tutorials/{slug}").text
        assert "Try it yourself" in page and "<script>" not in page
        assert f'href="/tutorials/{slug}"' in client.get(f"/tools/{t.tool}").text
    assert 'href="/tutorials"' in client.get("/").text
    assert client.get("/tutorials/nothing").status_code == 404
