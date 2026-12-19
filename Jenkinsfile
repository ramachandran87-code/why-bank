pipeline {
    agent any

    environment {
        APP_IMAGE = "why-bank"
    }

    stages {
        stage("Checkout") {
            steps {
                checkout scm
            }
        }

        stage("Install Dependencies") {
            steps {
                sh "python3 -m pip install --upgrade pip"
                sh "python3 -m pip install -r requirements.txt"
            }
        }

        stage("Compile Python") {
            steps {
                sh "python3 -m compileall -q app"
            }
        }

        stage("Unit Tests") {
            steps {
                sh "python3 -m pytest -q --junitxml=pytest.xml"
            }
        }

        stage("Build Docker Image") {
            steps {
                sh "docker build -t ${APP_IMAGE}:${BUILD_NUMBER} ."
            }
        }
    }

    post {
        always {
            archiveArtifacts artifacts: "pytest.xml", allowEmptyArchive: true
        }
    }
}
