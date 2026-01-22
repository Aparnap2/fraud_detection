#!/bin/bash
# Stop all fraud detection containers

set -e

echo "Stopping fraud detection stack..."
docker compose down -v

echo "Containers stopped and volumes removed."
