
pipeline {
    agent any

    options {
        disableConcurrentBuilds()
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
                        if not exist reports mkdir reports
                        python -m pytest --cov=app --cov-report=term --junitxml=reports/junit.xml
                    '''
                }
            }
        }

        stage('SonarQube Analysis') {
            steps {
                withCredentials([
                    string(
                        credentialsId: 'sonarqube-token',
                        variable: 'SONAR_TOKEN'
                    )
                ]) {
                    withSonarQubeEnv('SonarQube') {
                        bat '''
                            "C:/Users/Roshini/AppData/Local/Programs/DockerDesktop/resources/bin/docker.exe" run --rm ^
                            -e SONAR_HOST_URL=http://host.docker.internal:9000 ^
                            -e SONAR_TOKEN=%SONAR_TOKEN% ^
                            -v "%WORKSPACE%:/usr/src" ^
                            -w /usr/src ^
                            sonarsource/sonar-scanner-cli:latest ^
                            -Dsonar.projectKey=slotsync
                        '''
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

        stage('Terraform Validation') {
            steps {
                bat '''
                    @echo off
                    set "TF=E:/terraform_1.17.3_windows_amd64/terraform.exe"

                    echo Checking Terraform version...
                    "%TF%" version
                    if errorlevel 1 exit /b 1

                    echo Checking Terraform formatting...
                    "%TF%" -chdir=terraform fmt -check
                    if errorlevel 1 exit /b 1

                    echo Initializing Terraform...
                    "%TF%" -chdir=terraform init -input=false
                    if errorlevel 1 exit /b 1

                    echo Validating Terraform configuration...
                    "%TF%" -chdir=terraform validate
                    if errorlevel 1 exit /b 1

                    echo Terraform validation successful.
                '''
            }
        }

        stage('Terraform Plan') {
            steps {
                bat '''
                    @echo off
                    set "TF=E:/terraform_1.17.3_windows_amd64/terraform.exe"

                    echo Checking Terraform state file...
                    if not exist "E:/SlotSync/terraform/terraform.tfstate" (
                        echo ERROR: Terraform state file not found.
                        exit /b 1
                    )

                    echo Checking Kubernetes configuration...
                    if not exist "C:/Users/Roshini/.kube/config" (
                        echo ERROR: Kubernetes kubeconfig not found.
                        exit /b 1
                    )

                    echo Running read-only Terraform plan...

                    "%TF%" -chdir=terraform plan -input=false -state=E:/SlotSync/terraform/terraform.tfstate

                    if errorlevel 1 exit /b 1

                    echo Terraform plan completed successfully.
                '''
            }
        }

        stage('Docker Info') {
            steps {
                bat '''
                    "C:/Users/Roshini/AppData/Local/Programs/DockerDesktop/resources/bin/docker.exe" info
                '''
            }
        }

        stage('Docker Build') {
            steps {
                bat '''
                    "C:/Users/Roshini/AppData/Local/Programs/DockerDesktop/resources/bin/docker.exe" build -t slotsync:%BUILD_NUMBER% -t slotsync:latest .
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

                        "C:/Windows/System32/WindowsPowerShell/v1.0/powershell.exe" -NoProfile -NonInteractive -Command "$env:DOCKERHUB_TOKEN | & 'C:/Users/Roshini/AppData/Local/Programs/DockerDesktop/resources/bin/docker.exe' login -u $env:DOCKERHUB_USERNAME --password-stdin"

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
                withCredentials([
                    string(credentialsId: 'slotsync-db-url', variable: 'DATABASE_URL'),
                    string(credentialsId: 'slotsync-session-secret', variable: 'SESSION_SECRET'),
                    string(credentialsId: 'slotsync-admin-email', variable: 'ADMIN_EMAIL'),
                    string(credentialsId: 'slotsync-admin-password', variable: 'ADMIN_PASSWORD')
                ]) {
                    bat '''
                        @echo off

                        "C:/Users/Roshini/AppData/Local/Programs/DockerDesktop/resources/bin/docker.exe" stop slotsync-container 2>NUL
                        "C:/Users/Roshini/AppData/Local/Programs/DockerDesktop/resources/bin/docker.exe" rm slotsync-container 2>NUL

                        "C:/Users/Roshini/AppData/Local/Programs/DockerDesktop/resources/bin/docker.exe" run -d --name slotsync-container --network slotsync_default -p 8001:8000 ^
                        -e DATABASE_URL="%DATABASE_URL%" ^
                        -e SESSION_SECRET="%SESSION_SECRET%" ^
                        -e ADMIN_EMAIL="%ADMIN_EMAIL%" ^
                        -e ADMIN_PASSWORD="%ADMIN_PASSWORD%" ^
                        slotsync:%BUILD_NUMBER%
                    '''
                }
            }
        }

        stage('Smoke Test') {
            steps {
                bat '''
                    @echo off

                    "C:/Windows/System32/WindowsPowerShell/v1.0/powershell.exe" -NoProfile -NonInteractive -Command "$ok = $false; for ($i=0; $i -lt 12; $i++) { try { $r = Invoke-WebRequest -Uri 'http://localhost:8001/docs' -UseBasicParsing -TimeoutSec 5; if ($r.StatusCode -eq 200) { $ok = $true; break } } catch { Start-Sleep -Seconds 5 } }; if (-not $ok) { exit 1 }"

                    if errorlevel 1 exit /b 1

                    echo SlotSync deployment smoke test passed.
                '''
            }
        }
    }

    post {
        success {
            slackSend(
                channel: '#slotsync-builds',
                color: 'good',
                message: "SUCCESS: SlotSync CI/CD Build #${env.BUILD_NUMBER} completed successfully! Check: ${env.BUILD_URL}"
            )

            echo 'SlotSync CI/CD Pipeline completed successfully!'
        }

        failure {
            slackSend(
                channel: '#slotsync-builds',
                color: 'danger',
                message: "FAILED: SlotSync CI/CD Build #${env.BUILD_NUMBER} failed. Check: ${env.BUILD_URL}"
            )

            echo 'SlotSync CI/CD Pipeline failed. Check the stage logs.'
        }

        always {
            echo 'Pipeline execution finished.'
            junit allowEmptyResults: true, testResults: 'reports/junit.xml'
        }
    }
}
