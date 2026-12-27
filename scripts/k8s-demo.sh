#!/usr/bin/env bash
# Module 3: show scaling, load balancing, self-healing and lasting data.
source "$(dirname "$0")/common.sh"
k() { kubectl --namespace todo "$@"; }

ask() { # one request from inside the cluster, through the backend Service
  k exec deployment/frontend --container nginx -- wget -q -O - "http://backend:5000/api/info"
}
db() {
  # shellcheck disable=SC2016  # the pod's own variables, not ours
  k exec db-0 -- sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -tAc "$1"' sh "$1"
}

echo "--- 1. Scaling: from 2 to 4 backend pods"
k scale deployment/backend --replicas=4
k rollout status deployment/backend --timeout=120s
k get pods --selector app=backend

echo "--- 2. Load balancing: 12 requests, and which pod answered"
for _ in $(seq 12); do ask; done | sort | uniq --count

echo "--- 3. Self-healing: delete one pod and watch Kubernetes replace it"
victim=$(k get pods --selector app=backend --output jsonpath='{.items[0].metadata.name}')
k delete pod "$victim" --wait=false
sleep 3
k rollout status deployment/backend --timeout=120s
k get pods --selector app=backend

echo "--- 4. Lasting data: delete the database pod and compare the user count"
before=$(db "SELECT count(*) FROM users")
k delete pod db-0
k wait --for=create pod/db-0 --timeout=60s
k wait --for=condition=Ready pod/db-0 --timeout=120s
after=$(db "SELECT count(*) FROM users")
echo "Users before: $before, after: $after"
[[ $before == "$after" ]]

echo "--- Back to 2 backend pods"
k scale deployment/backend --replicas=2
