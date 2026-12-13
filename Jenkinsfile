
pipeline {
    agent any

    options {
        timestamps()
    }

    stages {

        stage('Install Python Dependencies') {
            steps {
                bat '"C:/Users/Roshini/AppData/Local/Programs/Python/Python313/python.exe" --version'

                bat '"C:/Users/Roshini/AppData/Local/Programs/Python/Python313/python.exe" -m pip install -r requirements.txt'
            }
        }

        stage('Run Pytest') {
            steps {
                bat 'if not exist reports mkdir reports'

                withEnv(['DATABASE_URL=sqlite:///./slotsync_ci.db']) {
                    bat '"C:/Users/Roshini/AppData/Local/Programs/Python/Python313/python.exe" -m pytest -v --cov=app --cov-report=term-missing --cov-report=xml:reports/coverage.xml --junitxml=reports/junit.xml'
                }
            }
        }

        stage('SonarQube Analysis') {
            steps {
                script {
                    def scannerHome = tool 'SonarScanner'

                    withSonarQubeEnv('SonarQube') {
                        withCredentials([
                            string(credentialsId: 'sonarqube-token', variable: 'SONAR_TOKEN')
                        ]) {
                            bat "\"${scannerHome}\\bin\\sonar-scanner.bat\""
                        }
                    }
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

        stage('Check Docker') {
            steps {
                bat '"C:/Users/Roshini/AppData/Local/Programs/DockerDesktop/resources/bin/docker.exe" info'
            }
        }

        stage('Build Docker Image') {
            steps {
                bat '"C:/Users/Roshini/AppData/Local/Programs/DockerDesktop/resources/bin/docker.exe" build -t slotsync:%BUILD_NUMBER% -t slotsync:latest .'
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

                        echo %DOCKERHUB_TOKEN% | "C:/Users/Roshini/AppData/Local/Programs/DockerDesktop/resources/bin/docker.exe" login -u "%DOCKERHUB_USERNAME%" --password-stdin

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

        stage('Deploy Docker Container') {
            steps {
                withCredentials([
                    string(credentialsId: 'slotsync-db-url', variable: 'DATABASE_URL'),
                    string(credentialsId: 'slotsync-session-secret', variable: 'SESSION_SECRET'),
                    string(credentialsId: 'slotsync-admin-email', variable: 'ADMIN_EMAIL'),
                    string(credentialsId: 'slotsync-admin-password', variable: 'ADMIN_PASSWORD')
                ]) {
                    bat '''
                        "C:/Users/Roshini/AppData/Local/Programs/DockerDesktop/resources/bin/docker.exe" inspect slotsync-container >NUL 2>&1
                        if not errorlevel 1 (
                            "C:/Users/Roshini/AppData/Local/Programs/DockerDesktop/resources/bin/docker.exe" rm -f slotsync-container
                            if errorlevel 1 exit /b 1
                        )

                        "C:/Users/Roshini/AppData/Local/Programs/DockerDesktop/resources/bin/docker.exe" run -d --name slotsync-container --restart unless-stopped --network slotsync_default -p 8001:8000 -e DATABASE_URL="%DATABASE_URL%" -e SESSION_SECRET="%SESSION_SECRET%" -e ADMIN_EMAIL="%ADMIN_EMAIL%" -e ADMIN_PASSWORD="%ADMIN_PASSWORD%" slotsync:%BUILD_NUMBER%

                        if errorlevel 1 exit /b 1
                    '''
                }
            }
        }

        stage('Smoke Test Deployment') {
            steps {
                bat '''
                    "C:\\Windows\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop'; for ($i=1; $i -le 12; $i++) { try { $response = Invoke-WebRequest -Uri 'http://localhost:8001/docs' -UseBasicParsing -TimeoutSec 5; if ($response.StatusCode -eq 200) { Write-Host 'Smoke test passed: HTTP 200'; exit 0 } } catch { Write-Host 'Attempt failed; retrying...' }; Start-Sleep -Seconds 5 }; Write-Error 'Smoke test failed'; exit 1"
                    if errorlevel 1 exit /b 1
                '''
            }
        }
    }

    post {
        always {
            junit testResults: 'reports/junit.xml', allowEmptyResults: true
        }
    }
}
