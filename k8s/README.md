# Kubernetes Manifests

This directory contains YAML files for deploying the application services onto a Kubernetes cluster.

## Planned Manifests

- `postgres-deployment.yaml`: Database server deployment and persistent volume claims.
- `kafka-deployment.yaml`: Kafka broker and Zookeeper statefulsets/deployments.
- `producer-deployment.yaml`: Order producer daemonset/deployment.
- `consumer-deployment.yaml`: Order consumer scaling deployment.
- `api-deployment.yaml`: FastAPI service and ingress.
- `configmaps.yaml` & `secrets.yaml`: Shared environment configurations.
