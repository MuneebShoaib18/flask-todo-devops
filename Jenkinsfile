// Module 5, second tool: the same pipeline in Jenkins. Both pipelines call the
// same scripts, so a check behaves the same in GitHub Actions and in Jenkins.
//
// The Jenkins machine needs Docker, Minikube and kubectl. The jenkins user must
// be in the "docker" group. Set-up steps are in the README.
pipeline {
    agent any

    options {
        timestamps()
        timeout(time: 60, unit: 'MINUTES')
        disableConcurrentBuilds()
    }

    triggers {
        // A laptop has no public address for GitHub to call, so ask GitHub for
        // new commits every five minutes instead.
        pollSCM('H/5 * * * *')
    }

    environment {
        DOCKERHUB_USER = "${params.DOCKERHUB_USER ?: 'local'}"
        IMAGE_TAG = "jenkins-${BUILD_NUMBER}"
        DB_PASSWORD = 'ci-only-password'
        SECRET_KEY = 'ci-only-key'
        WEB_PORT = '8090'
    }

    parameters {
        string(name: 'DOCKERHUB_USER', defaultValue: 'local', description: 'Your Docker Hub username')
        booleanParam(name: 'PUSH_IMAGES', defaultValue: false, description: 'Push to Docker Hub if every check passes')
    }

    stages {
        stage('Prepare') {
            steps {
                sh 'cp .env.example .env && rm -rf reports'
            }
        }
        stage('Unit tests') {
            steps { sh 'bash scripts/unit-tests.sh' }
        }
        stage('Build images') {
            steps { sh 'docker compose build' }
        }
        stage('SonarQube') {
            steps { sh 'bash scripts/sonar-scan.sh' }
        }
        stage('Trivy') {
            steps { sh 'bash scripts/trivy-scan.sh' }
        }
        stage('UI tests') {
            steps {
                sh 'docker compose up --detach --no-build --wait'
                sh 'bash scripts/ui-tests.sh selenium'
            }
        }
        stage('Push to Docker Hub') {
            when { expression { params.PUSH_IMAGES } }
            steps {
                withCredentials([usernamePassword(credentialsId: 'dockerhub',
                        usernameVariable: 'HUB_USER', passwordVariable: 'HUB_TOKEN')]) {
                    sh 'echo "$HUB_TOKEN" | docker login --username "$HUB_USER" --password-stdin'
                    sh 'docker compose push backend frontend'
                }
            }
        }
        stage('Deploy to Minikube') {
            steps { sh 'bash scripts/k8s-deploy.sh' }
        }
    }

    post {
        always {
            sh 'docker compose down --volumes || true'
            sh 'docker logout || true'
            archiveArtifacts artifacts: 'reports/**', allowEmptyArchive: true
        }
    }
}
