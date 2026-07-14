# AWS Infrastructure Review Report

Before deploying the Terraform configuration to real AWS, this report reviews the resources, sizing, options, and estimated running costs for the project.

---

## 1. AWS Region & Credential Checks

* **Configured AWS Region**: `ap-south-1` (Asia Pacific - Mumbai) as defined in [variables.tf](file:///c:/Users/omglo/.gemini/antigravity-ide/scratch/ecommerce-platform/infra/variables.tf#L1-L5).
  > [!NOTE]
  > This is a sensible and fully-featured production-ready region. If you prefer to deploy in a US region (e.g., `us-east-1` or `us-west-2`), you can override this by adding `aws_region = "us-east-1"` to a `terraform.tfvars` file or by setting the environment variable `TF_VAR_aws_region="us-east-1"`.
* **AWS Credentials Verification**: 
  The `terraform plan` execution succeeded, verifying that AWS credentials are currently active in this terminal environment.
  > [!IMPORTANT]
  > Prior to executing `terraform apply` locally, make sure your credentials are set correctly in your active shell (either via `aws configure` or environment variables like `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY`).

---

## 2. Resource Summary & Estimated AWS Costs

The table below outlines the resources to be created by the Terraform workspace and estimates their baseline costs (based on standard AWS pricing).

| Resource Category | Specific Resources | Baseline Cost per Hour (Est) | Baseline Cost per Month (Est) | Pricing Assumptions & Details |
| :--- | :--- | :--- | :--- | :--- |
| **EKS Control Plane** | 1 EKS Cluster | $0.10 | $73.00 | Flat fee of $0.10/hour per active cluster. |
| **EKS Managed Nodes** | 2 x `t3.medium` worker instances | $0.025 (Spot)<br>$0.0832 (On-Demand) | $18.25 (Spot)<br>$60.74 (On-Demand) | Spot instance pricing is estimated at a ~70% discount. Desired count is 2. |
| **RDS PostgreSQL** | 1 x `db.t3.micro` Single-AZ + 20 GB Storage | $0.020 | $14.71 | Instance: $0.017/hour ($12.41/month). Storage: 20 GB GP2 at $0.115/GB-month ($2.30/month). |
| **VPC & Networking** | 1 VPC, 4 Subnets, 1 NAT Gateway, 1 Elastic IP | $0.050 | $36.50 | NAT Gateway: $0.045/hour. Public IPv4 Address: $0.005/hour. Data processing fees are extra but negligible for a demo. |
| **SQS Queues** | `orders`, `orders_dlq` | $0.00 | $0.00 | AWS SQS free tier includes 1 million requests per month. |
| **ECR Repositories** | `producer`, `consumer`, `api` | $0.00 | $0.10 | Storage is $0.10/GB-month. Assuming 1 GB total image storage for demo. |
| **Auxiliary (KMS/CW)** | 1 KMS Key, CloudWatch Log Group, IAM Roles | $0.002 | $1.50 | KMS key is $1.00/month. CloudWatch log ingestion is $0.50/GB. IAM roles are free. |
| **TOTAL (with Spot Nodes)** | | **~$0.197 / hr** | **~$144.06 / mo** | Best for cost-effective demo environments. |
| **TOTAL (On-Demand Nodes)** | | **~$0.255 / hr** | **~$186.55 / mo** | Used if Spot capacity is unavailable. |

---

## 3. Database Sizing Validation

* **Instance Class**: Confirmed. `instance_class = var.db_instance_class` which defaults to `db.t3.micro` (defined in [variables.tf](file:///c:/Users/omglo/.gemini/antigravity-ide/scratch/ecommerce-platform/infra/variables.tf#L19-L23)).
* **Availability configuration**: Confirmed. `multi_az = false` in [rds.tf](file:///c:/Users/omglo/.gemini/antigravity-ide/scratch/ecommerce-platform/infra/rds.tf#L45). It will deploy in a single Availability Zone to minimize cost.

---

## 4. EKS Node Group Configuration

* **Instance Type**: Confirmed. Set to `["t3.medium"]` in [variables.tf](file:///c:/Users/omglo/.gemini/antigravity-ide/scratch/ecommerce-platform/infra/variables.tf#L49-L53).
  > [!TIP]
  > For EKS, `t3.medium` (2 vCPUs, 4 GiB memory) is the minimum recommended instance class. Smaller classes (like `t3.micro` or `t3.small`) severely limit the maximum number of network interfaces (ENIs) and IP addresses that can be allocated, meaning you cannot run more than a few pods before running out of IPs.
* **Spot Instances**: Confirmed. `eks_node_capacity_type` is set to `"SPOT"` by default in [variables.tf](file:///c:/Users/omglo/.gemini/antigravity-ide/scratch/ecommerce-platform/infra/variables.tf#L55-L59), allowing you to save up to 70% on worker node compute costs.

---

## 5. Terraform Initialization & Plan Run

Terraform initialized successfully and generated an execution plan for **68 resources to add**.

* **Full Log File**: You can view the complete, untruncated plan output here: [terraform_plan.txt](file:///C:/Users/omglo/.gemini/antigravity-ide/brain/8686f69c-131a-44ca-bbc4-e28ff41ec7ad/terraform_plan.txt)
* **Plan Summary**:
  ```text
  Plan: 68 to add, 0 to change, 0 to destroy.

  Changes to Outputs:
    + ecr_repository_url_api      = (known after apply)
    + ecr_repository_url_consumer = (known after apply)
    + ecr_repository_url_producer = (known after apply)
    + eks_cluster_endpoint        = (known after apply)
    + eks_cluster_name            = "ecommerce-platform"
    + rds_endpoint                = (known after apply)
    + sqs_dlq_url                 = (known after apply)
    + sqs_queue_url               = (known after apply)
  ```
