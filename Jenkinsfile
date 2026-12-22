
pipeline {
    agent any

    environment {
        APP_IMAGE = "why-bank"
        DOCKERHUB_USER = "YOUR_DOCKERHUB_USERNAME"
        IMAGE_TAG = "${BUILD_NUMBER}"
    }

    stages {
        stage("Checkout") {
            steps {
                checkout scm
            }
        }

        stage("Install Dependencies") {
            steps {
                sh '''
                    python3 -m venv .venv
                    .venv/bin/python -m pip install --upgrade pip
                    .venv/bin/python -m pip install -r requirements.txt
                '''
            }
        }

        stage("Compile Python") {
            steps {
                sh '.venv/bin/python -m compileall -q app'
            }
        }

        stage("Unit Tests") {
            steps {
                sh '.venv/bin/python -m pytest -q --junitxml=pytest.xml'
            }
        }

        stage("Build Docker Image") {
            steps {
                sh '''
                    docker build -t ${DOCKERHUB_USER}/${APP_IMAGE}:${IMAGE_TAG} .
                '''
            }
        }

        stage("Push Docker Image") {
            steps {
                withCredentials([
                    usernamePassword(
                        credentialsId: 'dockerhub-creds',
                        usernameVariable: 'DH_USER',
                        passwordVariable: 'DH_TOKEN'
                    )
                ]) {
                    sh '''
                        echo "$DH_TOKEN" | docker login -u "$DH_USER" --password-stdin
                        docker push ${DOCKERHUB_USER}/${APP_IMAGE}:${IMAGE_TAG}
                        docker logout
                    '''
                }
            }
        }

        stage("Deploy to Kubernetes") {
            steps {
                withCredentials([
                    file(
                        credentialsId: 'whybank-kubeconfig',
                        variable: 'KUBECONFIG_FILE'
                    )
                ]) {
                    sh '''
                        export KUBECONFIG="$KUBECONFIG_FILE"

                        kubectl apply -f k8s/

                        kubectl set image deployment/why-bank \
                          why-bank=${DOCKERHUB_USER}/${APP_IMAGE}:${IMAGE_TAG}

                        kubectl rollout status deployment/why-bank \
                          --timeout=180s
                    '''
                }
            }
        }

        stage("Verify Deployment") {
            steps {
                withCredentials([
                    file(
                        credentialsId: 'whybank-kubeconfig',
                        variable: 'KUBECONFIG_FILE'
                    )
                ]) {
                    sh '''
                        export KUBECONFIG="$KUBECONFIG_FILE"
                        kubectl get pods -o wide
                        kubectl get services
                    '''
                }
            }
        }
    }

    post {
        always {
            archiveArtifacts artifacts: 'pytest.xml',
                             allowEmptyArchive: true
        }
    }
}
