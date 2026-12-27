#!/usr/bin/env bash
# Module 7: start monitoring on this computer. Start the app first.
source "$(dirname "$0")/common.sh"

docker compose --file monitoring/docker-compose.yml \
  --file monitoring/docker-compose.exporters.yml \
  --file monitoring/docker-compose.local.yml up --detach

echo "Grafana:    http://localhost:3000  (admin / admin, then choose a new password)"
echo "Prometheus: http://localhost:9090/targets"
echo "To see an alert fire: docker compose stop backend, wait a minute, then open"
echo "http://localhost:9090/alerts. Undo it with: docker compose start backend"
