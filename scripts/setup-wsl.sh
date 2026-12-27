#!/usr/bin/env bash
# One-time set-up for Ubuntu on WSL2: installs the tools this project needs.
# Docker itself comes from Docker Desktop. Safe to run again: tools you already
# have are skipped.
set -euo pipefail

have() { command -v "$1" >/dev/null; }
work=$(mktemp -d)
cd "$work"

sudo apt-get update
sudo apt-get install --yes curl gnupg lsb-release openssl pipx unzip

if ! have kubectl; then
  version=$(curl -fsSL https://dl.k8s.io/release/stable.txt)
  curl -fsSLO "https://dl.k8s.io/release/$version/bin/linux/amd64/kubectl"
  sudo install -m 755 kubectl /usr/local/bin/kubectl
fi

if ! have minikube; then
  curl -fsSLO https://storage.googleapis.com/minikube/releases/latest/minikube-linux-amd64
  sudo install -m 755 minikube-linux-amd64 /usr/local/bin/minikube
fi

if ! have terraform; then
  keyring=/usr/share/keyrings/hashicorp-archive-keyring.gpg
  curl -fsSL https://apt.releases.hashicorp.com/gpg | sudo gpg --yes --dearmor -o "$keyring"
  echo "deb [signed-by=$keyring] https://apt.releases.hashicorp.com $(lsb_release -cs) main" |
    sudo tee /etc/apt/sources.list.d/hashicorp.list
  sudo apt-get update
  sudo apt-get install --yes terraform
fi

if ! have aws; then
  curl -fsSL https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip -o aws.zip
  unzip -q aws.zip
  sudo ./aws/install
fi

if ! have ansible-playbook; then
  pipx install --include-deps ansible
  pipx ensurepath
fi

echo
echo "Done. Close this terminal, open a new one, then check:"
echo "  docker version && kubectl version --client && minikube version"
echo "  terraform version && ansible --version && aws --version"
