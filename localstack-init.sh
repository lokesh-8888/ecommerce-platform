#!/bin/bash
echo "Creating LocalStack SQS queues..."
awslocal sqs create-queue --queue-name orders
awslocal sqs create-queue --queue-name orders-dlq
echo "LocalStack SQS queues created successfully!"
