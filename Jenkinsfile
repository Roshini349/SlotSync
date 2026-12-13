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
    }

    post {
        always {
            junit testResults: 'reports/junit.xml', allowEmptyResults: true
        }
    }
}
