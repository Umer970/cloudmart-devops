import os
from pathlib import Path

import pytest
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait


BASE_URL = os.getenv(
    "BASE_URL",
    "http://frontend:5000"
)

REPORT_DIR = Path("/reports/screenshots")


@pytest.fixture
def browser():
    options = Options()

    options.binary_location = "/usr/bin/chromium"

    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1440,1000")

    service = Service("/usr/bin/chromedriver")

    driver = webdriver.Chrome(
        service=service,
        options=options
    )

    driver.set_page_load_timeout(30)

    yield driver

    driver.quit()


@pytest.fixture
def wait(browser):
    return WebDriverWait(browser, 20)


@pytest.fixture
def base_url():
    return BASE_URL


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()

    if report.when == "call" and report.failed:
        driver = item.funcargs.get("browser")

        if driver is not None:
            REPORT_DIR.mkdir(
                parents=True,
                exist_ok=True
            )

            screenshot = REPORT_DIR / f"{item.name}.png"

            try:
                driver.save_screenshot(str(screenshot))
                print(f"Failure screenshot: {screenshot}")
            except Exception as error:
                print(f"Screenshot capture failed: {error}")
