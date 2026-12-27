#!/usr/bin/env bash
# Module 8: check the source code with SonarQube.
# Starts a local SonarQube server, scans, then fails on BLOCKER or CRITICAL
# issues. Afterwards open http://localhost:9000 (first login: admin / admin).
# If you changed the admin password:  SONAR_PASSWORD=... ./scripts/sonar-scan.sh
source "$(dirname "$0")/common.sh"

server=http://localhost:9000
login=admin:${SONAR_PASSWORD:-admin}
project=flask-todo-devops

docker compose --file sonarqube/docker-compose.yml up --detach

echo "Waiting for SonarQube to start (1-3 minutes the first time)..."
for _ in $(seq 60); do
  if curl --silent "$server/api/system/status" | grep --quiet '"status":"UP"'; then
    ready=yes
    break
  fi
  sleep 5
done
if [[ -z ${ready:-} ]]; then
  echo "SonarQube did not start. See: docker logs sonarqube" >&2
  exit 1
fi

# A one-time access token for this scan, so no password reaches the scanner.
response=$(curl --silent --show-error --user "$login" --request POST \
  --data "name=scan-$(date +%s)-$RANDOM" "$server/api/user_tokens/generate")
SONAR_TOKEN=$(sed --quiet 's/.*"token":"\([^"]*\)".*/\1/p' <<<"$response")
if [[ -z $SONAR_TOKEN ]]; then
  echo "Could not log in to SonarQube. Set SONAR_PASSWORD if you changed it." >&2
  exit 1
fi
export SONAR_TOKEN

# qualitygate.wait also makes the scanner fail if the quality gate is red.
docker run --rm --network sonar-net --env SONAR_TOKEN \
  --env SONAR_HOST_URL=http://sonarqube:9000 --volume "$PWD:/usr/src:ro" \
  sonarsource/sonar-scanner-cli:12 -Dsonar.qualitygate.wait=true

mkdir -p reports
curl --silent --show-error --fail --user "$SONAR_TOKEN:" --output reports/sonar-issues.json \
  "$server/api/issues/search?components=$project&resolved=false&severities=BLOCKER,CRITICAL"
count=$(sed --quiet 's/.*"paging":{[^}]*"total":\([0-9]*\).*/\1/p' reports/sonar-issues.json)
echo "BLOCKER and CRITICAL issues: ${count:-unknown}"
if [[ $count != 0 ]]; then
  # One line per issue: rule, file, line and what is wrong.
  tr --delete '\n' <reports/sonar-issues.json | sed 's/{"key":/\n&/g' |
    sed --quiet 's/.*"rule":"\([^"]*\)".*"component":"[^:]*:\([^"]*\)".*"line":\([0-9]*\).*"message":"\([^"]*\)".*/  \1  \2:\3  \4/p'
  echo "FAILED: fix the issues listed at $server/project/issues?id=$project" >&2
  exit 1
fi
