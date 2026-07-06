# --- IAM Policy Documents ---

# Producer SQS Send Policy
data "aws_iam_policy_document" "producer_sqs" {
  statement {
    effect = "Allow"
    actions = [
      "sqs:SendMessage",
      "sqs:GetQueueUrl",
      "sqs:GetQueueAttributes"
    ]
    resources = [
      aws_sqs_queue.orders.arn
    ]
  }
}

# Consumer SQS Receive/Delete Policy & DLQ Send Policy
data "aws_iam_policy_document" "consumer_sqs" {
  statement {
    effect = "Allow"
    actions = [
      "sqs:ReceiveMessage",
      "sqs:DeleteMessage",
      "sqs:GetQueueUrl",
      "sqs:GetQueueAttributes",
      "sqs:ChangeMessageVisibility"
    ]
    resources = [
      aws_sqs_queue.orders.arn
    ]
  }

  statement {
    effect = "Allow"
    actions = [
      "sqs:SendMessage",
      "sqs:GetQueueUrl",
      "sqs:GetQueueAttributes"
    ]
    resources = [
      aws_sqs_queue.orders_dlq.arn
    ]
  }
}

# --- IAM Policies ---

resource "aws_iam_policy" "producer_sqs" {
  name        = "${var.project_name}-producer-sqs-policy"
  description = "Permissions for producer microservice to write to SQS"
  policy      = data.aws_iam_policy_document.producer_sqs.json
}

resource "aws_iam_policy" "consumer_sqs" {
  name        = "${var.project_name}-consumer-sqs-policy"
  description = "Permissions for consumer microservice to read from SQS and write to DLQ"
  policy      = data.aws_iam_policy_document.consumer_sqs.json
}

# --- EKS IRSA Trust Policies ---

# Producer Assume Role Trust Policy
data "aws_iam_policy_document" "producer_assume_role" {
  statement {
    actions = ["sts:AssumeRoleWithWebIdentity"]
    effect  = "Allow"

    condition {
      test     = "StringEquals"
      variable = "${module.eks.oidc_provider}:sub"
      values   = ["system:serviceaccount:ecommerce:ecommerce-producer-sa"]
    }

    condition {
      test     = "StringEquals"
      variable = "${module.eks.oidc_provider}:aud"
      values   = ["sts.amazonaws.com"]
    }

    principals {
      identifiers = [module.eks.oidc_provider_arn]
      type        = "Federated"
    }
  }
}

# Consumer Assume Role Trust Policy
data "aws_iam_policy_document" "consumer_assume_role" {
  statement {
    actions = ["sts:AssumeRoleWithWebIdentity"]
    effect  = "Allow"

    condition {
      test     = "StringEquals"
      variable = "${module.eks.oidc_provider}:sub"
      values   = ["system:serviceaccount:ecommerce:ecommerce-consumer-sa"]
    }

    condition {
      test     = "StringEquals"
      variable = "${module.eks.oidc_provider}:aud"
      values   = ["sts.amazonaws.com"]
    }

    principals {
      identifiers = [module.eks.oidc_provider_arn]
      type        = "Federated"
    }
  }
}

# --- IAM Roles for Service Accounts ---

resource "aws_iam_role" "producer" {
  name               = "${var.project_name}-producer-irsa"
  assume_role_policy = data.aws_iam_policy_document.producer_assume_role.json
}

resource "aws_iam_role" "consumer" {
  name               = "${var.project_name}-consumer-irsa"
  assume_role_policy = data.aws_iam_policy_document.consumer_assume_role.json
}

# --- Policy Attachments ---

resource "aws_iam_role_policy_attachment" "producer_sqs" {
  role       = aws_iam_role.producer.name
  policy_arn = aws_iam_policy.producer_sqs.arn
}

resource "aws_iam_role_policy_attachment" "consumer_sqs" {
  role       = aws_iam_role.consumer.name
  policy_arn = aws_iam_policy.consumer_sqs.arn
}
