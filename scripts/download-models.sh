#!/bin/bash
# Download and cache Ollama models for fraud detection

set -e

echo "Downloading Nomic embed model..."
docker exec fraud-ollama ollama pull nomic-embed-text:v1.5

echo "Downloading Qwen Coder (Arbiter)..."
docker exec fraud-ollama ollama pull qwen2.5-coder:3b

echo "Downloading LightOnOCR (Multimodal)..."
docker exec fraud-ollama ollama pull aipib/LightOnOCR-1B-1025:latest

echo "All models downloaded successfully!"
