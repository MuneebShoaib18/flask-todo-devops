# Shared by the other scripts. Loaded with "source", not run directly.
# shellcheck shell=bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."

if [[ ! -f .env ]]; then
  echo "No .env file. Run:  cp .env.example .env   then change the secrets." >&2
  exit 1
fi

# The image name Compose uses, for example saad/todo-backend:latest
image_of() {
  docker compose config --images | grep "/todo-$1:"
}

# Run a command in a throw-away Python container that can see this repository.
# It runs as you, so files it writes into reports/ are not owned by root.
python_container() {
  mkdir -p reports
  docker run --rm --user "$(id -u):$(id -g)" --env HOME=/tmp \
    --env PYTHONDONTWRITEBYTECODE=1 --volume "$PWD:/usr/src" "$@"
}
