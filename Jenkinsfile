pipeline {

    agent any

    options {
        timestamps()
        disableConcurrentBuilds()
        skipDefaultCheckout(true)
        buildDiscarder(logRotator(numToKeepStr: '10'))
        timeout(time: 45, unit: 'MINUTES')
    }

    parameters {
        booleanParam(
            name: 'CLEANUP_AFTER_BUILD',
            defaultValue: false,
            description: 'Remove CloudMart resources after successful deployment'
        )
    }

    triggers {
        githubPush()
    }

    environment {
        DOCKERHUB_USERNAME = 'umer131'
        IMAGE_VERSION = "v1.0.${BUILD_NUMBER}"
    }

    stages {

        stage('Code Fetch') {
            steps {
                deleteDir()
                checkout scm

                sh '''
                    echo "===== REPOSITORY INFORMATION ====="

                    git remote -v

                    echo "Branch: ${GIT_BRANCH:-main}"

                    git log -1 --oneline

                    git status

                    echo "Source code fetched successfully."
                '''
            }
        }

        stage('Code Build') {
            steps {
                sh '''
                    set -eu

                    for SERVICE in frontend product order
                    do
                        echo "Building $SERVICE service..."

                        docker build \
                            -t "cloudmart-$SERVICE:dev" \
                            "services/$SERVICE"
                    done

                    echo "All microservices built successfully."
                '''
            }
        }

        stage('Unit Testing') {
            steps {
                sh '''
                    set -eu

                    mkdir -p reports/unit

                    docker build \
                        -f tests/unit/Dockerfile \
                        -t cloudmart-unit-tests:dev .

                    docker run --rm \
                        --user "$(id -u):$(id -g)" \
                        -v "$PWD/reports/unit:/reports" \
                        cloudmart-unit-tests:dev
                '''
            }

            post {
                always {
                    junit testResults: 'reports/unit/junit.xml',
                          allowEmptyResults: true

                    archiveArtifacts(
                        artifacts: 'reports/unit/**',
                        allowEmptyArchive: true
                    )
                }
            }
        }

        stage('Functional Testing') {
            steps {
                sh '''
                    bash scripts/run-functional-tests.sh
                '''
            }

            post {
                always {
                    junit testResults: 'reports/functional/junit.xml',
                          allowEmptyResults: true

                    publishHTML(target: [
                        allowMissing: true,
                        alwaysLinkToLastBuild: true,
                        keepAll: true,
                        reportDir: 'reports/functional',
                        reportFiles: 'report.html',
                        reportName: 'Selenium Functional Test Report'
                    ])

                    archiveArtifacts(
                        artifacts: 'reports/functional/**',
                        allowEmptyArchive: true
                    )
                }
            }
        }

        stage('Publish Docker Images') {
            steps {
                withCredentials([
                    usernamePassword(
                        credentialsId: 'dockerhub-credentials',
                        usernameVariable: 'DH_USER',
                        passwordVariable: 'DH_TOKEN'
                    )
                ]) {
                    sh '''
                        set -eu
                        set +x

                        export DOCKER_CONFIG="$(mktemp -d)"

                        cleanup_login() {
                            docker logout >/dev/null 2>&1 || true
                            rm -rf "$DOCKER_CONFIG"
                        }

                        trap cleanup_login EXIT

                        printf '%s' "$DH_TOKEN" | \
                            docker login \
                            -u "$DH_USER" \
                            --password-stdin

                        for SERVICE in frontend product order
                        do
                            IMAGE="$DOCKERHUB_USERNAME/cloudmart-$SERVICE"

                            docker tag \
                                "cloudmart-$SERVICE:dev" \
                                "$IMAGE:$IMAGE_VERSION"

                            docker tag \
                                "cloudmart-$SERVICE:dev" \
                                "$IMAGE:latest"

                            docker push "$IMAGE:$IMAGE_VERSION"

                            docker push "$IMAGE:latest"

                            echo "Published: $IMAGE:$IMAGE_VERSION"
                        done
                    '''
                }
            }
        }

        stage('Kubernetes Deployment') {
            steps {
                sh '''
                    set -eu

                    bash scripts/deploy-kubernetes.sh "$IMAGE_VERSION"
                '''
            }
        }

        stage('Deployment Verification') {
            steps {
                sh '''
                    set -eu

                    bash scripts/verify-kubernetes.sh
                '''
            }
        }

        stage('Automated Cleanup') {
            when {
                expression {
                    return params.CLEANUP_AFTER_BUILD
                }
            }

            steps {
                sh '''
                    set -eu

                    mkdir -p reports/cleanup

                    if CLEANUP_DELAY=60 bash scripts/cleanup.sh --execute > reports/cleanup/cleanup.log 2>&1; then
                        cat reports/cleanup/cleanup.log
                    else
                        cat reports/cleanup/cleanup.log
                        exit 1
                    fi
                '''
            }

            post {
                always {
                    archiveArtifacts(
                        artifacts: 'reports/cleanup/**',
                        allowEmptyArchive: true
                    )
                }
            }
        }


    }

    post {
        success {
            echo 'CloudMart CI/CD pipeline completed successfully.'
        }

        failure {
            echo 'CloudMart CI/CD pipeline failed.'
        }

        always {
            echo "Build number: ${BUILD_NUMBER}"
            echo "Image version: ${IMAGE_VERSION}"
        }
    }
}
