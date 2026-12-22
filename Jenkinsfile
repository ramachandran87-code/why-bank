
pipeline {
    agent any

    environment {
        APP_IMAGE = "why-bank"
        DOCKERHUB_USER = "ramdev8778"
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
        stage('Deploy to Kubernetes') {
    steps {
        sh '''
            kubectl --kubeconfig=/var/lib/jenkins/.kube/config \
            set image deployment/why-bank \
            why-bank=${DOCKERHUB_USER}/${APP_IMAGE}:${IMAGE_TAG} \
            -n why-bank

            kubectl --kubeconfig=/var/lib/jenkins/.kube/config \
            rollout status deployment/why-bank \
            -n why-bank --timeout=180s
        '''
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
                         kubectl --kubeconfig=/var/lib/jenkins/.kube/config \
            get deployments -n why-bank

            kubectl --kubeconfig=/var/lib/jenkins/.kube/config \
            get pods -n why-bank -o wide

            kubectl --kubeconfig=/var/lib/jenkins/.kube/config \
            rollout status deployment/why-bank \
            -n why-bank --timeout=180s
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
