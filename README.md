# E-commerce Platform

This is the repository for the e-commerce platform microservices and infrastructure.

## Folder Structure

- `infra/`: Terraform files for cloud infrastructure.
- `services/`: Python microservices.
  - `producer/`: Python service that generates fake orders.
  - `consumer/`: Python service that processes orders.
  - `api/`: FastAPI service to query data.
- `k8s/`: Kubernetes manifests for deployment.
- `sql/`: Database schema and seed data.
- `.github/workflows/`: CI/CD workflows.

## Getting Started

Placeholder for instructions on setting up and running the application.
