"""Shared fixtures: one headless Chrome browser for the whole test session."""
import os
import uuid

import pytest
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service

BASE_URL = os.getenv("APP_URL", "http://localhost:8082").rstrip("/")


@pytest.fixture(scope="session")
def base_url():
    return BASE_URL


@pytest.fixture(scope="session")
def driver():
    options = Options()
    options.add_argument("--headless=new")          # no display on the EC2 server
    options.add_argument("--no-sandbox")            # required when running inside a container
    options.add_argument("--disable-dev-shm-usage")  # Docker's /dev/shm is only 64 MB
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1366,900")

    chrome_bin = os.getenv("CHROME_BIN")
    if chrome_bin:
        options.binary_location = chrome_bin
    chromedriver = os.getenv("CHROMEDRIVER_PATH")
    service = Service(chromedriver) if chromedriver else Service()

    browser = webdriver.Chrome(service=service, options=options)
    browser.set_page_load_timeout(30)
    yield browser
    # Clean-up: remove the tasks the tests created, so runs don't pile up data
    try:
        from pages import delete_test_tasks
        print(f"\nclean-up: removed {delete_test_tasks(browser, BASE_URL)} test task(s)")
    except Exception as exc:  # clean-up must never fail the test run
        print(f"\nclean-up skipped: {exc}")
    browser.quit()


@pytest.fixture
def unique():
    """A unique task title, so tests never clash with existing data or each other."""
    return "sel-" + uuid.uuid4().hex[:10]
