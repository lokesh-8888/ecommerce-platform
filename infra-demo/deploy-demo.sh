#!/bin/bash
# deploy-demo.sh - Deploy the microservices to a single EC2 instance

KEY_PATH=$1
EC2_IP=$2

if [ -z "$KEY_PATH" ] || [ -z "$EC2_IP" ]; then
    echo "Usage: ./deploy-demo.sh <path-to-ssh-key-pem> <ec2-public-ip>"
    echo "Example: ./deploy-demo.sh ~/.ssh/my-key.pem 13.233.10.42"
    exit 1
fi

echo "=========================================================="
echo " Starting Single-Instance Demo Deploy to $EC2_IP"
echo "=========================================================="

# 1. Build images locally
echo "Step 1: Building local Docker images..."
docker compose build --no-cache

# 2. Save images to archive
echo "Step 2: Archiving Docker images to tar files..."
mkdir -p ./dist
docker save -o ./dist/producer.tar ecommerce-platform-producer:latest
docker save -o ./dist/consumer.tar ecommerce-platform-consumer:latest
docker save -o ./dist/api.tar ecommerce-platform-api:latest

# 3. Copy files to EC2 via SCP
echo "Step 3: Transferring files to EC2 instance..."
scp -i "$KEY_PATH" \
  docker-compose.yml \
  infra-demo/nginx.conf \
  ./sql/schema.sql \
  ./sql/seed.sql \
  ./dist/producer.tar \
  ./dist/consumer.tar \
  ./dist/api.tar \
  ubuntu@"$EC2_IP":/home/ubuntu/

if [ $? -ne 0 ]; then
    echo "Error: File transfer failed."
    exit 1
fi

# 4. Run docker load and compose on server via SSH
echo "Step 4: Loading docker images and launching environment on EC2..."
ssh -i "$KEY_PATH" ubuntu@"$EC2_IP" << 'EOF'
  echo "Installing Nginx proxy..."
  sudo mv /home/ubuntu/nginx.conf /etc/nginx/sites-available/default
  sudo systemctl restart nginx

  echo "Loading archived Docker images..."
  docker load -i /home/ubuntu/producer.tar
  docker load -i /home/ubuntu/consumer.tar
  docker load -i /home/ubuntu/api.tar

  echo "Cleaning up tar files to free space..."
  rm /home/ubuntu/producer.tar /home/ubuntu/consumer.tar /home/ubuntu/api.tar

  # Re-route compose db mounting pathways locally on the server
  mkdir -p /home/ubuntu/sql
  mv /home/ubuntu/schema.sql /home/ubuntu/sql/schema.sql
  mv /home/ubuntu/seed.sql /home/ubuntu/sql/seed.sql

  echo "Starting docker-compose orchestration stack..."
  docker compose down --remove-orphans || true
  docker compose up -d

  echo "Orchestration stack started!"
  docker compose ps
EOF

echo "=========================================================="
echo " Deployment Complete!"
echo " Access your API at: http://$EC2_IP/"
echo "=========================================================="
