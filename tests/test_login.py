"""The sign-in screen: says what the platform is for and helps a beginner get in."""

from conftest import add_user


def test_the_screen_says_what_it_is_and_how_to_get_help(client):
    page = client.get("/login").text
    assert "catch the bugs" in page and "Learn" in page and "Practise" in page and "Evaluate" in page
    assert "Ask your trainer" in page and "/static/login.js" in page
    assert 'autocapitalize="none"' in page and "<script>" not in page


def test_a_failed_sign_in_keeps_the_user_id_and_never_the_password(owner, client):
    add_user(owner, "l01")
    page = client.post("/login", data={"username": "l01", "password": "not-the-one"}).text
    assert 'value="l01"' in page and "not-the-one" not in page


def test_the_user_id_is_escaped(client):
    page = client.post("/login", data={"username": '"><b>x', "password": "nope"}).text
    assert "<b>x" not in page
