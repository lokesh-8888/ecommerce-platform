# E-Commerce Transaction Processing Platform

[![E-commerce Platform CI/CD](https://github.com/<your-username>/<your-repo-name>/actions/workflows/ci-cd.yaml/badge.svg)](https://github.com/<your-username>/<your-repo-name>/actions/workflows/ci-cd.yaml)

This repository implements a production-grade, event-driven transaction processing system designed to simulate real-world e-commerce traffic. It serves as a comprehensive portfolio project demonstrating cloud-native engineering, DevOps automation, and scalable data pipeline architectures. By combining microservice development (Python/FastAPI), asynchronous queueing (AWS SQS), Infrastructure as Code (Terraform), container orchestration (Kubernetes EKS), and Business Intelligence (Power BI), the project showcases best-practice patterns in building decoupled, highly available, and easily monitorable system backends.

---

## System Architecture

```mermaid
flowchart TD
    subgraph Client & Analytics Layer
        PBI[Power BI Desktop / Service]
        CURL[HTTP Clients / frontend]
    end

    subgraph AWS EKS Cluster [EKS Compute - ap-south-1]
        subgraph Kubernetes Pods
            Producer[Producer Pod]
            Consumer[Consumer Pods x2-5]
            API[FastAPI API Pods x2]
            HPA[Horizontal Pod Autoscaler]
        end
    end

    subgraph AWS Managed Infrastructure
        SQS[Amazon SQS Queue]
        DLQ[Amazon SQS Dead Letter Queue]
        RDS[(Amazon RDS PostgreSQL)]
    end

    %% Event Stream Flow
    Producer -- Writes JSON Streams --> SQS
    SQS -- Asynchronous Polling --> Consumer
    Consumer -- Writes Transactions --> RDS
    Consumer -. Pushes Invalid Messages .-> DLQ
    
    %% API & Presentation Flow
    API -- Read-Only Queries --> RDS
    CURL -- GET /orders --> API
    PBI -- Queries Analytics View --> RDS

    %% Autoscaling
    HPA -. Scales based on CPU .-> Consumer
```

---

## Technical Stack & Rationale

- **AWS SQS over Apache Kafka**: Selected SQS for lightweight, zero-maintenance, serverless queueing. While Kafka is ideal for event-log replayability, SQS provides simpler, cost-effective transactional queueing for decoupled worker workloads.
- **PostgreSQL over DynamoDB**: Chosen PostgreSQL because transactional e-commerce metrics require relational consistency (ACID), foreign keys, and pre-joined database views (`v_sales_summary`) to feed downstream BI engines.
- **FastAPI**: Used for both consumer probes and the REST API. It offers asynchronous request handling, native Pydantic schema validation, and auto-generated Swagger documentation.
- **SQLAlchemy Async + asyncpg**: Configured with connection pooling (`pool_size=5`, `max_overflow=10`) to perform asynchronous, non-blocking PostgreSQL database transactions.
- **LocalStack**: Used to mock AWS SQS locally, allowing developers to test AWS integrations offline with zero cloud charges.
- **Terraform**: Establishes reusable, modular infrastructure patterns (VPC, EKS, RDS, SQS, ECR) to deploy consistent environments.
- **Kubernetes EKS**: Deploys services with rolling rollouts, namespace segregation, non-root execution contexts, and automated horizontal scaling (HPA).

---

## Live Demo & API Documentation

- **Live Dashboard Link**: *[Insert public link to your demo or hosted API instance here]*
- **Interactive API Documentation (Swagger)**: Once running, visit the interactive Swagger UI at `http://localhost:8000/docs` to test read-only endpoints (e.g. daily sales, customer lifetime value rankings, top products).

---

## Run It Yourself: Local Quick Start (Docker Compose)

You can launch the entire ecosystem locally (including mock SQS queues and database seeding) in just three commands:

```powershell
# 1. Build service images locally
powershell -ExecutionPolicy Bypass -File .\dev.ps1 build

# 2. Spin up database, localstack, SQS queues, and services
powershell -ExecutionPolicy Bypass -File .\dev.ps1 start

# 3. Verify the system is processing live data by calling the REST API
Invoke-RestMethod -Uri http://127.0.0.1:8000/orders?limit=5
```

*To stop running containers and wipe local data volumes: `powershell -ExecutionPolicy Bypass -File .\dev.ps1 down`*

---

## Full Cloud Deployment

For enterprise-grade cloud deployments:
- **Infrastructure Provisioning**: Follow [infra/README.md](file:///C:/Users/omglo/.gemini/antigravity-ide/scratch/ecommerce-platform/infra/README.md) to launch the VPC, EKS cluster, and RDS database in AWS Mumbai (`ap-south-1`) via Terraform.
- **Kubernetes Orchestration**: Follow [k8s/README.md](file:///C:/Users/omglo/.gemini/antigravity-ide/scratch/ecommerce-platform/k8s/README.md) to configure namespace, secrets, configmaps, and apply deployments with HPAs.
- **Lightweight Alternative**: Follow [infra-demo/README.md](file:///C:/Users/omglo/.gemini/antigravity-ide/scratch/ecommerce-platform/infra-demo/README.md) to deploy the entire stack to a single cheap EC2 instance running Nginx as a reverse proxy (~$5/month).

---

## What I'd Improve with More Time

1. **KEDA-based Autoscaling**: Instead of scaling the consumer pods based on standard CPU utilization (lagging indicator), integrate KEDA (Kubernetes Event-driven Autoscaling) to scale pods dynamically based on the exact message depth of the AWS SQS queue.
2. **OpenTelemetry Observability**: Add OpenTelemetry tracing instrumentation to trace transaction spans from the local producer, through SQS headers, to consumer database inserts, and output them to a dashboard (e.g. Grafana Tempo).
3. **Multi-AZ RDS & Read Replicas**: For production workloads, configure the RDS database with Multi-AZ replication to survive availability zone failures. Add read replicas to scale the analytics REST API read operations without loading the primary write database.
4. **GitOps & Blue-Green Deployments**: Introduce ArgoCD for GitOps-driven reconciliations of k8s manifests, and configure AWS ALB Ingress Controller to support blue-green deployment switches to prevent service disruptions.

---

## Visuals & Screenshots

### Power BI Executive Analytics Dashboard
*Placeholder: [Insert Power BI screenshot here]*

### Interactive OpenAPI (Swagger) Documentation
*Placeholder: [Insert FastAPI Swagger screenshot here]*
