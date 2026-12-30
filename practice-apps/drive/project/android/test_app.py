"""Starter for the Android part. Start the Drive server, the emulator and `appium` first, then run `pytest`."""

import pytest
from appium import webdriver
from appium.options.android import UiAutomator2Options
from appium.webdriver.common.appiumby import AppiumBy
from selenium.webdriver.support.ui import WebDriverWait

PACKAGE = "dev.skillkraft.cloud"


@pytest.fixture
def driver():
    options = UiAutomator2Options()
    options.app_package = PACKAGE
    options.app_activity = ".MainActivity"
    session = webdriver.Remote("http://127.0.0.1:4723", options=options)
    yield session
    session.quit()


def wait_for(driver, condition):
    return WebDriverWait(driver, 20, ignored_exceptions=[Exception]).until(condition)


def at(driver, name):
    return wait_for(driver, lambda d: d.find_element(AppiumBy.ID, f"{PACKAGE}:id/{name}"))


def test_a_verification_code_is_shown(driver):
    wait_for(driver, lambda d: at(d, "captcha").text.isdigit())
    assert at(driver, "title").text == "Sign in"
