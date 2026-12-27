#!/usr/bin/env bash
# Module 5: run the backend unit tests. Needs only Docker.
source "$(dirname "$0")/common.sh"

# shellcheck disable=SC2016  # $ signs are for the shell inside the container
python_container --workdir /usr/src/backend --env COVERAGE_FILE=/tmp/.coverage \
  python:3.13-slim sh -ec '
    python -m venv /tmp/venv
    /tmp/venv/bin/pip install --quiet --disable-pip-version-check -r requirements-dev.txt
    /tmp/venv/bin/pytest -p no:cacheprovider --cov=app --cov-report=term \
      --cov-report=xml:/usr/src/reports/coverage.xml
  '
