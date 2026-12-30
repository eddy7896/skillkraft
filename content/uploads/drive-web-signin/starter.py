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


def test_sign_in(driver):
    sign_in(driver, "ana", "ana-pass-1")
    until(driver, lambda d: d.find_element(By.ID, "who").text == "ana")
