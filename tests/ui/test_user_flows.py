"""Selenium tests for the main user flows."""
from conftest import PASSWORD


def test_register_shows_an_empty_list(page, user):
    assert page.visible("current-user").text == user
    page.wait_for_summary("No tasks yet")


def test_log_in_and_out(page, user):
    page.log_out()
    page.log_in(user, PASSWORD)
    assert page.visible("current-user").text == user


def test_wrong_password_is_refused(page, user):
    page.log_out()
    page.log_in(user, "not-the-password")
    assert page.error_message() == "Wrong username or password"


def test_add_tasks_and_view_the_list(page, user):
    page.add_task("Write Dockerfile")
    page.add_task("Push to GitHub")
    assert page.task_titles() == ["Push to GitHub", "Write Dockerfile"]
    page.wait_for_summary("2 of 2 still to do")


def test_complete_a_task(page, user):
    page.add_task("Finish Module 6")
    page.toggle_task("Finish Module 6")
    page.wait_for_summary("0 of 1 still to do")
    assert "done" in page.row("Finish Module 6").get_attribute("class")


def test_delete_a_task(page, user):
    page.add_task("Delete me")
    page.delete_task("Delete me")
    page.wait_for_summary("No tasks yet")


def test_tasks_are_still_there_after_logging_in_again(page, user):
    """Proves the data reached the database, not just the browser."""
    page.add_task("Saved in PostgreSQL")
    page.log_out()
    page.log_in(user, PASSWORD)
    page.wait_for_summary("1 of 1 still to do")
    assert page.task_titles() == ["Saved in PostgreSQL"]


def test_html_in_a_task_is_shown_as_text(page, user):
    page.add_task("<b>bold</b><script>alert(1)</script>")
    assert page.task_titles() == ["<b>bold</b><script>alert(1)</script>"]
