# Local Kubernetes Testing Guide (using kind)

This guide explains how to spin up a local Kubernetes cluster using **`kind`** (Kubernetes in Docker), load your locally built microservice images, and run end-to-end checks without incurring AWS charges.

---

## Why kind?
**`kind`** is highly recommended over `minikube` for local Windows testing because:
1. It is extremely lightweight (runs Kubernetes nodes as simple Docker containers on Docker Desktop).
2. It does not require setting up Hyper-V or custom virtual machine drivers.
3. It has a built-in image-loading command (`kind load docker-image`) that makes locally built images immediately available to pods without requiring a local container registry.

---

## 1. Installation on Windows

Run these commands in Windows PowerShell to install `kind` and `kubectl` using the built-in Windows Package Manager (`winget`):

```powershell
# Install kind
winget install Kubernetes.kind

# Install kubectl CLI
winget install Kubernetes.cli
```
*Note: Restart your PowerShell window after installation to refresh the Environment Path variables.*

---

## 2. Create the Local Cluster

Create a new local Kubernetes cluster named `ecommerce`:

```powershell
kind create cluster --name ecommerce
```

To verify your context is set to the new cluster:
```powershell
kubectl cluster-info --context kind-ecommerce
```

---

## 3. Local k8s Configuration Adjustments

To run the production-targeted `/k8s` manifests locally, we must adjust three configurations:

### A. Local Image Tags
The production manifests reference ECR registries (`123456789012.dkr.ecr.ap-south-1.amazonaws.com/...`). 
Locally, update the `image` fields in the deployment manifests to reference your local tags:
- **Producer Deployment** (`k8s/producer/deployment.yaml`): `ecommerce-producer:latest`
- **Consumer Deployment** (`k8s/consumer/deployment.yaml`): `ecommerce-consumer:latest`
- **API Deployment** (`k8s/api/deployment.yaml`): `ecommerce-api:latest`

### B. Connecting to SQS & Postgres (Host Integration)
Instead of deploying a separate Postgres database and SQS queue in the cluster, your Kubernetes pods can connect directly to the existing Postgres and LocalStack SQS containers running via Docker Compose on your host machine.
To do this, update your Kubernetes ConfigMaps and Secrets:
- Set **`DB_HOST`** in secrets: `host.docker.internal` (points to your host loopback).
- Set **`SQS_QUEUE_URL`** and **`LOCALSTACK_ENDPOINT`**: `http://host.docker.internal:4566`.

### C. LoadBalancer Access
Local clusters do not have cloud load-balancers to allocate public IPs. The LoadBalancer service for `ecommerce-api-service` will stay in `<pending>` status. 
To reach it, we will use **port-forwarding** instead.

---

## 4. Build, Load, and Deploy Lifecycle

### Step 1: Build Local Docker Images
Build the images with the local tags:
```powershell
docker build -t ecommerce-producer:latest ./services/producer
docker build -t ecommerce-consumer:latest ./services/consumer
docker build -t ecommerce-api:latest ./services/api
```

### Step 2: Load Images into kind Cluster
Make the local images available inside the Kubernetes nodes:
```powershell
kind load docker-image ecommerce-producer:latest --name ecommerce
kind load docker-image ecommerce-consumer:latest --name ecommerce
kind load docker-image ecommerce-api:latest --name ecommerce
```

### Step 3: Configure Local Secrets
Create the local secrets in the `ecommerce` namespace:
```powershell
# Create Namespace
kubectl apply -f k8s/namespace.yaml

# Create DB Credentials pointing to localhost/host.docker.internal
kubectl create secret generic ecommerce-db-secrets \
  --from-literal=DB_USER=postgres \
  --from-literal=DB_PASSWORD=postgres_password \
  --from-literal=DB_HOST=host.docker.internal \
  --from-literal=DB_NAME=ecommerce \
  --namespace=ecommerce

# Create AWS credentials for SQS integration
kubectl create secret generic ecommerce-aws-secrets \
  --from-literal=AWS_ACCESS_KEY_ID=mock_key \
  --from-literal=AWS_SECRET_ACCESS_KEY=mock_secret \
  --namespace=ecommerce
```

### Step 4: Apply Manifests
Deploy the configs, services, and workloads in order:
```powershell
# Apply ConfigMaps
kubectl apply -f k8s/producer/configmap.yaml
kubectl apply -f k8s/consumer/configmap.yaml
kubectl apply -f k8s/api/configmap.yaml

# Apply Producer
kubectl apply -f k8s/producer/deployment.yaml
kubectl apply -f k8s/producer/service.yaml

# Apply Consumer
kubectl apply -f k8s/consumer/deployment.yaml
kubectl apply -f k8s/consumer/service.yaml
kubectl apply -f k8s/consumer/hpa.yaml

# Apply API
kubectl apply -f k8s/api/deployment.yaml
kubectl apply -f k8s/api/service.yaml
```

---

## 5. Verification & Testing

### Verify Pod Health
Check that all pods inside the namespace are running successfully:
```powershell
kubectl get pods -n ecommerce
```

### Access API via Port-Forwarding
Forward external traffic on port `8000` to the API service:
```powershell
kubectl port-forward svc/ecommerce-api-service 8000:80 -n ecommerce
```

Open a separate PowerShell window and query the API:
```powershell
Invoke-RestMethod -Uri http://127.0.0.1:8000/orders?limit=5
```

---

## Tear Down
To delete the local cluster and free up system resources:
```powershell
kind delete cluster --name ecommerce
```
