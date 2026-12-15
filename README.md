# SlotSync – Shared Resource Booking System

SlotSync is a web-based Shared Resource Booking System designed to simplify the booking and management of shared college resources. It allows users to browse resources, check availability, request bookings, and manage reservations through a centralized platform.

The project also implements an automated CI/CD pipeline using Jenkins, Docker, Pytest, Selenium, and Slack.

## Project Objectives

- Develop a centralized platform for booking and managing shared college resources.
- Prevent overlapping approved bookings.
- Simplify resource availability checking and booking management.
- Implement an automated CI/CD pipeline for testing, building, and deploying the application.

## Application Features

- User registration and login.
- Browse and filter available resources.
- Check resource availability.
- Create and cancel bookings.
- Prevent overlapping approved bookings.
- Administrator resource management.
- Booking approval and rejection.
- Next available slot suggestions.

## Technology Stack

### Application Development

| Technology | Purpose |
|---|---|
| Python | Backend programming |,,,,
| FastAPI | Backend framework and REST APIs |
| SQLAlchemy | Database ORM |
| PostgreSQL | Database |
| HTML, CSS, Bootstrap | Frontend |
| Jinja2 | Template rendering |

### DevOps and Automation

| Technology | Purpose |
|---|---|
| Git and GitHub | Version control and source code management |
| Jenkins | CI/CD pipeline automation |
| Pytest | Automated backend testing |
| Coverage.py | Test coverage measurement |
| Docker | Containerization |
| Docker Hub | Container image storage |
| Selenium | Automated browser-based UI testing |
| Slack | Build status notifications |
| LocalTunnel | Exposing local Jenkins for GitHub webhooks |

## Project Architecture

The application follows this workflow:

1. Users interact with the SlotSync web interface.
2. FastAPI handles application requests and business logic.
3. SQLAlchemy communicates with the PostgreSQL database.
4. Docker packages the application and its dependencies.
5. Jenkins automates testing, building, pushing, and deployment.

## CI/CD Pipeline

The project uses Jenkins to automate the application delivery process.

### Pipeline Stages

1. **Checkout** – Retrieves the latest source code from the GitHub repository.
2. **Python Setup** – Sets up the Python environment and installs dependencies.
3. **Automated Tests** – Executes Pytest test cases and generates coverage reports.
4. **Docker Info** – Checks Docker availability and environment information.
5. **Docker Build** – Builds the SlotSync Docker image.
6. **Docker Hub Push** – Pushes the image to Docker Hub with build-specific and latest tags.
7. **Deploy** – Deploys the newly built application container.
8. **Smoke Test** – Checks whether the deployed application is responding.
9. **Selenium UI Testing** – Uses Selenium WebDriver to test the login and logout functionality through a browser.
10. **Slack Notification** – Sends pipeline success or failure notifications.

### Automated Build Trigger

GitHub webhooks are configured to trigger Jenkins when code is pushed to the configured branch.

The current pipeline is configured for the `develop` branch.

**Workflow:**

```text
Developer
    |
    v
GitHub Repository
    |
    v
GitHub Webhook
    |
    v
Jenkins Pipeline
    |
    v
Pytest + Coverage
    |
    v
Docker Build
    |
    v
Docker Hub Push
    |
    v
Deployment
    |
    v
Smoke Test
    |
    v
Selenium UI Testing
    |
    v
Slack Notification
```

## Docker Setup

SlotSync uses Docker Compose to run the application and PostgreSQL database.

### Run the application

```bash
docker compose up --build -d
```

### Check running containers

```bash
docker compose ps
```

### View application logs

```bash
docker compose logs -f
```

### Access the application

- Application: http://localhost:8000
- API documentation: http://localhost:8000/docs
- Health endpoint: http://localhost:8000/health

The PostgreSQL database uses a persistent Docker volume.

## Docker Hub

The application image is published to Docker Hub:

**Repository:** [roshinishekar/slotsync](https://hub.docker.com/r/roshinishekar/slotsync)

Images are tagged using the Jenkins build number and the `latest` tag.

## Running Automated Tests

### Backend tests

Install the project dependencies:

```bash
pip install -r requirements.txt
```

Run the tests:

```bash
python -m pytest tests/ -v
```

Run tests with coverage:

```bash
python -m pytest tests/ -v --cov=app --cov-report=term-missing
```

### Selenium UI tests

Selenium tests are located in:

```text
tests/
└── selenium_tests/
    └── test_ui.py
```

Run the UI tests:

```bash
python -m pytest tests/selenium_tests/ -v -s
```

Automatic Jenkins trigger test - 14 December 2026.

testing!!!
testing
