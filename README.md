# Flask To-Do: a complete DevOps setup

A small to-do web app in three tiers, with everything needed to test, scan, ship and watch it.

![Architecture diagram](docs/architecture.svg)

| Tier | Folder | Technology |
| --- | --- | --- |
| Presentation | `frontend/` | HTML, CSS and JavaScript, served by nginx |
| Application | `backend/` | Python, Flask and gunicorn |
| Data | official image | PostgreSQL 17 |

| Module | Tools | Where |
| --- | --- | --- |
| 1. Version control | Git, GitHub | this repository |
| 2. Containers | Docker, Docker Hub, EC2, ECS | `*/Dockerfile`, `docker-compose.yml`, `terraform/ecs/` |
| 3. Orchestration | Kubernetes, Minikube | `k8s/` |
| 4. Automation | Terraform, Ansible | `terraform/ec2/`, `ansible/` |
| 5. CI/CD | GitHub Actions, Jenkins | `.github/workflows/ci-cd.yml`, `Jenkinsfile` |
| 6. Testing | Selenium, Pylenium, Playwright | `tests/` |
| 7. Monitoring | Prometheus, Grafana | `monitoring/` |
| 8. DevSecOps | SonarQube, Trivy | `scripts/sonar-scan.sh`, `scripts/trivy-scan.sh` |

## Quick start

You need Docker with Compose, and nothing else.

```bash
cp .env.example .env          # then change the two secrets inside
docker compose up --build -d
```

Open <http://localhost:8080>. Stop it with `docker compose down` (add `-v` to delete the data too).

## Set up a Windows laptop (once)

1. Install Docker Desktop. In **Settings > Resources > WSL integration**, turn on your Ubuntu.
2. Open Ubuntu and keep the project in the Linux home folder (`~`), not under `/mnt/c`. Ansible ignores its settings there, and Docker is much slower.
3. In the project folder, run `chmod +x scripts/*.sh`. Unzipping with Windows removes this permission.
4. Run `./scripts/setup-wsl.sh`, then open a new terminal.

SonarQube and Minikube each need about 2 GB of memory. On an 8 GB laptop, run one at a time.

## Module 1: Git and GitHub

Create an empty repository on GitHub, then:

```bash
git init -b main
git add .
git status                    # check that .env is NOT in the list
git commit -m "Add three-tier To-Do application"
git remote add origin https://github.com/YOUR_NAME/flask-todo-devops.git
git push -u origin main
git switch -c dev && git push -u origin dev
```

How we work:

| Branch | Purpose |
| --- | --- |
| `main` | Always works. Every merge is deployed. |
| `dev` | Finished features come together here. |
| `feature/...` | One piece of work, merged into `dev` by pull request. |

```bash
git switch dev && git switch -c feature/due-dates
# edit, then:
git add -A && git commit -m "Add due dates to tasks"
git push -u origin feature/due-dates      # then open a pull request on GitHub
```

Protect `main` in **Settings > Rules > Rulesets**: require a pull request, one approval and passing checks.

## Module 2: Docker

```bash
docker compose build
docker compose ps             # three containers, all "healthy"
```

To push the images, set `DOCKERHUB_USER` in `.env`, then:

```bash
docker login
docker compose build && docker compose push backend frontend
```

**On EC2:** see Module 4. **On ECS (optional):** needs the pushed images, and an AWS user that may manage ECS, IAM, SSM, CloudWatch Logs and EC2 security groups.

```bash
cd terraform/ecs
terraform init
terraform apply -var dockerhub_user=YOUR_NAME
terraform destroy -var dockerhub_user=YOUR_NAME     # straight after the demo
```

Fargate is billed by the second while it runs.

## Module 3: Kubernetes

```bash
minikube start --driver=docker
docker compose build
./scripts/k8s-deploy.sh       # Deployments, Services, ConfigMap, Secret, volume
./scripts/k8s-demo.sh         # scaling, load balancing, self-healing, lasting data
kubectl -n todo port-forward service/frontend 8081:80
```

Open <http://localhost:8081>. The page footer shows which pod answered.

## Module 4: Terraform and Ansible

**1. Sign in to AWS.** Create an IAM user with the `AmazonEC2FullAccess` policy (do not use root), create an access key for it, then:

```bash
aws configure                 # region: ap-south-1
aws sts get-caller-identity   # shows the user you just made
```

Or skip the keys: open **CloudShell** in the AWS Console. It is a terminal that is already signed in. Install Terraform and Ansible in it, clone this repository and carry on below.

**2. Create the servers.** This uses Free Tier credit, or costs money if you have none.

```bash
ssh-keygen -t ed25519 -f ~/.ssh/todo_key -N ""
cd terraform/ec2
echo "admin_cidr = \"$(curl -s https://checkip.amazonaws.com)/32\"" > terraform.tfvars
terraform init
terraform plan                # read what it will create
terraform apply
```

**3. Set them up and deploy.** Terraform has already written the server addresses to `ansible/inventory.ini`. The images must be on Docker Hub (Module 2).

```bash
cd ../../ansible
ansible all -m ping
ansible-playbook site.yml -e dockerhub_user=YOUR_NAME
ansible-playbook site.yml -e dockerhub_user=YOUR_NAME     # again: changed=0
```

`terraform -chdir=../terraform/ec2 output` prints the website, Grafana and Prometheus addresses.

**4. Delete everything after the demo**, so it stops costing money:

```bash
terraform -chdir=../terraform/ec2 destroy
```

If SSH or Grafana stops answering, your home IP has probably changed. Repeat the `echo "admin_cidr...` line and `terraform apply`.

## Module 5: CI/CD

**GitHub Actions** starts by itself on every push and pull request. Tests, scans and the Minikube deployment need no settings. To also push and deploy, add these in **Settings > Secrets and variables > Actions**:

| Kind | Name | Value |
| --- | --- | --- |
| Variable | `DOCKERHUB_USER` | your Docker Hub name |
| Secret | `DOCKERHUB_TOKEN` | a Docker Hub access token with read and write access |
| Variable | `AWS_DEPLOY_ROLE` | `terraform output -raw deploy_role` (see below) |

No AWS key and no SSH key is stored on GitHub. The pipeline proves to AWS that it runs on the `main` branch of this repository, and gets a pass for one hour. Terraform sets this up if you tell it which repository to trust:

```bash
cd terraform/ec2
curl -s https://api.github.com/repos/OWNER/REPOSITORY |
  jq -r '"github_repository = \"\(.owner.login)@\(.owner.id)/\(.name)@\(.id)\""' >> terraform.tfvars
terraform apply
```

Delete the `AWS_DEPLOY_ROLE` variable when you destroy the servers, or the deploy job will fail.

**Jenkins** runs the same scripts from the `Jenkinsfile`. The quick way needs Java 21 (`sudo apt-get install openjdk-21-jre-headless`). It sets everything up and starts the first build:

```bash
minikube start --driver=docker
./scripts/jenkins-up.sh       # then open http://localhost:8082
```

To install Jenkins as a service instead:

1. Install Jenkins in Ubuntu from <https://www.jenkins.io/doc/book/installing/linux/>, and choose **Install suggested plugins**.
2. Let it use Docker: `sudo usermod -aG docker jenkins && sudo systemctl restart jenkins`.
3. Give it a cluster: `sudo -u jenkins -H minikube start --driver=docker`.
4. In Jenkins: **New Item > Pipeline > Pipeline script from SCM > Git**, paste the repository address and choose branch `main`.
5. To push images, add a username and password credential with the ID `dockerhub`.

The **Report screenshots** workflow runs the whole project on GitHub's machines and saves pictures of it in the `report-screenshots` branch. Start it with **Actions > Report screenshots > Run workflow**.

## Module 6: UI tests

```bash
docker compose up --build -d --wait
./scripts/ui-tests.sh              # Selenium: 8 tests over every main flow
./scripts/ui-tests.sh pylenium     # smoke test
./scripts/ui-tests.sh playwright   # one full flow
```

Selenium saves a screenshot of each test in `reports/selenium/`.

## Module 7: Prometheus and Grafana

```bash
./scripts/monitoring-up.sh
```

- Grafana: <http://localhost:3000> (admin / admin), then **Dashboards > To-Do App**
- Prometheus: <http://localhost:9090/targets> and <http://localhost:9090/alerts>

See an alert fire: `docker compose stop backend`, wait a minute, then `docker compose start backend`.

Monitoring is a separate Compose project, and a separate server on AWS. It keeps working when a pipeline run fails or the app stops.

## Module 8: SonarQube and Trivy

```bash
./scripts/unit-tests.sh       # also writes the coverage report
./scripts/sonar-scan.sh       # then open http://localhost:9000 (admin / admin)
./scripts/trivy-scan.sh
docker compose -f sonarqube/docker-compose.yml stop
```

SonarQube fails the build on a BLOCKER or CRITICAL issue, or a red quality gate. Trivy fails it on a CRITICAL vulnerability that has a fix.

## When something goes wrong

| Problem | Fix |
| --- | --- |
| `Copy .env.example to .env first` | `cp .env.example .env` |
| `container todo-backend-1 is unhealthy` | Run `docker compose logs backend`. If it says `password authentication failed`, you changed `DB_PASSWORD` after the database was created. `docker compose down -v` starts fresh and deletes the data. |
| `port is already allocated` | Change `WEB_PORT` in `.env` |
| `bad interpreter` or `$'\r'` in a script | The file has Windows line endings. Clone again inside WSL. |
| Trivy finds a CRITICAL issue | Rebuild with the newest base image: `docker compose build --pull --no-cache` |
| Ansible: `Permission denied (publickey)` | Check that `~/.ssh/todo_key` is the key you made before `terraform apply` |
