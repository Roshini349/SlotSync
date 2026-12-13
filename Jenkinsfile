pipeline {
    agent any

    stages {
        stage('Check Java') {
            steps {
                bat 'java -version'
            }
        }

        stage('Check Git') {
            steps {
                bat 'git --version'
            }
        }

        stage('Check Python') {
            steps {
                bat 'python --version'
            }
        }

        stage('Check Docker') {
            steps {
                bat 'docker --version'
                bat 'docker info'
            }
        }
    }
}
