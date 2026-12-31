"""Tool guides: what each tool is, how to install it on three systems, how to use it and commands to try."""

from conftest import CONTENT, add_user, sign_in

from skillkraft_core.content import load_projects, load_tools

TOOLS = load_tools(CONTENT)


def test_the_tools_of_the_course_have_a_guide():
    assert {"terminal", "python", "pytest", "postman", "newman", "selenium", "jmeter", "android", "appium"} <= set(
        TOOLS
    )


def test_every_guide_is_complete():
    for tool in TOOLS.values():
        assert tool.what and tool.used_for, tool.slug
        assert [system for system, _ in tool.install] == ["Windows", "Mac", "Linux"], tool.slug
        assert all(steps and all(step["do"] for step in steps) for _, steps in tool.install), tool.slug
        assert len(tool.how) >= 3 and len(tool.commands) >= 3, tool.slug
        assert all(c["run"] and c["does"] for c in tool.commands), tool.slug


def test_the_guides_need_a_login(client):
    for path in ("/tools", "/tools/python"):
        response = client.get(path, follow_redirects=False)
        assert response.status_code == 303 and response.headers["location"] == "/login"


def test_a_learner_reads_every_guide_from_the_first_day(owner, client):
    sign_in(client, "l01", add_user(owner, "l01"))
    index = client.get("/tools").text
    for tool in TOOLS.values():
        assert f'href="/tools/{tool.slug}"' in index
        page = client.get(f"/tools/{tool.slug}").text
        assert "Commands to try" in page and "Linux" in page and "<script>" not in page
    assert client.get("/tools/nothing").status_code == 404


def test_testing_tools_list_places_to_practise():
    for slug in ("python", "pytest", "postman", "newman", "selenium", "allure", "jmeter", "appium"):
        links = TOOLS[slug].practice
        assert len(links) >= 2, slug
        assert all(x["name"] and x["about"] and x["url"].startswith("https://") for x in links), slug


def test_nobody_is_sent_to_load_test_a_public_site():
    # E-TGT-1: load only against copies on the learner's own computer.
    for link in TOOLS["jmeter"].practice:
        assert link["url"].startswith(("https://github.com/", "https://jmeter.apache.org/")), link["url"]


def test_projects_say_how_to_run_them_on_your_own_computer():
    projects = load_projects(CONTENT)
    assert len(projects) >= 5
    for project in projects:
        assert project["url"].startswith("https://github.com/") and project["about"] and project["run"]
        assert all("-p 127.0.0.1:" in line for line in project["run"].splitlines() if " -p " in line)


def test_the_pages_show_the_links_and_the_warning(owner, client):
    sign_in(client, "l01", add_user(owner, "l01"))
    guide = client.get("/tools/postman").text
    assert "Places to practise" in guide and "https://reqres.in" in guide and "made-up data" in guide
    assert "Open-source projects" in client.get("/tools").text
