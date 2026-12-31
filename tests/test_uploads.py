"""Uploaded Postman, Selenium and JMeter work is scored like code: by the planted faults it catches (ADR-0013)."""

import json
from pathlib import Path

import pytest
from conftest import CONTENT, add_user, settings_for, sign_in
from sqlalchemy import text

from skillkraft_core import db
from skillkraft_core.content import APP_FILES, load_uploads
from skillkraft_runner.sandbox import run_tool
from skillkraft_runner.worker import load_jobs, process_one, score_upload

UPLOADS = load_uploads(CONTENT)


def tool_settings(tool):
    return settings_for("skillkraft_runner").model_copy(update={"runner_kind": tool})


def test_every_tool_has_tasks_with_faults_to_catch():
    assert {t.tool for t in UPLOADS.values()} == {"newman", "selenium", "jmeter"}
    assert all(len(t.mutants) >= 4 and len(t.mutants) == len(t.bug_notes) for t in UPLOADS.values())


@pytest.mark.parametrize("slug", sorted(UPLOADS))
def test_the_reference_catches_every_fault(slug):
    task = UPLOADS[slug]
    result = score_upload(task, task.reference, tool_settings(task.tool))
    assert (result.score, result.survived) == (100, 0), result.output


@pytest.mark.parametrize("slug", sorted(UPLOADS))
def test_a_weak_or_broken_upload_does_not_score_full(slug):
    task = UPLOADS[slug]
    assert score_upload(task, task.starter or "not a test file", tool_settings(task.tool)).score < 100


PROJECT = Path(__file__).parents[1] / "practice-apps" / "drive" / "project"
STARTERS = {"newman": "postman/starter.json", "selenium": "web/test_web.py", "jmeter": "load/starter.jmx"}


def test_each_tool_has_a_project_task_in_its_timed_module():
    where = {(t.tool, t.module) for t in UPLOADS.values() if t.slug.startswith("project-")}
    assert where == {("newman", "interface-timed"), ("selenium", "web-timed"), ("jmeter", "performance-timed")}


@pytest.mark.parametrize("tool", sorted(STARTERS))
def test_the_starter_a_learner_receives_passes_on_the_correct_app(tool):
    app = {name: (tool_settings(tool).practice_app_dir / name).read_text() for name in APP_FILES}
    run = run_tool(tool, app, (PROJECT / STARTERS[tool]).read_text(), 0, tool_settings(tool))
    assert run.status == "passed", run.output


def test_a_file_path_from_the_learners_laptop_still_uploads():
    """Postman saves the full path of a chosen file; it does not exist on the server."""
    app = {name: (tool_settings("newman").practice_app_dir / name).read_text() for name in APP_FILES}
    work = (PROJECT / STARTERS["newman"]).read_text().replace('"sample.txt"', '"/C:/Users/someone/Desktop/notes.txt"')
    run = run_tool("newman", app, work, 0, tool_settings("newman"))
    assert run.status == "passed", run.output


def test_uploaded_code_has_no_network():
    probe = "import socket\n\ndef test_out():\n    socket.create_connection(('1.1.1.1', 80), 2)\n"
    result = score_upload(UPLOADS["drive-web-signin"], probe, tool_settings("selenium"))
    assert result.score == 0 and "Network is unreachable" in result.output


def release(owner, session):
    with owner.begin() as conn:
        conn.execute(text("INSERT INTO releases (session) VALUES (:s)"), {"s": session})


def test_upload_queue_score_and_secrecy(owner, client):
    task = UPLOADS["drive-api-files"]
    csrf = sign_in(client, "l01", add_user(owner, "l01"))
    url = "/uploads/drive-api-files"
    assert client.get(url).status_code == 404, "its session is not released yet"
    release(owner, 11)
    page = client.get(url).text
    assert task.title in page and 'type="file"' in page
    files = {"upload": ("c.json", task.reference.encode(), "application/json")}
    sent = client.post(f"{url}/submit", data={"csrf": csrf}, files=files)
    assert sent.status_code == 200 and "Waiting" in sent.text

    runner = db.make_engine(settings_for("skillkraft_runner").database_url)
    assert process_one(runner, load_jobs(tool_settings("python")), tool_settings("python")) is False
    assert process_one(runner, load_jobs(tool_settings("selenium")), tool_settings("selenium")) is False
    assert process_one(runner, load_jobs(tool_settings("newman")), tool_settings("newman")) is True

    result = client.get("/submissions/1").text
    assert "100" in result
    for shown in (result, client.get(url).text):
        assert not [m.new for m in task.mutants if len(m.new) > 8 and m.new in shown]
    assert (
        "1 of 8" in client.get("/courses/software-testing/modules").text
        or "1 of 9" in client.get("/courses/software-testing/modules").text
    )


def test_too_large_a_file_is_refused(owner, client):
    csrf = sign_in(client, "l01", add_user(owner, "l01"))
    release(owner, 11)
    files = {"upload": ("c.json", json.dumps({"x": "y" * 55_000}).encode(), "application/json")}
    assert client.post("/uploads/drive-api-files/submit", data={"csrf": csrf}, files=files).status_code == 413
