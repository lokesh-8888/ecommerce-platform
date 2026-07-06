# Terraform Infrastructure Deployment

This directory contains Terraform scripts to automate the provisioning of the AWS infrastructure for the E-commerce Platform.

## Architecture Provisioned
- **VPC & Subnets**: Custom VPC across 2 Availability Zones with dedicated public and private subnets, NAT gateway, and internet gateway configured for EKS.
- **EKS Cluster**: Fully managed AWS EKS Cluster running kubernetes v1.30 with managed node groups utilizing cost-efficient Spot instances (`t3.medium`).
- **PostgreSQL RDS**: Single-AZ private database instance (`db.t3.micro`) secured inside the private subnets with a firewall security group only accepting traffic from the EKS nodes.
- **SQS & DLQ**: Main `orders` queue with long-polling (10s wait time) and a dead-letter queue (DLQ) with a max receive limit of 3 before message redirection.
- **ECR Registries**: Three private ECR repositories for storing container images for the `producer`, `consumer`, and `api` microservices.
- **IAM Policies (IRSA)**: Assumable roles utilizing EKS OIDC identity federation allowing the container pods to write/read SQS queues without hardcoded access keys.

---

## Deployment Playbook

### 1. Initialize Terraform
Install provider plugins and fetch referenced EKS/VPC modules:
```bash
terraform init
```

### 2. Formulate Plan
Verify changes before applying.
> [!NOTE]
> Database password must be supplied. Set it via variables or create a `terraform.tfvars` file:
> ```hcl
> db_password = "your_secure_db_password"
> ```
```bash
terraform plan
```

### 3. Apply changes
Provision the AWS infrastructure resources (takes ~15-20 minutes):
```bash
terraform apply
```

### 4. Configure local Access (kubectl)
Once EKS is created, update your local Kubeconfig credentials to access the cluster:
```bash
aws eks update-kubeconfig --region ap-south-1 --name ecommerce-platform
```

---

## Clean Up (Cost Warning)

> [!WARNING]
> Running active EKS clusters, NAT gateways, and RDS instances incurs continuous AWS billing fees.
>
> When you are done demonstrating this project, you must delete all resources to prevent charges:
```bash
terraform destroy
```
