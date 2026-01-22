# Tier-1 Fraud Detection Agent Service
FastAPI-based agentic layer for fraud evaluation using LangGraph + Ollama.

## Architecture
- **FastAPI**: HTTP interface for receiving Tier-0 callbacks
- **LangGraph**: Multi-agent orchestration (Consistency, Multimodal, Arbiter)
- **Ollama**: Local LLM inference (qwen2.5-coder, nomic-embed-text)
- **Qdrant**: Vector storage for behavioral embeddings
- **PostgreSQL**: Audit log persistence

## Environment Variables
```env
DATABASE_URL=postgres://postgres:postgres@fraud-db:5432/fraud_detection
QDRANT_URL=http://fraud-qdrant:6333
OLLAMA_URL=http://fraud-ollama:11434
```

## Running
```bash
uv run uvicorn main:app --host 0.0.0.0 --port 8081
```
