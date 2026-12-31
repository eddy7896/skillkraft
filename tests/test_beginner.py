"""Beginner help: code explained line by line, results in plain words and concept pictures (ADR-0017)."""

import html
from itertools import pairwise, product

import pytest
from conftest import CONTENT, add_user, sign_in
from sqlalchemy import text

from skillkraft_core.content import load_modules
from skillkraft_web.plain import explain_result

MODULES = load_modules(CONTENT)


def _lines(code):
    return [line for line in code.splitlines() if line.strip()]


def test_every_example_line_is_explained():
    for module in MODULES.values():
        for example in module.examples:
            for code, notes in ((example.source, example.source_notes), (example.test, example.test_notes)):
                assert len(notes) == len(_lines(code)), (module.slug, example.title)
                assert all(note.strip() for note in notes)


def test_every_lab_code_line_is_explained():
    for module in MODULES.values():
        for lab in module.labs:
            assert len(lab.code_notes) == len(_lines(lab.code)), (module.slug, lab.title)


def _pictures(module):
    return [c.picture for c in module.concepts if c.picture]


def test_every_module_has_a_picture():
    assert [m.slug for m in MODULES.values() if not _pictures(m)] == []


def test_pictures_are_sound():
    for module in MODULES.values():
        for picture in _pictures(module):
            where = (module.slug, picture["title"])
            kind = picture["kind"]
            if kind == "steps":
                assert len(picture["steps"]) >= 2 and all(s["name"] and s["detail"] for s in picture["steps"]), where
            elif kind == "line":
                zones = picture["zones"]
                assert zones[0]["from"] == picture["min"] and zones[-1]["to"] == picture["max"], where
                assert all(a["to"] + 1 == b["from"] for a, b in pairwise(zones)), where
                assert picture["min"] <= picture["start"] <= picture["max"], where
            elif kind == "table":
                expected = set(product([True, False], repeat=len(picture["conditions"])))
                assert {tuple(r["when"]) for r in picture["rules"]} == expected, where
                assert len(picture["rules"]) == len(expected), where
            else:
                assert kind == "states", where
                states = set(picture["states"])
                assert picture["start"] in states, where
                assert all(
                    m["from"] in states and m["to"] in states and m["event"] in picture["events"]
                    for m in picture["moves"]
                ), where


FAILED = """Some tests failed.

    def test_double():
>       assert double(6) == 12
E       assert 18 == 12
E        +  where 18 = double(6)

test_solution.py:5: AssertionError
1 failed in 0.02s"""


def _play(output):
    return explain_result({"status": "done", "playground": True, "sealed": False, "score": None, "output": output})


def test_a_failed_check_says_what_came_back_and_what_was_expected():
    summary = _play(FAILED)
    assert "18" in summary["happened"] and "double(6)" in summary["happened"]
    assert "12" in summary["expected"]
    assert summary["next"] and not summary["good"]


@pytest.mark.parametrize(
    ("output", "word"),
    [
        ("All tests passed.\n\n2 passed in 0.01s", "passed"),
        ("Some tests failed.\n\nE   NameError: name 'doubel' is not defined", "doubel"),
        ("Some tests failed.\n\nE     SyntaxError: '(' was never closed", "read"),
        ("Some tests failed.\n\nE   IndentationError: unexpected indent", "spaces"),
        ("Some tests failed.\n\nE   Failed: DID NOT RAISE <class 'ValueError'>", "ValueError"),
        ("Some tests failed.\n\nno tests ran in 0.01s", "test_"),
        ("Stopped: it took too long.\n\n", "loop"),
        ("Some tests failed.\n\nsomething nobody planned for", "failed"),
    ],
)
def test_common_results_are_put_in_plain_words(output, word):
    summary = _play(output)
    assert word in " ".join([summary["happened"], summary["expected"], summary["next"]])


def test_a_sealed_or_unfinished_run_has_no_summary():
    base = {"playground": False, "score": None, "output": "x", "status": "done", "sealed": True}
    assert explain_result(base) is None
    assert explain_result({**base, "sealed": False, "status": "queued"}) is None


def test_a_scored_run_is_summed_up_from_the_score_alone():
    run = {"status": "done", "playground": False, "sealed": False, "score": 50, "survived": 2, "output": "2 passed"}
    summary = explain_result(run)
    assert "2" in summary["happened"] and not summary["good"]
    assert explain_result({**run, "score": 100, "survived": 0})["good"]


def test_the_learn_page_explains_the_code_and_draws_the_picture(owner, client):
    sign_in(client, "l01", add_user(owner, "l01"))
    with owner.begin() as conn:
        conn.execute(text("INSERT INTO releases (session) VALUES (3)"))
    module = MODULES["boundaries"]
    concept = client.get("/modules/boundaries/learn?step=2").text
    assert 'data-picture="line"' in concept and "/static/pictures.js" in concept
    example = client.get(f"/modules/boundaries/learn?step={len(module.concepts) + 1}").text
    assert "line by line" in example and module.examples[0].source_notes[0] in html.unescape(example)
    for page in (concept, example):
        assert "<script>" not in page and "onclick=" not in page
