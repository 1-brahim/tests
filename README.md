# Task Manager – Selenium Tests

Automated end-to-end tests (Python, pytest, Selenium, **headless Chrome**) for the
[Task Manager](https://github.com/iberahim-shoaib/task-manager) web application (Flask + MySQL).

The Jenkins pipeline of the application repository clones this repository, builds the
Docker image below and runs the tests in a container against the freshly deployed app.

## Test cases (23)

| # | Test | What it checks |
|---|------|----------------|
| 1 | home page loads | page title and main heading |
| 2 | add form fields | title, description, priority, due date and Add Task button are present |
| 3 | priority default | Medium is preselected; options are Low/Medium/High |
| 4 | add task (title only) | task appears with defaults: no description, Medium, no due date, Pending |
| 5 | add task (all fields) | description, High priority and due date are saved and shown |
| 6 | task counter | "Tasks (N)" increases by one |
| 7 | ordering | newest task is listed first |
| 8 | persistence | task is stored in MySQL and still shown after reload |
| 9 | empty title | browser validation blocks submission; no task created |
| 10 | title length | title input is limited to 200 characters |
| 11 | whitespace title | server rejects a title made of spaces |
| 12 | search | search by title finds exactly the matching task |
| 13 | search, no match | "No tasks found" message |
| 14 | clear filters | link resets the search |
| 15 | mark complete | status Completed, title struck through, button becomes Mark Pending |
| 16 | mark pending | completed task can be set back to Pending |
| 17 | status filter | Completed / Pending filters separate tasks correctly |
| 18 | edit page | form is prefilled with the task's data |
| 19 | edit task | changed title, priority and due date are saved |
| 20 | back link | edit page links back to the task list |
| 21 | missing task | editing a non-existent task returns 404 |
| 22 | cancel delete | dismissing the confirm dialog keeps the task |
| 23 | confirm delete | accepting the confirm dialog removes the task |

## Run with Docker

```bash
docker build -t task-manager-selenium-tests .
# APP_URL = address of the running application as seen from the container
docker run --rm --network taskmanager_default -e APP_URL=http://web:5000 \
  -v "$PWD/results:/tests/results" task-manager-selenium-tests
```

Results: `results/junit.xml` (JUnit XML for Jenkins) and `results/pytest-output.txt`.

## Run locally

```bash
pip install -r requirements.txt
APP_URL=http://<server>:8082 pytest
```
