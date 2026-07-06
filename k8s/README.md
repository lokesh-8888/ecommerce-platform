# Kubernetes Deploy Instructions

This directory contains the Kubernetes manifests to deploy the E-commerce Platform microservices to an EKS (or any standard Kubernetes) cluster.

## Deployment Order

To ensure that dependencies, secrets, and configurations are properly bound to the deployments, run the `kubectl` commands in the following order:

### 1. Create Namespace
First, establish the dedicated logical isolation namespace `ecommerce`:
```bash
kubectl apply -f namespace.yaml
```

### 2. Configure Secrets
Initialize database passwords and AWS credentials.
> [!IMPORTANT]
> The `secrets-template.yaml` contains placeholder values. You must edit the file with actual Base64-encoded credentials, or create them directly in your shell:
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
*(Alternatively, edit and apply the template: `kubectl apply -f secrets-template.yaml`)*

### 3. Deploy ConfigMaps
Apply non-secret environment configurations (e.g. SQS Queue URLs):
```bash
kubectl apply -f producer/configmap.yaml
kubectl apply -f consumer/configmap.yaml
kubectl apply -f api/configmap.yaml
```

### 4. Deploy Services and Controllers
Apply the Deployments, Services, and Horizontal Pod Autoscaler scaling rules:

#### Producer Service
```bash
kubectl apply -f producer/deployment.yaml
kubectl apply -f producer/service.yaml
```

#### Consumer Service
```bash
kubectl apply -f consumer/deployment.yaml
kubectl apply -f consumer/service.yaml
kubectl apply -f consumer/hpa.yaml
```

#### API Service (LoadBalancer)
```bash
kubectl apply -f api/deployment.yaml
kubectl apply -f api/service.yaml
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
