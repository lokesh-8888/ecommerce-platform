# E-commerce Platform Architecture & Deployment

This repository implements a production-grade, event-driven e-commerce transaction processing platform. It generates synthetic transactional streams, ingests them asynchronously via AWS SQS queue workers, writes them to a PostgreSQL database, and exposes an API layer alongside a BI connection template for Power BI dashboarding.

---

## Architecture Blueprint

```mermaid
flowchart TD
    subgraph Client Layer
        PBI[Power BI Desktop / Service]
        CURL[HTTP Clients / Frontend]
    end

    subgraph EKS Cluster [Kubernetes EKS - ap-south-1]
        subgraph Pods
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
    Producer -- Writes Order Events --> SQS
    SQS -- Polls Messages --> Consumer
    Consumer -- Writes Transactions --> RDS
    Consumer -. Pushes Poison Messages .-> DLQ
    
    %% API & Presentation Flow
    API -- Read-Only Queries --> RDS
    CURL -- GET /orders --> API
    PBI -- Queries v_sales_summary --> RDS

    %% Autoscaling
    HPA -. Auto-scales .-> Consumer
```

---

## Directory Index
- `services/`: Python 3.11 Microservices.
  - [`producer/`](file:///C:/Users/omglo/.gemini/antigravity-ide/scratch/ecommerce-platform/services/producer): Randomly generates fake orders (Faker) and publishes JSON streams to SQS.
  - [`consumer/`](file:///C:/Users/omglo/.gemini/antigravity-ide/scratch/ecommerce-platform/services/consumer): Async SQS worker validating payloads (Pydantic) and writing to PostgreSQL (SQLAlchemy async/asyncpg).
  - [`api/`](file:///C:/Users/omglo/.gemini/antigravity-ide/scratch/ecommerce-platform/services/api): Read-only REST API endpoints for orders lookup and BI analytics.
- `infra/`: Terraform configurations (VPC, EKS cluster, private RDS Postgres, SQS queues, ECR registries, IAM IRSA roles) defaulting to Mumbai region (`ap-south-1`).
- `k8s/`: Kubernetes EKS resources (namespaces, configmaps, secrets, deployments, load-balancers, and HPAs).
- `sql/`: PostgreSQL setup schemas, mock seed scripts, and reporting views.
- `docs/`: Deployment playbooks and Power BI setup documentation.
- `.github/workflows/`: Automated multi-stage GitHub Actions CI/CD pipeline.

---

## Local Development (Docker Orchestration)

We configure a fully automated local development setup running SQS emulation (LocalStack v3.4) and a PostgreSQL database.

### 1. Build and Launch
Build container images and start all services in the background:
```powershell
# In PowerShell (Bypassing Execution Policies if needed)
powershell -ExecutionPolicy Bypass -File .\dev.ps1 build
powershell -ExecutionPolicy Bypass -File .\dev.ps1 start

# Tailing service log streams
powershell -ExecutionPolicy Bypass -File .\dev.ps1 logs
```

### 2. Verify End-to-End Operation
Verify that SQS messages are processed, and querying the API `/orders` endpoint returns live database transactions:
```powershell
Invoke-RestMethod -Uri http://127.0.0.1:8000/orders?limit=5
```

### 3. Tear Down Environment
Stop running containers and wipe all local databases and queue data volumes:
```powershell
powershell -ExecutionPolicy Bypass -File .\dev.ps1 down
```

---

## Production AWS/EKS Deployment

Deploy this architecture to AWS using Terraform and Kubernetes:

1. **Deploy AWS Infrastructure**:
   Follow instructions in [infra/README.md](file:///C:/Users/omglo/.gemini/antigravity-ide/scratch/ecommerce-platform/infra/README.md):
   ```bash
   cd infra/
   terraform init
   terraform apply
   ```
2. **Configure Kubernetes (kubectl)**:
   Connect to your EKS cluster:
   ```bash
   aws eks update-kubeconfig --region ap-south-1 --name ecommerce-platform
   ```
3. **Deploy Kubernetes Manifests**:
   Follow instructions in [k8s/README.md](file:///C:/Users/omglo/.gemini/antigravity-ide/scratch/ecommerce-platform/k8s/README.md) to apply namespaces, credentials, and deployments:
   ```bash
   kubectl apply -f k8s/namespace.yaml
   # ... inject secrets and apply configurations ...
   ```
4. **Connect Power BI**:
   Follow instructions in [docs/powerbi-setup.md](file:///C:/Users/omglo/.gemini/antigravity-ide/scratch/ecommerce-platform/docs/powerbi-setup.md) to consume the `v_sales_summary` SQL view and build reporting visuals.
