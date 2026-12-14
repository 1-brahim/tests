"""Selenium end-to-end tests for the Task Manager web application (Flask + MySQL).

Every test runs in headless Chrome against the deployed application (APP_URL).
"""
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select

from pages import (add_form, add_task, card_text, click_and_wait, click_card_button,
                   delete_task,
                   open_home, search, set_date, submit_and_wait, task_card,
                   task_count, task_status, wait)


# ---------------------------------------------------------------- page structure

def test_01_home_page_loads(driver, base_url):
    open_home(driver, base_url)
    assert driver.title == "Task Manager"
    assert driver.find_element(By.TAG_NAME, "h1").text == "My Task Manager"


def test_02_add_task_form_has_all_fields(driver, base_url):
    open_home(driver, base_url)
    form = add_form(driver)
    for name in ("title", "description", "priority", "due_date"):
        assert form.find_element(By.NAME, name).is_displayed(), f"missing field {name}"
    assert form.find_element(By.XPATH, ".//button[normalize-space()='Add Task']").is_enabled()


def test_03_priority_defaults_to_medium_with_three_options(driver, base_url):
    open_home(driver, base_url)
    priority = Select(add_form(driver).find_element(By.NAME, "priority"))
    assert priority.first_selected_option.text == "Medium"
    assert [o.text for o in priority.options] == ["Low", "Medium", "High"]


# ---------------------------------------------------------------- creating tasks

def test_04_add_task_with_title_only(driver, base_url, unique):
    add_task(driver, base_url, unique)
    card = task_card(driver, unique)
    assert card is not None, "new task not shown in the list"
    assert card.find_element(By.XPATH, ".//p[1]").text == "No description"
    assert card_text(card, "Priority") == "Medium"
    assert card_text(card, "Due date") == "Not set"
    assert card_text(card, "Status") == "Pending"


def test_05_add_task_with_all_fields(driver, base_url, unique):
    add_task(driver, base_url, unique, description="Write the Selenium report",
             priority="High", due_date="2026-12-31")
    card = task_card(driver, unique)
    assert card is not None
    assert "Write the Selenium report" in card.text
    assert card_text(card, "Priority") == "High"
    assert card_text(card, "Due date") == "2026-12-31"


def test_06_task_counter_increases_after_adding(driver, base_url, unique):
    open_home(driver, base_url)
    before = task_count(driver)
    add_task(driver, base_url, unique)
    assert task_count(driver) == before + 1


def test_07_new_tasks_appear_first(driver, base_url, unique):
    add_task(driver, base_url, unique + "-a")
    add_task(driver, base_url, unique + "-b")
    first_heading = driver.find_element(By.XPATH, "(//section[contains(@class,'task')]/h3)[1]")
    assert first_heading.text.strip() == unique + "-b"


def test_08_task_is_saved_in_database_and_survives_reload(driver, base_url, unique):
    add_task(driver, base_url, unique, description="persisted in MySQL")
    driver.delete_all_cookies()
    driver.refresh()
    open_home(driver, base_url)
    card = task_card(driver, unique)
    assert card is not None and "persisted in MySQL" in card.text


# ---------------------------------------------------------------- validation

def test_09_empty_title_is_blocked_by_browser(driver, base_url):
    open_home(driver, base_url)
    before = task_count(driver)
    form = add_form(driver)
    title = form.find_element(By.NAME, "title")
    form.find_element(By.XPATH, ".//button[normalize-space()='Add Task']").click()
    assert driver.execute_script("return arguments[0].validity.valueMissing;", title)
    assert task_count(driver) == before, "a task was created without a title"


def test_10_title_is_limited_to_200_characters(driver, base_url):
    open_home(driver, base_url)
    title = add_form(driver).find_element(By.NAME, "title")
    assert title.get_attribute("maxlength") == "200"
    title.send_keys("x" * 250)
    assert len(title.get_attribute("value")) == 200


def test_11_server_rejects_whitespace_only_title(driver, base_url):
    open_home(driver, base_url)
    form = add_form(driver)
    form.find_element(By.NAME, "title").send_keys("     ")   # passes HTML 'required'
    submit_and_wait(driver, form, "Add Task")
    assert "Title is required" in driver.find_element(By.TAG_NAME, "body").text


# ---------------------------------------------------------------- search and filters

def test_12_search_finds_matching_task(driver, base_url, unique):
    add_task(driver, base_url, unique)
    search(driver, base_url, unique)
    assert task_card(driver, unique) is not None
    assert task_count(driver) == 1
    assert driver.find_element(By.NAME, "q").get_attribute("value") == unique


def test_13_search_without_matches_shows_message(driver, base_url, unique):
    search(driver, base_url, unique + "-does-not-exist")
    assert task_count(driver) == 0
    assert "No tasks found" in driver.find_element(By.TAG_NAME, "body").text


def test_14_clear_filters_link_resets_search(driver, base_url, unique):
    search(driver, base_url, unique + "-nothing")
    click_and_wait(driver, driver.find_element(By.LINK_TEXT, "Clear filters"))
    wait(driver).until(lambda d: d.current_url.rstrip("/") == base_url)
    assert driver.find_element(By.NAME, "q").get_attribute("value") == ""


# ---------------------------------------------------------------- completing tasks

def test_15_mark_task_complete(driver, base_url, unique):
    add_task(driver, base_url, unique)
    click_card_button(driver, unique, "Mark Complete")
    wait(driver).until(lambda d: task_status(d, unique) == "Completed")
    card = task_card(driver, unique)
    assert "completed" in card.find_element(By.TAG_NAME, "h3").get_attribute("class")
    assert card.find_element(By.XPATH, ".//button[normalize-space()='Mark Pending']")


def test_16_mark_completed_task_as_pending_again(driver, base_url, unique):
    add_task(driver, base_url, unique)
    click_card_button(driver, unique, "Mark Complete")
    wait(driver).until(lambda d: task_status(d, unique) == "Completed")
    click_card_button(driver, unique, "Mark Pending")
    wait(driver).until(lambda d: task_status(d, unique) == "Pending")


def test_17_status_filter_separates_pending_and_completed(driver, base_url, unique):
    done, todo = unique + "-done", unique + "-todo"
    add_task(driver, base_url, done)
    click_card_button(driver, done, "Mark Complete")
    wait(driver).until(lambda d: task_status(d, done) == "Completed")
    add_task(driver, base_url, todo)

    search(driver, base_url, unique, status="completed")
    assert task_card(driver, done) is not None and task_card(driver, todo) is None

    search(driver, base_url, unique, status="pending")
    assert task_card(driver, todo) is not None and task_card(driver, done) is None


# ---------------------------------------------------------------- editing tasks

def test_18_edit_page_is_prefilled_with_task_data(driver, base_url, unique):
    add_task(driver, base_url, unique, description="original text",
             priority="Low", due_date="2026-11-30")
    click_and_wait(driver, task_card(driver, unique).find_element(By.LINK_TEXT, "Edit"))
    wait(driver).until(lambda d: d.title == "Edit Task")
    assert driver.find_element(By.NAME, "title").get_attribute("value") == unique
    assert driver.find_element(By.NAME, "description").get_attribute("value") == "original text"
    assert Select(driver.find_element(By.NAME, "priority")).first_selected_option.text == "Low"
    assert driver.find_element(By.NAME, "due_date").get_attribute("value") == "2026-11-30"


def test_19_edit_task_saves_changes(driver, base_url, unique):
    add_task(driver, base_url, unique)
    click_and_wait(driver, task_card(driver, unique).find_element(By.LINK_TEXT, "Edit"))
    wait(driver).until(lambda d: d.title == "Edit Task")
    new_title = unique + "-edited"
    title = driver.find_element(By.NAME, "title")
    title.clear()
    title.send_keys(new_title)
    Select(driver.find_element(By.NAME, "priority")).select_by_visible_text("High")
    set_date(driver, driver.find_element(By.NAME, "due_date"), "2027-01-15")
    submit_and_wait(driver, driver.find_element(By.TAG_NAME, "form"), "Save Changes")

    card = task_card(driver, new_title)
    assert card is not None and task_card(driver, unique) is None
    assert card_text(card, "Priority") == "High"
    assert card_text(card, "Due date") == "2027-01-15"


def test_20_back_link_on_edit_page_returns_home(driver, base_url, unique):
    add_task(driver, base_url, unique)
    click_and_wait(driver, task_card(driver, unique).find_element(By.LINK_TEXT, "Edit"))
    wait(driver).until(lambda d: d.title == "Edit Task")
    click_and_wait(driver, driver.find_element(By.LINK_TEXT, "Back to Task Manager"))
    wait(driver).until(lambda d: d.title == "Task Manager")


def test_21_editing_missing_task_returns_404(driver, base_url):
    driver.get(base_url + "/tasks/999999999/edit")
    assert "Not Found" in driver.find_element(By.TAG_NAME, "body").text


# ---------------------------------------------------------------- deleting tasks

def test_22_cancel_delete_keeps_task(driver, base_url, unique):
    add_task(driver, base_url, unique)
    delete_task(driver, base_url, unique, accept=False)
    open_home(driver, base_url)
    assert task_card(driver, unique) is not None


def test_23_confirm_delete_removes_task(driver, base_url, unique):
    add_task(driver, base_url, unique)
    delete_task(driver, base_url, unique, accept=True)
    search(driver, base_url, unique)
    assert task_card(driver, unique) is None
    assert task_count(driver) == 0
