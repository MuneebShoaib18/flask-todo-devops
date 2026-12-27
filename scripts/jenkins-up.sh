#!/usr/bin/env bash
# Module 5: start Jenkins with this project's pipeline already set up.
# Needs Docker, kubectl, a running Minikube and Java 21. Press Ctrl+C to stop.
#   ./scripts/jenkins-up.sh          then open http://localhost:8082
# It has no login, so it only answers this computer.
source "$(dirname "$0")/common.sh"

export JENKINS_HOME=${JENKINS_HOME:-$HOME/todo-jenkins}
export JENKINS_REPOSITORY=${JENKINS_REPOSITORY:-$(git remote get-url origin)}
export JENKINS_BRANCH=${JENKINS_BRANCH:-main}

mkdir -p "$JENKINS_HOME/init.groovy.d"
cp jenkins/create-job.groovy "$JENKINS_HOME/init.groovy.d/"

if [[ ! -d $JENKINS_HOME/plugins ]]; then
  # Take Jenkins out of its official image, then add the plugins we use.
  container=$(docker create jenkins/jenkins:lts-jdk21)
  docker cp "$container:/usr/share/jenkins/jenkins.war" "$JENKINS_HOME/"
  docker cp "$container:/opt/jenkins-plugin-manager.jar" "$JENKINS_HOME/"
  docker rm "$container" >/dev/null
  java -jar "$JENKINS_HOME/jenkins-plugin-manager.jar" \
    --war "$JENKINS_HOME/jenkins.war" \
    --plugin-download-directory "$JENKINS_HOME/plugins" \
    --plugins workflow-aggregator git timestamper credentials-binding pipeline-graph-view
fi

exec java -Djenkins.install.runSetupWizard=false -jar "$JENKINS_HOME/jenkins.war" \
  --httpListenAddress=127.0.0.1 --httpPort=8082
