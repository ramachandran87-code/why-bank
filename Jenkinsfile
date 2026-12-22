
pipeline {
    agent any

    environment {
        APP_IMAGE = "why-bank"
        VENV = ".venv"
    }

    stages {
        stage("Checkout") {
            steps {
                checkout scm
                sh '''
                    echo "Workspace: $(pwd)"
                    ls -la
                    find . -maxdepth 3 -name requirements.txt
                '''
            }
        }

        stage("Install Dependencies") {
            steps {
                sh '''
                    python3 -m venv ${VENV}
                    ${VENV}/bin/python -m pip install --upgrade pip
                    ${VENV}/bin/python -m pip install -r requirements.txt
                '''
            }
        }

        stage("Compile Python") {
            steps {
                sh '''
                    ${VENV}/bin/python -m compileall -q app
                '''
            }
        }

        stage("Unit Tests") {
            steps {
                sh '''
                    ${VENV}/bin/python -m pytest -q --junitxml=pytest.xml
                '''
            }
        }

        stage("Build Docker Image") {
            steps {
                sh '''
                    docker build -t ${APP_IMAGE}:${BUILD_NUMBER} .
                '''
            }
        }
    }

    post {
        always {
            archiveArtifacts artifacts: "pytest.xml", allowEmptyArchive: true
        }
    }
}
