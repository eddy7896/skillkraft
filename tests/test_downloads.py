"""Signed-in learners download the practice app themselves instead of waiting for the trainer (ADR-0016)."""

import io
import zipfile

from conftest import add_user, sign_in
from sqlalchemy import text

URL = "/downloads/skillkraft-drive.zip"


def test_the_download_needs_a_sign_in(client):
    answer = client.get(URL, follow_redirects=False)
    assert answer.status_code == 303 and answer.headers["location"] == "/login"


def test_a_learner_gets_the_practice_app_and_nothing_else(owner, client):
    sign_in(client, "l01", add_user(owner, "l01"))
    answer = client.get(URL)
    assert answer.status_code == 200 and answer.headers["content-type"] == "application/zip"
    assert "attachment" in answer.headers["content-disposition"]
    names = zipfile.ZipFile(io.BytesIO(answer.content)).namelist()
    for wanted in (
        "app.py",
        "cloud.py",
        "README.md",
        "requirements.txt",
        "project/README.md",
        "project/postman/sample.txt",
        "android/build.sh",
    ):
        assert f"skillkraft-drive/{wanted}" in names
    assert all(name.startswith("skillkraft-drive/") for name in names)
    # No build output, caches, scoring references or answers.
    assert not [n for n in names if "/build/" in n or "__pycache__" in n or "reference" in n or "task.json" in n]


def test_laptop_and_upload_tasks_link_to_it(owner, client):
    with owner.begin() as conn:
        conn.execute(text("INSERT INTO releases (session) VALUES (10), (11)"))
    sign_in(client, "l01", add_user(owner, "l01"))
    for page in ("/modules/http-postman/practise?step=1", "/uploads/drive-api-files"):
        assert f'href="{URL}"' in client.get(page).text, page
