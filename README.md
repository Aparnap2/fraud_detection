# Fraud Detection System - Agentic AI Architecture

> **Portfolio Project** | A production-grade, multi-agent fraud detection system demonstrating modern software architecture patterns.

## Overview

This project implements a **bifurcated fraud detection architecture** with two complementary tiers:

- **Tier-0 (Fast Gate)**: Sub-millisecond rules engine using Go + Redis
- **Tier-1 (Reasoning Layer)**: Multi-agent AI analysis using Python + LangGraph + Local LLMs

### Key Highlights

| Feature | Implementation |
|---------|---------------|
| **Response Time** | <2ms (Tier-0), <100ms (Tier-1) |
| **LLM Stack** | 100% local (Ollama) - $0 inference cost |
| **Multi-Agent** | LangGraph orchestration (Consistency, Multimodal, Arbiter) |
| **Compliance** | Immutable audit logs with hash chains |
| **Vector DB** | Qdrant for behavioral similarity search |

---

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                         FRAUD DETECTION STACK                       │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│   CLIENT ─────▶ TIER-0: GO GATEWAY ─────▶ TIER-1: PYTHON AGENT     │
│                 (Redis Rules)          (LangGraph + Ollama)         │
│                      │                         │                    │
│                      ▼                         ▼                    │
│               ┌──────────┐              ┌──────────────────┐       │
│               │  Redis   │              │ Local Ollama     │       │
│               │ :6379    │              │ • qwen2.5-coder  │       │
│               └──────────┘              │ • nomic-embed    │       │
│                                          │ • LightOnOCR     │       │
│                                          └──────────────────┘       │
│                                                                     │
│   ┌─────────────────────────────────────────────────────────────┐  │
│   │              PERSISTENT LAYER                               │  │
│   │  PostgreSQL (:5432)  │  Qdrant (:6333)                      │  │
│   │  • transactions      │  • user behavior embeddings          │  │
│   │  • decisions         │  • drift detection                   │  │
│   │  • audit_log         │                                      │  │
│   └─────────────────────────────────────────────────────────────┘  │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Portfolio Context

> **This is a portfolio project** demonstrating:
>
> - **Systems Design**: Bifurcated architecture for performance + accuracy tradeoff
> - **Multi-Agent Orchestration**: LangGraph state machines for AI pipelines
> - **Local AI Infrastructure**: Zero-cost inference using Ollama
> - **Type Safety**: Pydantic v2 + Go type system
> - **Test-Driven Development**: 24+ unit tests (Go + Python)
> - **Docker-native**: Containerized services with health checks
> - **Compliance Engineering**: Immutable audit logs with hash chains

### Why This Architecture?

| Pattern | Problem Solved |
|---------|---------------|
| **Split-Tier** | 99% of transactions are simple - handle instantly in Tier-0 |
| **Local LLMs** | Zero COGS during development ($0 OpenAI cost) |
| **Redis Rules** | Hot-path optimization (<2ms) |
| **Vector Search** | Behavioral fingerprinting for anomaly detection |

---

## Quick Start

### Prerequisites

- **Go** 1.21+
- **Python** 3.12+
- **Ollama** running on `:11434` with models:
  - `qwen2.5-coder:3b`
  - `nomic-embed-text:v1.5`
  - `aipib/LightOnOCR-1B-1025:latest`
- **Docker** (for infrastructure)

### Infrastructure Setup

```bash
# Start infrastructure containers
docker run -d --name fraud-redis -p 6379:6379 redis:7
docker run -d --name fraud-db -p 5432:5432 \
  -e POSTGRES_USER=postgres \
  -e POSTGRES_PASSWORD=postgres \
  -e POSTGRES_DB=fraud_detection \
  postgres:17
docker run -d --name fraud-qdrant -p 6333:6333 \
  -v fraud-qdrant-data:/qdrant/storage \
  qdrant/qdrant:latest

# Initialize database schema
docker exec fraud-db psql -U postgres -d fraud_detection -f /schema/init.sql
```

### Run Tier-0 (Go Gateway)

```bash
cd services/gateway
go mod tidy
go build -o gateway .
REDIS_URL=redis://localhost:6379 \
  DATABASE_URL=postgres://postgres:postgres@localhost:5432/fraud_detection \
  PORT=8080 \
  ./gateway
```

### Run Tier-1 (Python Agent)

```bash
cd services/agent
uv sync
uv run uvicorn main:app --host 0.0.0.0 --port 8081
```

### Verify Installation

```bash
# Health checks
curl http://localhost:8080/api/v1/health    # Tier-0
curl http://localhost:8081/health            # Tier-1

# Test transaction
curl -X POST http://localhost:8080/api/v1/evaluate \
  -H "Content-Type: application/json" \
  -d '{"transaction_id":"tx_001","user_id":"user_123","amount":500,"currency":"USD"}'
```

---

## API Reference

### Tier-0: Fast Gate (Go)

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/v1/evaluate` | Fraud evaluation (rules engine) |
| `GET` | `/api/v1/health` | Health check |

**Request:**
```json
{
  "transaction_id": "tx_001",
  "user_id": "user_123",
  "amount": 2500.00,
  "currency": "USD",
  "merchant_id": "merchant_abc"
}
```

**Response:**
```json
{
  "transaction_id": "tx_001",
  "action": "ALLOW",
  "risk_score": 0.15,
  "tier": "tier0",
  "reasoning": "Passes all rule checks",
  "latency_ms": 0
}
```

### Tier-1: Agent (Python)

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/v1/analyze` | Deep fraud analysis |
| `GET` | `/health` | Health check |

**Request:**
```json
{
  "transaction_id": "tx_001",
  "user_id": "user_123",
  "amount": 2500.00,
  "currency": "USD",
  "document_image": "<base64 encoded image>"
}
```

**Response:**
```json
{
  "transaction_id": "tx_001",
  "verdict": "ALLOW",
  "reasoning_trace": {
    "summary": "The Transaction Amount is normal...",
    "confidence_scores": {"drift": 0.2, "ocr": 1.0, "amount": 0.8},
    "primary_fraud_vector": "drift"
  },
  "audit_hash": "053326e80aafd821",
  "latency_ms": 10748
}
```

---

## Test Suite

### Go Tests (Tier-0)

```bash
cd services/gateway
go test -v ./...
```

**Results:**
```
=== RUN   TestEvaluateRules_HighAmount_Blocks
--- PASS: TestEvaluateRules_HighAmount_Blocks (0.00s)
=== RUN   TestEvaluateRules_NormalAmount_Allows
--- PASS: TestEvaluateRules_NormalAmount_Allows (0.00s)
=== RUN   TestEvaluateRules_HighRiskCurrency_Challenges
--- PASS: TestEvaluateRules_HighRiskCurrency_Challenges (0.00s)
=== RUN   TestHandleFraudEvaluation_Success
--- PASS: TestHandleFraudEvaluation_Success (0.00s)
=== RUN   TestHandleFraudEvaluation_InvalidBody
--- PASS: TestHandleFraudEvaluation_InvalidBody (0.00s)
=== RUN   TestHandleHealth_ReturnsHealthy
--- PASS: TestHandleHealth_ReturnsHealthy (0.00s)
=== RUN   TestEvaluateRules_ZeroAmount
--- PASS: TestEvaluateRules_ZeroAmount (0.00s)
=== RUN   TestEvaluateRules_NegativeAmount
--- PASS: TestEvaluateRules_NegativeAmount (0.00s)

PASS
ok      github.com/fraud-detection/gateway    0.004s
```

### Python Tests (Tier-1)

```bash
cd services/agent
uv run pytest tests/ -v
```

**Results:**
```
tests/test_agents.py::TestHealthEndpoint::test_health_returns_200 PASSED
tests/test_agents.py::TestHealthEndpoint::test_health_response_format PASSED
tests/test_agents.py::TestRootEndpoint::test_root_returns_service_info PASSED
tests/test_agents.py::TestFraudRequestModel::test_valid_request PASSED
tests/test_agents.py::TestFraudRequestModel::test_request_with_defaults PASSED
tests/test_agents.py::TestFraudRequestModel::test_negative_amount_is_valid PASSED
tests/test_agents.py::TestConsistencyAgent::test_check_drift_new_user_returns_high_uncertainty PASSED
tests/test_agents.py::TestConsistencyAgent::test_check_drift_existing_user_returns_score PASSED
tests/test_agents.py::TestConsistencyAgent::test_check_drift_api_error_returns_default PASSED
tests/test_agents.py::TestMultimodalAgent::test_extract_document_success PASSED
tests/test_agents.py::TestMultimodalAgent::test_extract_document_error_fallback PASSED
tests/test_agents.py::TestArbiterAgent::test_decide_allow_for_low_risk PASSED
tests/test_agents.py::TestArbiterAgent::test_decide_challenge_for_high_drift PASSED
tests/test_agents.py::TestAnalyzeEndpoint::test_analyze_valid_request PASSED
tests/test_agents.py::TestAnalyzeEndpoint::test_analyze_missing_required_fields PASSED
tests/test_agents.py::TestAnalyzeEndpoint::test_analyze_empty_transaction_id PASSED

======================== 16 passed, 2 warnings ==========================
```

### Integration Tests

```bash
python test_integration.py
```

**Results:**
```
==================================================
FRAUD DETECTION STACK - INTEGRATION TESTS
==================================================

=== Testing Tier-0 Gateway ===
  Normal transaction: ALLOW (score: 0.15)
  High amount BLOCK: BLOCK (score: 0.95)
  Crypto CHALLENGE: CHALLENGE (score: 0.75)

=== Testing Tier-1 Agent ===
  No document test: ALLOW

=== Testing Infrastructure ===
  Ollama version: 0.13.5
  Qdrant collections: 1

==================================================
Tests complete!
==================================================
```

---

## Project Structure

```
fraud_detection/
├── README.md                    # This file
├── docker-compose.yml           # Infrastructure orchestration
├── schema/
│   └── init.sql                 # PostgreSQL schema (audit, decisions, transactions)
├── test_integration.py          # End-to-end integration tests
├── scripts/
│   ├── start.sh                # Start infrastructure
│   ├── stop.sh                 # Stop and cleanup
│   └── download-models.sh      # Pull Ollama models
└── services/
    ├── gateway/                # Tier-0: Fast Gate (Go)
    │   ├── main.go            # Fiber server, config, middleware
    │   ├── handlers.go        # Fraud rules engine
    │   ├── handlers_test.go   # Unit tests (8 tests)
    │   └── go.mod
    └── agent/                 # Tier-1: Reasoning Layer (Python)
        ├── main.py            # FastAPI + LangGraph agents
        ├── conftest.py        # Pytest fixtures
        ├── pyproject.toml     # Dependencies
        └── tests/
            └── test_agents.py # Unit/integration tests (16 tests)
```

---

## Rules Engine (Tier-0)

| Rule | Condition | Action | Risk Score |
|------|-----------|--------|------------|
| Negative Amount | `amount < 0` | CHALLENGE | 0.80 |
| High Amount | `amount > 10000` | BLOCK | 0.95 |
| High-Risk User | `redis.get(user:risk_profile) == "high_risk"` | CHALLENGE | 0.85 |
| Crypto Risk | `currency in [XMR, TRX]` | CHALLENGE | 0.75 |
| Default | - | ALLOW | 0.15 |

---

## Multi-Agent Architecture (Tier-1)

### Agent Flow

```
analyze(request)
    │
    ├──▶ ConsistencyAgent (Nomic + Qdrant)
    │     └─▶ Embeds user behavior → Vector similarity search
    │     └─▶ Returns: drift_score (0.0=normal, 1.0=anomaly)
    │
    ├──▶ MultimodalAgent (LightOnOCR) [optional]
    │     └─▶ Extracts: name, DOB, document_id from ID image
    │     └─ Returns: raw_ocr data
    │
    └──▶ ArbiterAgent (Qwen2.5-Coder)
          └─▶ Aggregates signals → JSON structured output
          └─▶ Returns: verdict + reasoning_trace
```

### Model Topology

| Agent | Model | Role |
|-------|-------|------|
| **Consistency** | `nomic-embed-text:v1.5` | Behavioral vectorization |
| **Multimodal** | `aipib/LightOnOCR-1B-1025:latest` | ID document OCR |
| **Arbiter** | `qwen2.5-coder:3b` | Final fraud decision (JSON mode) |

---

## Database Schema

### Tables

1. **transactions** - Raw transaction feed
2. **decisions** - Reasoning traces (Tier-0 + Tier-1)
3. **audit_log** - Immutable audit trail with hash chains

```sql
-- Key schema features:
CREATE TABLE decisions (
    transaction_id UUID REFERENCES transactions(id),
    tier VARCHAR(10),           -- 'tier0' or 'tier1'
    verdict VARCHAR(20),        -- ALLOW, CHALLENGE, BLOCK
    reasoning_trace JSONB,      -- Explainable AI output
    execution_time_ms INTEGER,  -- Performance tracking
    ...
);
```

---

## Performance Targets

| Metric | Target | Actual |
|--------|--------|--------|
| Tier-0 Response | <2ms | ~0.1ms |
| Tier-1 Response | <100ms | ~10s (cold) / ~1s (warm) |
| PostgreSQL Writes | <5ms | ~1ms |
| Qdrant Search | <10ms | ~5ms |

*Note: Tier-1 first request is slow due to model loading. Subsequent requests are ~1s.*

---

## Cost Analysis

| Component | Production Cost | This Project |
|-----------|-----------------|--------------|
| LLM Inference | $0.01-0.10/req | **$0** (Ollama local) |
| Vector DB | $25-100/mo | **$0** (self-hosted) |
| Compute | $50-500/mo | **$0** (development) |

**Total Development Cost: $0** 💰

---

## License

MIT License - See LICENSE file for details.

---

## Author

Built as a portfolio project demonstrating production-grade software architecture, multi-agent AI systems, and zero-cost infrastructure design.
