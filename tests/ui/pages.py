"""Page object: the only file that knows the HTML ids.

If the page layout changes, only this file needs editing, not every test.
"""
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as ec
from selenium.webdriver.support.ui import WebDriverWait


class TodoPage:
    def __init__(self, driver, base_url):
        self.driver = driver
        self.base_url = base_url
        self.wait = WebDriverWait(driver, 10)

    # --- helpers -----------------------------------------------------------
    def visible(self, element_id):
        return self.wait.until(ec.visibility_of_element_located((By.ID, element_id)))

    def click(self, element_id):
        self.wait.until(ec.element_to_be_clickable((By.ID, element_id))).click()

    def fill(self, element_id, text):
        box = self.visible(element_id)
        box.clear()
        box.send_keys(text)

    # --- actions -----------------------------------------------------------
    def open(self):
        self.driver.get(self.base_url)
        return self

    def register(self, username, password):
        self.click("switch-mode")
        self.fill("username", username)
        self.fill("password", password)
        self.click("auth-submit")
        self.visible("tasks-view")

    def log_in(self, username, password):
        self.fill("username", username)
        self.fill("password", password)
        self.click("auth-submit")

    def log_out(self):
        self.click("logout")
        self.visible("auth-view")

    def add_task(self, title):
        self.fill("task-title", title)
        self.click("add-task")
        self.wait.until(lambda _driver: title in self.task_titles())

    def toggle_task(self, title):
        self.row(title).find_element(By.CSS_SELECTOR, "input").click()

    def delete_task(self, title):
        self.row(title).find_element(By.TAG_NAME, "button").click()
        self.wait.until(lambda _driver: title not in self.task_titles())

    # --- what the user can see ---------------------------------------------
    def row(self, title):
        for row in self.driver.find_elements(By.CSS_SELECTOR, "#task-list li"):
            if row.find_element(By.TAG_NAME, "label").text == title:
                return row
        raise AssertionError(f"No task called {title!r} on the page")

    def task_titles(self):
        # Read in one step: the list is redrawn after every change, and reading
        # row by row could hit a row that has just been replaced.
        return self.driver.execute_script(
            "return [...document.querySelectorAll('#task-list label')]"
            ".map(label => label.textContent)"
        )

    def wait_for_summary(self, text):
        self.wait.until(ec.text_to_be_present_in_element((By.ID, "summary"), text))

    def error_message(self):
        return self.visible("message").text
