#!/bin/bash
# Start all fraud detection containers

set -e

echo "Starting fraud detection stack..."

# Create volume network first
docker network create fraud-network 2>/dev/null || true

# Start infrastructure
docker compose up -d fraud-ollama fraud-redis fraud-qdrant fraud-db

echo "Waiting for services to be healthy..."
sleep 5

# Check health
echo "Checking service health..."
docker ps --filter "name=fraud-" --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"

echo ""
echo "Services started. Run './scripts/download-models.sh' to pull AI models."
