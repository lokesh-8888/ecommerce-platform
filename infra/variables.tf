variable "aws_region" {
  description = "AWS region to deploy resources in"
  type        = string
  default     = "ap-south-1"
}

variable "project_name" {
  description = "Project name prefix for resources"
  type        = string
  default     = "ecommerce-platform"
}

variable "environment" {
  description = "Deployment environment tag value"
  type        = string
  default     = "demo"
}

variable "db_instance_class" {
  description = "The database instance type"
  type        = string
  default     = "db.t3.micro"
}

variable "db_allocated_storage" {
  description = "DB allocated storage size in GB"
  type        = number
  default     = 20
}

variable "db_name" {
  description = "PostgreSQL initial database name"
  type        = string
  default     = "ecommerce"
}

variable "db_username" {
  description = "Master username for PostgreSQL database"
  type        = string
  default     = "postgres"
}

variable "db_password" {
  description = "Master password for PostgreSQL database. Should be set via terraform.tfvars or env vars, never committed."
  type        = string
  sensitive   = true
}

variable "eks_node_instance_types" {
  description = "Instance types for EKS managed node group"
  type        = list(string)
  default     = ["t3.medium"]
}

variable "eks_node_capacity_type" {
  description = "Capacity type for EKS managed node group (SPOT or ON_DEMAND)"
  type        = string
  default     = "SPOT"
}
