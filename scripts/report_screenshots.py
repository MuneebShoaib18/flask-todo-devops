"""Take the screenshots for the project report.

Runs the real project and photographs it: python scripts/report_screenshots.py PART
PART is tests, monitoring, kubernetes, security or jenkins. The pictures go to reports/pictures.
"""
import html
import json
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from contextlib import contextmanager
from pathlib import Path

from playwright.sync_api import sync_playwright

PICTURES = Path("reports/pictures")
TERMINAL_STYLE = """
body { margin: 0 } pre { display: inline-block; min-width: 880px; margin: 0; padding: 16px 20px;
background: #14201c; color: #dfe8e4; font: 14px/1.5 "DejaVu Sans Mono", monospace }
b { color: #7fd1b9 }"""


def run(command, check=True):
    """Run a shell command, show its output in the log and return it."""
    result = subprocess.run(
        ["bash", "-c", command], capture_output=True, text=True, check=False
    )
    output = (result.stdout + result.stderr).rstrip()
    print(f"$ {command}\n{output}\n", flush=True)
    if check and result.returncode != 0:
        sys.exit(f"Failed: {command}")
    return re.sub(r"\x1b\[[0-9;]*m", "", output)


def wait_for(url, seconds=180):
    for _ in range(seconds // 2):
        try:
            with urllib.request.urlopen(url, timeout=5):
                return
        except (urllib.error.URLError, OSError):
            time.sleep(2)
    sys.exit(f"{url} did not answer")


class Camera:
    def __init__(self, browser):
        self.browser = browser

    def terminal(self, name, *steps):
        """Photograph commands with their real output, as (command, output)."""
        text = "\n\n".join(
            f"<b>$ {html.escape(command)}</b>\n{html.escape(output)}"
            for command, output in steps
        )
        page = self.browser.new_page(
            viewport={"width": 1700, "height": 900}, device_scale_factor=2
        )
        page.set_content(f"<style>{TERMINAL_STYLE}</style><pre>{text}</pre>")
        page.locator("pre").screenshot(path=PICTURES / f"{name}.png")
        page.close()

    def page(self, width=1280, height=800):
        context = self.browser.new_context(
            viewport={"width": width, "height": height}, device_scale_factor=1.5
        )
        return context.new_page()


def results(output, start="test session starts"):
    """Keep the test results and drop the download messages before them."""
    lines = output.splitlines()
    first = next((i for i, line in enumerate(lines) if start in line), 0)
    return "\n".join(lines[first:])


def shoot(page, name, url=None, wait=4):
    if url:
        page.goto(url)
    page.wait_for_timeout(wait * 1000)
    page.screenshot(path=PICTURES / f"{name}.png")


def use_the_app(page, url, name, username, tasks):
    """Register, add tasks, finish one, and photograph the page."""
    page.goto(url)
    page.get_by_role("button", name="Create an account").click()
    page.get_by_label("Username").fill(username)
    page.get_by_label("Password").fill("report-password")
    page.get_by_role("button", name="Create account").click()
    for task in tasks:
        page.get_by_label("New task").fill(task)
        page.get_by_role("button", name="Add task").click()
        page.get_by_text(task).wait_for()
    page.get_by_role("checkbox", name=tasks[0]).check()
    shoot(page, name, wait=1)


@contextmanager
def visitors(url):
    """Send steady traffic, so the graphs have something to show."""
    stop = threading.Event()

    def visit():
        while not stop.is_set():
            for path in ("/api/info", "/api/info", "/api/info", "/api/me"):
                try:
                    urllib.request.urlopen(url + path, timeout=3).close()
                except (urllib.error.URLError, OSError):
                    pass
            stop.wait(0.3)

    thread = threading.Thread(target=visit, daemon=True)
    thread.start()
    try:
        yield
    finally:
        stop.set()
        thread.join()


def tests(camera):
    for image in ("python:3.13-slim", "prom/prometheus:v3.16.0",
                  "selenium/standalone-chrome:4.55.0-20261212",
                  "mcr.microsoft.com/playwright/python:v1.66.1-noble"):
        run(f"docker pull --quiet {image}")

    command = "./scripts/unit-tests.sh"
    camera.terminal("unit-tests", (command, results(run(f"bash {command}"))))

    # Break the app on purpose, to show that a test notices.
    break_it = "sed -i 's/task.done = done/task.done = False/' backend/app/tasks.py"
    run(break_it)
    command = './scripts/unit-tests.sh; echo "exit code: $?"'
    broken = results(run(f"bash {command}"), "short test summary")
    camera.terminal("unit-tests-broken", (break_it, ""), (command, broken))
    run("git checkout -- backend/app/tasks.py")

    run("docker compose up --build --detach --wait")
    for suite in ("selenium", "pylenium", "playwright"):
        command = f"./scripts/ui-tests.sh {suite}"
        camera.terminal(suite, (command, results(run(f"bash {command}"))))
    shutil.copy("reports/selenium/passed-test_wrong_password_is_refused.png",
                PICTURES / "selenium-wrong-password.png")

    command = "curl -s http://localhost:5000/metrics | grep ^todo_http_requests_total"
    camera.terminal("metrics", (command, run(command)))
    command = ('docker run --rm -v "$PWD/monitoring/prometheus:/p" --entrypoint promtool '
               "prom/prometheus:v3.16.0 test rules /p/alerts_test.yml")
    camera.terminal("alert-rules", (command, run(command)))


def monitoring(camera):
    run("docker compose up --build --detach --wait")
    command = 'docker compose ps --format "table {{.Name}}\\t{{.Image}}\\t{{.Status}}"'
    camera.terminal("containers", (command, run(command)))

    page = camera.page(760, 640)
    shoot(page, "app-login", "http://localhost:8080", wait=2)
    use_the_app(page, "http://localhost:8080", "app-tasks", "muneeb",
                ["Write the Dockerfiles", "Deploy to Kubernetes", "Set up monitoring"])

    run("bash scripts/monitoring-up.sh")
    wait_for("http://localhost:9090/-/ready")
    wait_for("http://localhost:3000/api/health")
    dashboard = "http://localhost:3000/d/todo-app?kiosk&from=now-6m&to=now&refresh=10s"
    grafana = camera.page(1440, 1180)
    grafana.request.post("http://localhost:3000/login",
                         data={"user": "admin", "password": "admin"})
    prometheus = camera.page(1280, 900)

    with visitors("http://localhost:8080"):
        time.sleep(240)
        shoot(prometheus, "prometheus-targets", "http://localhost:9090/targets")
        shoot(grafana, "grafana-up", dashboard, wait=10)
        run("docker compose stop backend")
        time.sleep(75)
        shoot(prometheus, "prometheus-alert", "http://localhost:9090/alerts")
        shoot(grafana, "grafana-down", dashboard, wait=10)
        run("docker compose start backend")


def kubernetes(camera):
    run("docker compose build")
    run("minikube start --driver=docker")
    run("bash scripts/k8s-deploy.sh")
    time.sleep(45)  # the pods of the old version need 30 seconds to stop
    objects = "kubectl -n todo get pods,services"
    volume = ("kubectl -n todo get pvc -o custom-columns="
              "VOLUME:.metadata.name,STATUS:.status.phase,SIZE:.status.capacity.storage")
    camera.terminal("kubernetes-objects", (objects, run(objects)), (volume, run(volume)))

    forward = subprocess.Popen(
        ["kubectl", "-n", "todo", "port-forward", "service/frontend", "8081:80"]
    )
    wait_for("http://localhost:8081")
    use_the_app(camera.page(760, 640), "http://localhost:8081", "kubernetes-app",
                "muneeb", ["Scale the backend", "Delete a pod", "Restart the database"])
    forward.terminate()

    command = "./scripts/k8s-demo.sh"
    output = run("bash scripts/k8s-demo.sh")
    parts = re.split(r"^(?=--- )", output, flags=re.MULTILINE)
    scaling, balancing, healing, data = parts[1:5]
    camera.terminal("kubernetes-scaling", (command, (scaling + balancing).rstrip()))
    camera.terminal("kubernetes-healing", (command, healing.rstrip()))
    camera.terminal("kubernetes-data", (command, data.rstrip()))


def security(camera):
    run("bash scripts/unit-tests.sh")
    run("bash scripts/sonar-scan.sh", check=False)
    # This throw-away server may show its report without a login.
    run("curl --silent --fail --user admin:admin --request POST --data "
        "'key=sonar.forceAuthentication&value=false' "
        "http://localhost:9000/api/settings/set")
    server, project = "http://localhost:9000", "flask-todo-devops"
    page = camera.page(1360, 860)
    shoot(page, "sonarqube", f"{server}/dashboard?id={project}&codeScope=overall", wait=10)
    shoot(page, "sonarqube-issues", f"{server}/project/issues?id={project}", wait=10)

    run("docker compose build")
    command = ("bash scripts/trivy-scan.sh 2>&1 | grep -E '^(=== |Total|FAILED)|scan/.*│'; "
               'echo "exit code: ${PIPESTATUS[0]}"')
    camera.terminal("trivy", (command, run(command)))


def jenkins(camera):
    run("minikube start --driver=docker")
    server = "http://localhost:8082"
    build = f"{server}/job/flask-todo-devops/1"
    process = subprocess.Popen(["bash", "scripts/jenkins-up.sh"])
    try:
        wait_for(server, seconds=600)
        wait_for(f"{build}/api/json", seconds=120)
        result = None
        while result is None:
            time.sleep(10)
            with urllib.request.urlopen(f"{build}/api/json", timeout=30) as response:
                result = json.load(response)["result"]
        run(f"curl --silent {build}/consoleText")
        page = camera.page(1360, 860)
        shoot(page, "jenkins-build", build, wait=6)
        shoot(page, "jenkins-stages", f"{build}/stages/", wait=10)
        if result != "SUCCESS":
            sys.exit(f"The Jenkins build ended with {result}")
    finally:
        process.terminate()


def main():
    parts = {"tests": tests, "monitoring": monitoring, "kubernetes": kubernetes,
             "security": security, "jenkins": jenkins}
    PICTURES.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        parts[sys.argv[1]](Camera(browser))
        browser.close()
    print(json.dumps(sorted(p.name for p in PICTURES.glob("*.png")), indent=2))


if __name__ == "__main__":
    main()
