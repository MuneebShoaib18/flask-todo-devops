#!/usr/bin/env bash
# Module 3: deploy to Minikube. Run "minikube start" and "docker compose build" first.
source "$(dirname "$0")/common.sh"

# Minikube has its own image store, so copy the images we built into it.
for name in backend frontend; do
  docker tag "$(image_of "$name")" "todo-$name:k8s"
  minikube image load --overwrite=true "todo-$name:k8s"
done

# Create the Secret file once, with random values. Git ignores it.
if [[ ! -f k8s/secret.yaml ]]; then
  sed --expression "s/REPLACE_DB_PASSWORD/$(openssl rand -hex 24)/" \
    --expression "s/REPLACE_SECRET_KEY/$(openssl rand -hex 24)/" \
    k8s/secret.yaml.example >k8s/secret.yaml
fi

kubectl apply --kustomize k8s
# The tag never changes, so restart the pods to pick up a rebuilt image.
kubectl --namespace todo rollout restart deployment/backend deployment/frontend
kubectl --namespace todo rollout status statefulset/db --timeout=180s
kubectl --namespace todo rollout status deployment/backend --timeout=180s
kubectl --namespace todo rollout status deployment/frontend --timeout=180s
kubectl --namespace todo get pods,services,pvc
echo
echo "Open the app:  kubectl -n todo port-forward service/frontend 8081:80"
echo "               then visit http://localhost:8081"
