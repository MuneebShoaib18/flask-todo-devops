#!/usr/bin/env bash
# Module 6: UI tests against the running stack (docker compose up first).
#   ./scripts/ui-tests.sh             Selenium: every main user flow
#   ./scripts/ui-tests.sh pylenium    smoke test
#   ./scripts/ui-tests.sh playwright  one full user flow
# A failed test makes this script fail, and that stops the pipeline.
source "$(dirname "$0")/common.sh"

suite=${1:-selenium}
common_args=(--network todo-net --env BASE_URL=http://frontend:8080)
# "--break-system-packages" is safe here: the container is deleted afterwards.
run_tests='
  python3 -m pip install --user --break-system-packages --quiet \
    --disable-pip-version-check --no-warn-script-location -r requirements.txt
  python3 -m pytest -p no:cacheprovider'

case $suite in
  selenium | pylenium)
    folder=$([[ $suite == selenium ]] && echo ui || echo pylenium)
    docker rm --force todo-selenium >/dev/null 2>&1 || true
    trap 'docker rm --force todo-selenium >/dev/null' EXIT
    docker run --detach --name todo-selenium --network todo-net --shm-size 2g \
      selenium/standalone-chrome:4.55.0-20261212 >/dev/null
    python_container "${common_args[@]}" --workdir "/usr/src/tests/$folder" \
      --env SELENIUM_REMOTE_URL=http://todo-selenium:4444 \
      --env REPORT_DIR=/usr/src/reports/selenium \
      python:3.13-slim sh -ec "
        python /usr/src/scripts/wait_for_url.py http://todo-selenium:4444/status
        $run_tests"
    ;;
  playwright)
    python_container "${common_args[@]}" --workdir /usr/src/tests/playwright --ipc host \
      mcr.microsoft.com/playwright/python:v1.66.1-noble sh -ec "
        $run_tests --disable-warnings --screenshot only-on-failure --output /usr/src/reports/playwright"
    ;;
  *)
    echo "Unknown suite: $suite (use selenium, pylenium or playwright)" >&2
    exit 2
    ;;
esac
