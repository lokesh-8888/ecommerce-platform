output "eks_cluster_name" {
  description = "Name of the EKS Cluster"
  value       = module.eks.cluster_name
}

output "eks_cluster_endpoint" {
  description = "EKS Cluster API Endpoint"
  value       = module.eks.cluster_endpoint
}

output "rds_endpoint" {
  description = "RDS Postgres DB endpoint connection string"
  value       = aws_db_instance.postgres.endpoint
}

output "sqs_queue_url" {
  description = "URL of the primary SQS orders queue"
  value       = aws_sqs_queue.orders.url
}

output "sqs_dlq_url" {
  description = "URL of the SQS orders dead-letter queue"
  value       = aws_sqs_queue.orders_dlq.url
}

output "ecr_repository_url_producer" {
  description = "Repository URL of the producer service ECR"
  value       = aws_ecr_repository.producer.repository_url
}

output "ecr_repository_url_consumer" {
  description = "Repository URL of the consumer service ECR"
  value       = aws_ecr_repository.consumer.repository_url
}

output "ecr_repository_url_api" {
  description = "Repository URL of the API service ECR"
  value       = aws_ecr_repository.api.repository_url
}
