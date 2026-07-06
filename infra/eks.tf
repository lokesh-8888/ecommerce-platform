module "eks" {
  source  = "terraform-aws-modules/eks/aws"
  version = "~> 20.0"

  cluster_name    = var.project_name
  cluster_version = "1.30"

  cluster_endpoint_public_access = true

  vpc_id     = module.vpc.vpc_id
  subnet_ids = module.vpc.private_subnets

  eks_managed_node_groups = {
    workers = {
      min_size     = 2
      max_size     = 3
      desired_size = 2

      instance_types = var.eks_node_instance_types
      capacity_type  = var.eks_node_capacity_type

      labels = {
        Environment = var.environment
      }
    }
  }

  enable_cluster_creator_admin_permissions = true
}
