# Kubernetes Deploy Instructions

This directory contains the Kubernetes manifests to deploy the E-commerce Platform microservices. We use **Kustomize** to manage configurations for different environments, keeping configurations clean, scalable, and avoiding configuration drift.

## Directory Structure
* **`base/`**: The core, AWS/EKS-ready Kubernetes manifests.
* **`overlays/local/`**: The local overlay patching configurations to run in a local `kind` cluster with Docker Desktop, targeting local databases and services.

---

## Environment 1: Local testing (Docker Desktop & kind)

Use this environment to test your microservices locally on Windows before deploying to AWS.

### 1. Prerequisites & Setup
Ensure you have Docker Desktop running, and install `kind`:
```powershell
winget install Kubernetes.kind
```

Create the local Kubernetes cluster:
```powershell
kind create cluster --name ecommerce-local
```

### 2. Build and Load Local Images
Build the Docker images for the services, then load them into the `kind` cluster so Kubernetes can resolve them locally:
```powershell
# Build images
docker build -t ecommerce-api:latest ./services/api
docker build -t ecommerce-consumer:latest ./services/consumer
docker build -t ecommerce-producer:latest ./services/producer

# Load images into kind cluster
kind load docker-image ecommerce-api:latest --name ecommerce-local
kind load docker-image ecommerce-consumer:latest --name ecommerce-local
kind load docker-image ecommerce-producer:latest --name ecommerce-local
```

### 3. Start Local Databases & Services
Make sure your PostgreSQL and LocalStack SQS databases are running via Docker Compose (the local cluster will connect to them on the host at `host.docker.internal`):
```powershell
docker compose up -d postgres localstack
```

### 4. Deploy Local Kustomize Manifests
Apply the local overlay using `kubectl -k`:
```powershell
kubectl apply -k overlays/local
```

### 5. Access the API locally
Because local clusters do not have an automated cloud LoadBalancer, the API service is patched to `NodePort` on port `30080`.
You can access it directly via:
```
http://localhost:30080
```
Or, you can use `kubectl port-forward`:
```powershell
kubectl port-forward svc/ecommerce-api-service 8000:80 -n ecommerce
```

---

## Environment 2: Production (AWS EKS or Standard K8s)

To deploy the production-ready AWS config directly:

### 1. Create Namespace
```bash
kubectl apply -f base/namespace.yaml
```

### 2. Configure Secrets
Initialize database passwords and AWS credentials.
```bash
# Create database secrets
kubectl create secret generic ecommerce-db-secrets \
  --from-literal=DB_USER=postgres \
  --from-literal=DB_PASSWORD=your_secure_password \
  --from-literal=DB_HOST=your-rds-endpoint.amazonaws.com \
  --from-literal=DB_NAME=ecommerce \
  --namespace=ecommerce

# Create AWS credentials secrets
kubectl create secret generic ecommerce-aws-secrets \
  --from-literal=AWS_ACCESS_KEY_ID=your_access_key \
  --from-literal=AWS_SECRET_ACCESS_KEY=your_secret_key \
  --namespace=ecommerce
```
*(Alternatively, edit and apply the template: `kubectl apply -f base/secrets-template.yaml`)*

### 3. Deploy ConfigMaps & Services
Apply all resources using the base directory:
```bash
kubectl apply -k base
```

---

## Verifying Deployment Status

```bash
# Check all resource states inside the ecommerce namespace
kubectl get all -n ecommerce

# View pod logs (e.g. for consumer)
kubectl logs -l app=ecommerce-consumer -n ecommerce -f

# Verify HPA scaling status
kubectl get hpa -n ecommerce
```
