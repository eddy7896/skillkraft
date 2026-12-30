import urllib.request

import pytest
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait

ADDRESS = "http://127.0.0.1:8000"
PASSWORD = "practice-pass-1"


@pytest.fixture
def driver():
    # Every test starts from an empty drive.
    urllib.request.urlopen(urllib.request.Request(ADDRESS + "/v1/api/reset/system", method="POST"))
    browser = webdriver.Chrome()
    browser.get(ADDRESS + "/cloud")
    yield browser
    browser.quit()


def until(driver, condition):
    WebDriverWait(driver, 3, ignored_exceptions=[Exception]).until(condition)


def at(driver, name):
    return driver.find_element(By.ID, name)


def fill(driver, values):
    for name, value in values.items():
        field = at(driver, name)
        field.clear()
        field.send_keys(value)


def send_account(driver, values):
    until(driver, lambda d: at(d, "captcha").text.isdigit())
    fill(driver, {**values, "code": at(driver, "captcha").text})
    at(driver, "submit").click()


def register(driver, email="ana@drive.test"):
    at(driver, "show-register").click()
    send_account(driver, {"email": email, "nickname": "ana", "password": PASSWORD})
    until(driver, lambda d: at(d, "message").text == "Registered successfully")


def sign_in(driver, email="ana@drive.test"):
    send_account(driver, {"email": email, "password": PASSWORD})
    until(driver, lambda d: at(d, "who").is_displayed())


def test_register_and_sign_in(driver):
    register(driver)
    sign_in(driver)
    assert at(driver, "who").text == "ana"
