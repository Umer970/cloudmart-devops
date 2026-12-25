# CloudMart - Cloud Native DevOps Project

A microservices-based online store developed for the
CSC336 Parallel and Distributed Computing course.

## Architecture

- Frontend Service: Python Flask
- Product Service: Python Flask REST API
- Order Service: Python Flask REST API
- Database: PostgreSQL
- Containerization: Docker and Docker Compose
- Cloud Infrastructure: AWS EC2
- Container Orchestration: Kubernetes (Minikube)
- CI/CD: Jenkins
- Monitoring: Prometheus and Grafana
- Testing: Pytest, Selenium and Locust

## Application Ports

- Frontend: 5000
- Product Service: 5001
- Order Service: 5002
- PostgreSQL: 5432 (internal)

## Run Locally

1. Clone the repository.
2. Copy .env.example to .env.
3. Configure a secure database password.
4. Run docker compose up -d --build --wait.
5. Open http://localhost:5000.

## Application Features

- Product catalogue
- Product inventory management
- Order placement
- Order history
- Persistent database storage
- Health and readiness endpoints
- Prometheus application metrics

## Project Status

Microservices and Docker Compose deployment completed.
CI/CD, Kubernetes deployment and monitoring in progress.
