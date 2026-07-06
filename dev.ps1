# dev.ps1 - PowerShell Helper Script for Ecommerce Platform orchestration

param (
    [Parameter(Mandatory=$true, Position=0)]
    [ValidateSet("build", "start", "stop", "logs", "down", "status")]
    [string]$Command
)

switch ($Command) {
    "build" {
        Write-Host "Building all microservice Docker images..." -ForegroundColor Cyan
        docker compose build
    }
    "start" {
        Write-Host "Starting all services (database, localstack, and python microservices)..." -ForegroundColor Cyan
        docker compose up -d
        Write-Host "Services started in the background." -ForegroundColor Green
        Write-Host "Run '.\dev.ps1 logs' to follow the logs."
    }
    "stop" {
        Write-Host "Stopping all services..." -ForegroundColor Cyan
        docker compose stop
    }
    "logs" {
        Write-Host "Tailing logs for all services (press Ctrl+C to exit)..." -ForegroundColor Cyan
        docker compose logs -f
    }
    "down" {
        Write-Host "Tearing down the environment and wiping all data volumes..." -ForegroundColor Cyan
        docker compose down -v
        Write-Host "Environment wiped." -ForegroundColor Green
    }
    "status" {
        Write-Host "Checking service container statuses..." -ForegroundColor Cyan
        docker compose ps
    }
}
