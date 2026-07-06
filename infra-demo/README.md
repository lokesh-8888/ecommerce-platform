# Single-Instance Lightweight Demo Deployment

This directory contains the configurations and automation scripts to deploy the entire E-commerce Platform onto a **single AWS EC2 Instance** (costing ~$5-$10/month) rather than a full Kubernetes EKS cluster (~$100+/month).

## Rationale
- **The EKS Path (Production)**: Demonstrates enterprise-readiness, container orchestration, Horizontal Pod Autoscaling (HPA), namespace separation, and security integrations.
- **The EC2 Demo Path (Low-Cost)**: Offers a lightweight, always-on demonstration environment with a static public IP/DNS to share with stakeholders without incurring high cloud hosting fees.

---

## Architecture Setup
A single Ubuntu virtual server running:
- **Nginx (Host Reverse Proxy)**: Receives traffic on port 80/443 and proxy-passes it locally to port 8000.
- **Docker Compose Stack**: Orchestrates the database, LocalStack SQS queue, producer daemon, consumer worker, and API service containerized inside a shared network.

---

## Deployment Steps

### 1. Provision Infrastructure
1. Initialize Terraform and create the instance:
   ```bash
   cd infra-demo/
   terraform init
   terraform apply -var="key_name=your-aws-ssh-key-name"
   ```
2. Note the outputs:
   - `demo_public_ip`: Your static Elastic IP (e.g. `13.233.10.42`)

### 2. Build and Deploy Apps
Run the deployment script from the project root. This script will build your Docker images locally, package them, copy the configuration files and SQL scripts to the server via SCP, and run them using Docker Compose:

```bash
# Run from repository root
./infra-demo/deploy-demo.sh /path/to/your/aws-key.pem <ec2-public-ip>
```

### 3. Verify Connections
Access the REST API directly in your browser or shell at:
`http://<ec2-public-ip>/orders`

---

## Enabling HTTPS (Let's Encrypt SSL)
Once you map a custom domain (e.g. `demo.yourdomain.com`) to the EC2 Elastic IP, you can configure SSL for free:
1. SSH into the instance:
   ```bash
   ssh -i /path/to/key.pem ubuntu@<ec2-public-ip>
   ```
2. Generate certificates using Certbot:
   ```bash
   sudo apt install certbot python3-certbot-nginx -y
   sudo certbot --nginx -d demo.yourdomain.com
   ```

---

## Tearing Down (Cost Warning)
To stop billing for the EC2 instance and Elastic IP:
```bash
cd infra-demo/
terraform destroy -var="key_name=your-aws-ssh-key-name"
```
