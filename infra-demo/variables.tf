variable "aws_region" {
  description = "AWS region to deploy resources in"
  type        = string
  default     = "ap-south-1" # Mumbai, India
}

variable "project_name" {
  description = "Project name prefix for resources"
  type        = string
  default     = "ecommerce-demo"
}

variable "environment" {
  description = "Deployment environment tag value"
  type        = string
  default     = "demo-ec2"
}

variable "instance_type" {
  description = "Instance type for the demo server"
  type        = string
  default     = "t3.small" # t3.small is recommended to accommodate localstack, postgres, and 3 python app containers. Change to t3.micro for free tier if desired.
}

variable "key_name" {
  description = "Name of the existing AWS SSH key pair to access the EC2 instance"
  type        = string
}

variable "ssh_allowed_cidr" {
  description = "CIDR range allowed to SSH into the instance"
  type        = string
  default     = "0.0.0.0/0" # WARNING: Change this to your local IP (e.g. 203.0.113.5/32) in production for security.
}
