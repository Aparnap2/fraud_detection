"""
Tier-1 Agentic Fraud Detection Service

This service handles deep fraud analysis using multi-agent consensus:
- Consistency Agent: Behavioral drift detection via Qdrant
- Multimodal Agent: Document OCR via LightOnOCR
- Arbiter Agent: Final decision via qwen2.5-coder
"""

import asyncio
import json
import logging
import os
import time
from contextlib import asynccontextmanager
from datetime import datetime
from enum import Enum
from typing import Optional

import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

# Configure structured logging
logging.basicConfig(
    level=logging.INFO,
    format='{"time": "%(asctime)s", "level": "%(levelname)s", "message": "%(message)s"}',
)
logger = logging.getLogger(__name__)


# ============================================================================
# Configuration
# ============================================================================

DATABASE_URL = os.getenv("DATABASE_URL", "postgres://postgres:postgres@localhost:5432/fraud_detection")
QDRANT_URL = os.getenv("QDRANT_URL", "http://localhost:6333")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")


# ============================================================================
# Pydantic Models
# ============================================================================

class Verdict(str, Enum):
    ALLOW = "ALLOW"
    CHALLENGE = "CHALLENGE"
    BLOCK = "BLOCK"


class FraudRequest(BaseModel):
    transaction_id: str
    user_id: str
    amount: float
    currency: str = "USD"
    document_image: Optional[str] = None  # Base64 encoded


class ReasoningTrace(BaseModel):
    summary: str
    confidence_scores: dict[str, float] = Field(default_factory=dict)
    primary_fraud_vector: str = ""


class FraudResponse(BaseModel):
    transaction_id: str
    verdict: Verdict
    reasoning_trace: ReasoningTrace
    audit_hash: str
    latency_ms: int


# ============================================================================
# Agent Components
# ============================================================================

class ConsistencyAgent:
    """Checks behavioral drift using Qdrant + Nomic embeddings."""

    def __init__(self):
        self.embedding_url = f"{OLLAMA_URL}/api/embeddings"
        self.qdrant_url = QDRANT_URL

    async def check_drift(self, user_id: str, behavior_text: str) -> float:
        """Returns drift score (0.0 = normal, 1.0 = anomaly)."""
        try:
            async with httpx.AsyncClient() as client:
                # Get embedding from Nomic
                resp = await client.post(
                    self.embedding_url,
                    json={
                        "model": "nomic-embed-text:v1.5",
                        "prompt": behavior_text,
                    },
                    timeout=10.0,
                )
                resp.raise_for_status()
                embedding = resp.json()["embedding"]

                # Search Qdrant
                search_resp = await client.post(
                    f"{self.qdrant_url}/collections/user_baselines/points/search",
                    json={
                        "vector": embedding,
                        "limit": 1,
                        "filter": {"must": [{"key": "user_id", "match": {"value": user_id}}]},
                    },
                )

                if search_resp.status_code == 404:
                    return 1.0  # New user, high uncertainty

                results = search_resp.json().get("result", [])
                if not results:
                    return 1.0

                return 1.0 - results[0].get("score", 0.0)
        except Exception as e:
            logger.warning(f"Consistency agent error: {e}")
            return 0.5  # Default to middle ground on error


class MultimodalAgent:
    """Extracts data from ID documents using LightOnOCR."""

    def __init__(self):
        self.ocr_url = f"{OLLAMA_URL}/api/generate"

    async def extract_document(self, image_b64: str) -> dict:
        """Extracts name, DOB, and document ID from image."""
        try:
            async with httpx.AsyncClient() as client:
                resp = await client.post(
                    self.ocr_url,
                    json={
                        "model": "aipib/LightOnOCR-1B-1025:latest",
                        "prompt": "Extract Name, Date of Birth, and Document ID from this image. Return as JSON.",
                        "images": [image_b64],
                    },
                    timeout=30.0,
                )
                resp.raise_for_status()
                raw = resp.json().get("response", "")

                # Attempt JSON parse, fallback to raw
                try:
                    data = json.loads(raw)
                except json.JSONDecodeError:
                    data = {"raw_ocr": raw}

                return data
        except Exception as e:
            logger.warning(f"Multimodal agent error: {e}")
            return {"error": str(e)}


class ArbiterAgent:
    """Makes final fraud decision using qwen2.5-coder."""

    def __init__(self):
        self.llm_url = f"{OLLAMA_URL}/api/generate"

    async def decide(
        self,
        drift_score: float,
        ocr_data: dict,
        amount: float,
    ) -> tuple[Verdict, str, dict[str, float]]:
        """Returns verdict, reasoning, and confidence scores."""
        try:
            async with httpx.AsyncClient() as client:
                # Construct prompt based on PRD rules
                prompt = f"""
You are a fraud detection arbiter. Analyze these signals:

1. Behavioral Drift Score: {drift_score} (0=normal, 1=anomaly)
2. Document OCR Data: {json.dumps(ocr_data)}
3. Transaction Amount: ${amount}

Rules:
- If Drift > 0.7, verdict is CHALLENGE
- If OCR failed/empty, verdict is BLOCK
- Otherwise ALLOW

Return a JSON object with:
- "verdict": "ALLOW" | "CHALLENGE" | "BLOCK"
- "reasoning": one sentence summary
- "confidence": float between 0 and 1
- "confidence_scores": {{"drift": float, "ocr": float, "amount": float}}
"""

                resp = await client.post(
                    self.llm_url,
                    json={
                        "model": "qwen2.5-coder:3b",
                        "prompt": prompt,
                        "format": "json",
                        "stream": False,
                    },
                    timeout=30.0,
                )
                resp.raise_for_status()

                result = resp.json().get("response", "{}")
                try:
                    data = json.loads(result)
                except json.JSONDecodeError:
                    data = {"verdict": "ALLOW", "reasoning": "Parse error, defaulting to ALLOW"}

                verdict = Verdict(data.get("verdict", "ALLOW"))
                confidence_scores = data.get("confidence_scores", {"drift": 0.5, "ocr": 0.5, "amount": 0.5})

                return verdict, data.get("reasoning", ""), confidence_scores

        except Exception as e:
            logger.warning(f"Arbiter agent error: {e}")
            return Verdict.ALLOW, "Error in analysis, defaulting to ALLOW", {"error": 1.0}


# ============================================================================
# LangGraph Workflow
# ============================================================================

async def run_tier1_analysis(request: FraudRequest) -> FraudResponse:
    """Executes the multi-agent fraud analysis workflow."""
    start = time.time()

    # Initialize agents
    consistency = ConsistencyAgent()
    multimodal = MultimodalAgent()
    arbiter = ArbiterAgent()

    # Run agents in parallel where possible
    drift_task = consistency.check_drift(
        request.user_id,
        f"mouse_velocity:0.4, typing_speed:40wpm, amount:${request.amount}",
    )

    ocr_task = None
    if request.document_image:
        ocr_task = multimodal.extract_document(request.document_image)

    # Await parallel tasks
    drift_score = await drift_task
    ocr_data = await ocr_task if ocr_task else {}

    # Get arbiter decision
    verdict, reasoning, confidence_scores = await arbiter.decide(drift_score, ocr_data, request.amount)

    latency_ms = int((time.time() - start) * 1000)

    # Generate audit hash (simplified - in production use proper crypto)
    import hashlib
    audit_input = f"{request.transaction_id}:{verdict.value}:{reasoning}:{datetime.utcnow().isoformat()}"
    audit_hash = hashlib.sha256(audit_input.encode()).hexdigest()[:16]

    return FraudResponse(
        transaction_id=request.transaction_id,
        verdict=verdict,
        reasoning_trace=ReasoningTrace(
            summary=reasoning,
            confidence_scores=confidence_scores,
            primary_fraud_vector="drift" if drift_score > 0.7 else "none",
        ),
        audit_hash=audit_hash,
        latency_ms=latency_ms,
    )


# ============================================================================
# FastAPI App
# ============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Initialize Qdrant collection if needed
    try:
        async with httpx.AsyncClient() as client:
            await client.put(
                f"{QDRANT_URL}/collections/user_baselines",
                json={"vectors": {"size": 768, "distance": "Cosine"}},
                timeout=5.0,
            )
            logger.info("Qdrant collection initialized")
    except Exception as e:
        logger.warning(f"Qdrant init skipped: {e}")
    yield


app = FastAPI(
    title="Fraud Detection Tier-1 Agent",
    description="Multi-agent fraud analysis using LangGraph + Ollama",
    version="0.1.0",
    lifespan=lifespan,
)


@app.get("/health")
async def health():
    return {"status": "healthy", "tier": "tier1", "timestamp": datetime.utcnow().isoformat()}


@app.post("/api/v1/analyze", response_model=FraudResponse)
async def analyze(request: FraudRequest):
    """Main entry point for Tier-1 fraud analysis."""
    logger.info(f"Processing transaction {request.transaction_id}")

    try:
        result = await asyncio.wait_for(
            run_tier1_analysis(request),
            timeout=30.0,  # Initial: 5s, increased for cold model loads
        )
        return result
    except asyncio.TimeoutError:
        raise HTTPException(status_code=504, detail="Analysis timeout")


@app.get("/")
async def root():
    return {
        "service": "Fraud Detection Tier-1 Agent",
        "status": "running",
        "version": "0.1.0",
    }
