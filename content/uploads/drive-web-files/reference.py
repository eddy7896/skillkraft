import urllib.request

import pytest
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait


@pytest.fixture
def driver():
    # Start every test from an empty drive.
    urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8000/api/reset", method="POST"))
    browser = webdriver.Chrome()
    browser.get("http://127.0.0.1:8000")
    yield browser
    browser.quit()


def until(driver, condition):
    WebDriverWait(driver, 3, ignored_exceptions=[Exception]).until(lambda d: condition(d))


def sign_in(driver, name, password):
    driver.find_element(By.ID, "username").send_keys(name)
    driver.find_element(By.ID, "password").send_keys(password)
    driver.find_element(By.ID, "login").click()


def create(driver, name):
    driver.find_element(By.ID, "new-name").send_keys(name)
    driver.find_element(By.ID, "create").click()


def names(driver):
    return [e.text for e in driver.find_elements(By.CSS_SELECTOR, "#files li span")]


@pytest.fixture
def signed_in(driver):
    sign_in(driver, "ana", "ana-pass-1")
    until(driver, lambda d: d.find_element(By.ID, "new-name").is_displayed())
    return driver


def test_create_search_delete(signed_in):
    create(signed_in, "Alpha")
    until(signed_in, lambda d: names(d) == ["Alpha"])
    assert signed_in.find_element(By.ID, "new-name").get_attribute("value") == ""
    create(signed_in, "Beta")
    until(signed_in, lambda d: names(d) == ["Alpha", "Beta"])
    signed_in.find_element(By.ID, "search").send_keys("Bet")
    until(signed_in, lambda d: names(d) == ["Beta"])
    signed_in.find_element(By.CSS_SELECTOR, "#files button").click()
    until(signed_in, lambda d: names(d) == [])


def test_duplicate_is_refused(signed_in):
    create(signed_in, "Alpha")
    until(signed_in, lambda d: names(d) == ["Alpha"])
    create(signed_in, "ALPHA")
    until(signed_in, lambda d: "already" in d.find_element(By.ID, "message").text)
