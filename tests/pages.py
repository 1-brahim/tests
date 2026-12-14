"""Small helpers (page-object style) for the Task Manager UI."""
import re
from urllib.parse import urlencode

from selenium.common.exceptions import (NoSuchElementException,
                                        StaleElementReferenceException,
                                        WebDriverException)
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait

TIMEOUT = 10


def wait(driver, timeout=TIMEOUT):
    return WebDriverWait(driver, timeout)


def open_home(driver, base_url, **params):
    url = base_url + "/"
    if params:
        url += "?" + urlencode(params)
    driver.get(url)
    wait(driver).until(EC.presence_of_element_located((By.TAG_NAME, "h1")))


def add_form(driver):
    return driver.find_element(By.XPATH, "//form[@method='POST' and @action='/']")


def search_form(driver):
    return driver.find_element(By.XPATH, "//form[@method='GET' and @action='/']")


def set_date(driver, element, iso_date):
    """Date inputs are locale dependent; set the ISO value directly."""
    driver.execute_script("arguments[0].value = arguments[1];", element, iso_date)


def mark_page(driver):
    """Tag the current document so we can tell when the browser has loaded a new one."""
    driver.execute_script("window.__seleniumMarker = true;")


def wait_for_new_page(driver):
    """Wait until the tagged document is replaced and the new one has fully loaded.

    While Chrome swaps documents, WebDriver calls can fail with transient errors
    (stale element, 'node does not belong to the document'); those are retried.
    """
    def loaded(d):
        try:
            return d.execute_script(
                "return !window.__seleniumMarker && document.readyState === 'complete';")
        except WebDriverException:
            return False
    wait(driver).until(loaded)


def click_and_wait(driver, element):
    """Click something that submits a form / follows a link, then wait for the new page."""
    mark_page(driver)
    element.click()
    wait_for_new_page(driver)


def submit_and_wait(driver, form, button_text):
    click_and_wait(driver,
                   form.find_element(By.XPATH, f".//button[normalize-space()='{button_text}']"))


def add_task(driver, base_url, title, description="", priority=None, due_date=None):
    open_home(driver, base_url)
    form = add_form(driver)
    form.find_element(By.NAME, "title").send_keys(title)
    if description:
        form.find_element(By.NAME, "description").send_keys(description)
    if priority:
        Select(form.find_element(By.NAME, "priority")).select_by_visible_text(priority)
    if due_date:
        set_date(driver, form.find_element(By.NAME, "due_date"), due_date)
    submit_and_wait(driver, form, "Add Task")


def search(driver, base_url, text="", status=None):
    open_home(driver, base_url)
    form = search_form(driver)
    box = form.find_element(By.NAME, "q")
    box.clear()
    box.send_keys(text)
    if status:
        Select(form.find_element(By.NAME, "status")).select_by_value(status)
    submit_and_wait(driver, form, "Search and Filter")


def task_card(driver, title):
    """Return the task <section> whose heading is exactly `title`, or None."""
    try:
        return driver.find_element(
            By.XPATH, f"//section[contains(@class,'task')][h3[normalize-space()='{title}']]")
    except NoSuchElementException:
        return None


def card_text(card, label):
    """Text of the paragraph that starts with e.g. 'Priority:' inside a task card."""
    para = card.find_element(By.XPATH, f".//p[starts-with(normalize-space(), '{label}:')]")
    return para.text.split(":", 1)[1].strip()


def task_status(driver, title):
    """'Pending' / 'Completed' for a task, or None while the page is (re)loading."""
    try:
        card = task_card(driver, title)
        return card_text(card, "Status") if card is not None else None
    except WebDriverException:   # includes NoSuchElement / StaleElementReference
        return None


def task_count(driver):
    heading = driver.find_element(By.XPATH, "//h2[starts-with(normalize-space(), 'Tasks (')]")
    return int(re.search(r"\((\d+)\)", heading.text).group(1))


def click_card_button(driver, title, button_text):
    card = task_card(driver, title)
    click_and_wait(driver,
                   card.find_element(By.XPATH, f".//button[normalize-space()='{button_text}']"))


def delete_task(driver, base_url, title, accept=True):
    """Click Delete on a task and accept or dismiss the browser's confirm() dialog."""
    search(driver, base_url, title)
    card = task_card(driver, title)
    mark_page(driver)
    card.find_element(By.XPATH, ".//button[normalize-space()='Delete']").click()
    alert = wait(driver, 5).until(EC.alert_is_present())
    if accept:
        alert.accept()
        wait_for_new_page(driver)   # the form posted and the page reloaded
    else:
        alert.dismiss()


TEST_TITLE = re.compile(r"^sel-[0-9a-f]{10}(-\w+)?$")


def delete_test_tasks(driver, base_url):
    """Remove every task created by this test suite (titles 'sel-<10 hex>...')."""
    open_home(driver, base_url, q="sel-")
    ids = []
    for card in driver.find_elements(By.XPATH, "//section[contains(@class,'task')]"):
        if TEST_TITLE.match(card.find_element(By.TAG_NAME, "h3").text.strip()):
            href = card.find_element(By.LINK_TEXT, "Edit").get_attribute("href")
            ids.append(int(re.search(r"/tasks/(\d+)/edit", href).group(1)))
    for task_id in ids:
        driver.execute_script(
            "return fetch(arguments[0], {method: 'POST', redirect: 'manual'}).then(r => r.status);",
            f"{base_url}/tasks/{task_id}/delete")
    return len(ids)
