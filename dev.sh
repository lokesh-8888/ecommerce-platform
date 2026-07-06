#!/bin/bash
# dev.sh - Development Helper Script for Ecommerce Platform orchestration

COMMAND=$1

case "$COMMAND" in
  build)
    echo "Building all microservice Docker images..."
    docker compose build
    ;;
  
  start)
    echo "Starting all services (database, localstack, and python microservices)..."
    docker compose up -d
    echo "Services started in the background."
    echo "Run './dev.sh logs' to follow the logs."
    ;;
    
  stop)
    echo "Stopping all services..."
    docker compose stop
    ;;

  logs)
    echo "Tailing logs for all services (press Ctrl+C to exit)..."
    docker compose logs -f
    ;;
    
  down)
    echo "Tearing down the environment and wiping all data volumes..."
    docker compose down -v
    echo "Environment wiped."
    ;;

  status)
    echo "Checking service container statuses..."
    docker compose ps
    ;;
    
  *)
    echo "Usage: ./dev.sh [build|start|stop|logs|down|status]"
    echo ""
    echo "Commands:"
    echo "  build   - Build Docker images for producer, consumer, and api"
    echo "  start   - Launch all containers in background"
    echo "  stop    - Stop running containers"
    echo "  logs    - Tail container logs"
    echo "  down    - Stop containers and remove volumes (wipes DB and SQS queues)"
    echo "  status  - Print compose service status"
    exit 1
    ;;
esac
