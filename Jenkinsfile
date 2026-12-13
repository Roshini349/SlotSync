
pipeline {
    agent any

    environment {
        DOCKER_IMAGE = 'slotsync'
        DOCKERHUB_USERNAME = 'roshinishekar'
    }

    stages {

        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Python Setup') {
            steps {
                bat '''
                    python --version
                    python -m pip install --upgrade pip
                    python -m pip install -r requirements.txt
                    python -m pip install pytest pytest-cov
                '''
            }
        }

        stage('Automated Tests') {
            steps {
                withCredentials([
                    string(
                        credentialsId: 'slotsync-db-url',
                        variable: 'DATABASE_URL'
                    )
                ]) {
                    bat '''
                        python -m pytest --cov=app --cov-report=term
                    '''
                }
            }
        }

        stage('SonarQube Analysis') {
            steps {
                withSonarQubeEnv('SonarQube') {
                    bat '''
                        sonar-scanner
                    '''
                }
            }
        }

        stage('Quality Gate') {
            steps {
                timeout(time: 5, unit: 'MINUTES') {
                    waitForQualityGate abortPipeline: true
                }
            }
        }

        stage('Docker Info') {
            steps {
                bat '''
                    "C:/Users/Roshini/AppData/Local/Programs/DockerDesktop/resources/bin/docker.exe" version
                    "C:/Users/Roshini/AppData/Local/Programs/DockerDesktop/resources/bin/docker.exe" info
                '''
            }
        }

        stage('Docker Build') {
            steps {
                bat '''
                    "C:/Users/Roshini/AppData/Local/Programs/DockerDesktop/resources/bin/docker.exe" build -t slotsync:%BUILD_NUMBER% .
                    "C:/Users/Roshini/AppData/Local/Programs/DockerDesktop/resources/bin/docker.exe" tag slotsync:%BUILD_NUMBER% slotsync:latest
                '''
            }
        }

        stage('Docker Hub Push') {
            steps {
                withCredentials([
                    usernamePassword(
                        credentialsId: 'dockerhub-credentials',
                        usernameVariable: 'DOCKERHUB_USERNAME',
                        passwordVariable: 'DOCKERHUB_TOKEN'
                    )
                ]) {
                    bat '''
                        @echo off

                        echo Logging in to Docker Hub...

                        powershell.exe -NoProfile -NonInteractive -Command "$env:DOCKERHUB_TOKEN | & 'C:/Users/Roshini/AppData/Local/Programs/DockerDesktop/resources/bin/docker.exe' login -u $env:DOCKERHUB_USERNAME --password-stdin"

                        if errorlevel 1 exit /b 1

                        "C:/Users/Roshini/AppData/Local/Programs/DockerDesktop/resources/bin/docker.exe" tag slotsync:%BUILD_NUMBER% %DOCKERHUB_USERNAME%/slotsync:%BUILD_NUMBER%

                        if errorlevel 1 exit /b 1

                        "C:/Users/Roshini/AppData/Local/Programs/DockerDesktop/resources/bin/docker.exe" tag slotsync:%BUILD_NUMBER% %DOCKERHUB_USERNAME%/slotsync:latest

                        if errorlevel 1 exit /b 1

                        "C:/Users/Roshini/AppData/Local/Programs/DockerDesktop/resources/bin/docker.exe" push %DOCKERHUB_USERNAME%/slotsync:%BUILD_NUMBER%

                        if errorlevel 1 exit /b 1

                        "C:/Users/Roshini/AppData/Local/Programs/DockerDesktop/resources/bin/docker.exe" push %DOCKERHUB_USERNAME%/slotsync:latest

                        if errorlevel 1 exit /b 1

                        "C:/Users/Roshini/AppData/Local/Programs/DockerDesktop/resources/bin/docker.exe" logout
                    '''
                }
            }
        }

        stage('Deploy') {
            steps {
                bat '''
                    "C:/Users/Roshini/AppData/Local/Programs/DockerDesktop/resources/bin/docker.exe" stop slotsync-container 2>NUL
                    "C:/Users/Roshini/AppData/Local/Programs/DockerDesktop/resources/bin/docker.exe" rm slotsync-container 2>NUL
                    "C:/Users/Roshini/AppData/Local/Programs/DockerDesktop/resources/bin/docker.exe" run -d --name slotsync-container -p 8001:8000 slotsync:%BUILD_NUMBER%
                '''
            }
        }

        stage('Smoke Test') {
            steps {
                bat '''
                    powershell.exe -NoProfile -Command "Start-Sleep -Seconds 10; Invoke-WebRequest -Uri http://localhost:8001 -UseBasicParsing"
                '''
            }
        }
    }

    post {
        success {
            echo 'SlotSync CI/CD Pipeline completed successfully!'
        }

        failure {
            echo 'SlotSync CI/CD Pipeline failed. Check the stage logs.'
        }

        always {
            echo 'Pipeline execution finished.'
        }
    }
}
