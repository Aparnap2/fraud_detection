"""Unit tests for the Fraud Detection Tier-1 Agent."""
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from fastapi.testclient import TestClient
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from main import app, ConsistencyAgent, MultimodalAgent, ArbiterAgent, FraudRequest, Verdict


class TestHealthEndpoint:
    """Tests for the /health endpoint."""

    def test_health_returns_200(self):
        """Health endpoint should return 200 OK."""
        client = TestClient(app)
        response = client.get("/health")
        assert response.status_code == 200

    def test_health_response_format(self):
        """Health response should have correct format."""
        client = TestClient(app)
        response = client.get("/health")
        data = response.json()
        assert data["status"] == "healthy"
        assert data["tier"] == "tier1"
        assert "timestamp" in data


class TestRootEndpoint:
    """Tests for the root endpoint."""

    def test_root_returns_service_info(self):
        """Root endpoint should return service info."""
        client = TestClient(app)
        response = client.get("/")
        data = response.json()
        assert data["service"] == "Fraud Detection Tier-1 Agent"
        assert data["status"] == "running"


class TestFraudRequestModel:
    """Tests for the FraudRequest Pydantic model."""

    def test_valid_request(self):
        """Valid request should parse correctly."""
        req = FraudRequest(
            transaction_id="tx_001",
            user_id="user_123",
            amount=100.0,
            currency="USD",
        )
        assert req.transaction_id == "tx_001"
        assert req.user_id == "user_123"
        assert req.amount == 100.0
        assert req.currency == "USD"

    def test_request_with_defaults(self):
        """Request should have correct defaults."""
        req = FraudRequest(
            transaction_id="tx_001",
            user_id="user_123",
            amount=100.0,
        )
        assert req.currency == "USD"
        assert req.document_image is None

    def test_negative_amount_is_valid(self):
        """Negative amounts are allowed (business logic handles it)."""
        # Pydantic doesn't reject negative floats by default
        req = FraudRequest(
            transaction_id="tx_001",
            user_id="user_123",
            amount=-100.0,
        )
        assert req.amount == -100.0


class TestConsistencyAgent:
    """Tests for the ConsistencyAgent."""

    @pytest.mark.asyncio
    async def test_check_drift_new_user_returns_high_uncertainty(self):
        """New users should return high drift score (uncertainty)."""
        agent = ConsistencyAgent()

        with patch("main.httpx.AsyncClient") as mock_client:
            mock_instance = AsyncMock()
            # First call returns embedding, second call returns 404 for Qdrant
            mock_instance.post.side_effect = [
                MagicMock(
                    status_code=200,
                    json=MagicMock(return_value={"embedding": [0.1] * 768}),
                ),
                MagicMock(
                    status_code=404,
                    json=MagicMock(return_value={}),
                ),
            ]
            mock_client.return_value.__aenter__.return_value = mock_instance

            score = await agent.check_drift("new_user", "mouse_velocity:0.5")

            assert score == 1.0  # High uncertainty for new user

    @pytest.mark.asyncio
    async def test_check_drift_existing_user_returns_score(self):
        """Existing users should return drift score."""
        agent = ConsistencyAgent()

        with patch("main.httpx.AsyncClient") as mock_client:
            mock_instance = AsyncMock()
            # First call returns embedding, second call returns Qdrant match
            mock_instance.post.side_effect = [
                MagicMock(
                    status_code=200,
                    json=MagicMock(return_value={"embedding": [0.1] * 768}),
                ),
                MagicMock(
                    status_code=200,
                    json=MagicMock(return_value={
                        "result": [{"score": 0.9}]
                    }),
                ),
            ]
            mock_client.return_value.__aenter__.return_value = mock_instance

            score = await agent.check_drift("existing_user", "mouse_velocity:0.4")

            # Score should be 1.0 - 0.9 = 0.1 (low drift)
            assert score == pytest.approx(0.1)

    @pytest.mark.asyncio
    async def test_check_drift_api_error_returns_default(self):
        """API errors should return default score."""
        agent = ConsistencyAgent()

        with patch("main.httpx.AsyncClient") as mock_client:
            mock_instance = AsyncMock()
            mock_instance.post.side_effect = Exception("Connection failed")
            mock_client.return_value.__aenter__.return_value = mock_instance

            score = await agent.check_drift("any_user", "mouse_velocity:0.5")

            # Should return default 0.5 on error
            assert score == 0.5


class TestMultimodalAgent:
    """Tests for the MultimodalAgent."""

    @pytest.mark.asyncio
    async def test_extract_document_success(self):
        """Document extraction should return parsed data."""
        agent = MultimodalAgent()

        with patch("main.httpx.AsyncClient") as mock_client:
            mock_instance = AsyncMock()
            mock_instance.post.return_value = MagicMock(
                status_code=200,
                json=MagicMock(return_value={
                    "response": '{"name": "John Doe", "dob": "1990-01-01"}'
                }),
            )
            mock_client.return_value.__aenter__.return_value = mock_instance

            result = await agent.extract_document("base64_image_data")

            assert "name" in result
            assert result["name"] == "John Doe"

    @pytest.mark.asyncio
    async def test_extract_document_error_fallback(self):
        """Errors should return error dict."""
        agent = MultimodalAgent()

        with patch("main.httpx.AsyncClient") as mock_client:
            mock_instance = AsyncMock()
            mock_instance.post.side_effect = Exception("Connection failed")
            mock_client.return_value.__aenter__.return_value = mock_instance

            result = await agent.extract_document("base64_image_data")

            assert "error" in result


class TestArbiterAgent:
    """Tests for the ArbiterAgent."""

    @pytest.mark.asyncio
    async def test_decide_allow_for_low_risk(self):
        """Low risk inputs should result in ALLOW."""
        agent = ArbiterAgent()

        with patch("main.httpx.AsyncClient") as mock_client:
            mock_instance = AsyncMock()
            mock_instance.post.return_value = MagicMock(
                status_code=200,
                json=MagicMock(return_value={
                    "response": '{"verdict": "ALLOW", "reasoning": "Low risk transaction", "confidence_scores": {"drift": 0.1, "ocr": 0.9, "amount": 0.2}}'
                }),
            )
            mock_client.return_value.__aenter__.return_value = mock_instance

            verdict, reasoning, scores = await agent.decide(
                drift_score=0.1,
                ocr_data={"name": "John"},
                amount=100.0,
            )

            assert verdict == Verdict.ALLOW
            assert "Low risk" in reasoning

    @pytest.mark.asyncio
    async def test_decide_challenge_for_high_drift(self):
        """High drift score should result in CHALLENGE."""
        agent = ArbiterAgent()

        with patch("main.httpx.AsyncClient") as mock_client:
            mock_instance = AsyncMock()
            mock_instance.post.return_value = MagicMock(
                status_code=200,
                json=MagicMock(return_value={
                    "response": '{"verdict": "CHALLENGE", "reasoning": "Behavioral drift detected", "confidence_scores": {"drift": 0.8, "ocr": 0.9, "amount": 0.3}}'
                }),
            )
            mock_client.return_value.__aenter__.return_value = mock_instance

            verdict, reasoning, scores = await agent.decide(
                drift_score=0.8,  # High drift
                ocr_data={"name": "John"},
                amount=100.0,
            )

            assert verdict == Verdict.CHALLENGE


class TestAnalyzeEndpoint:
    """Integration tests for the /analyze endpoint."""

    def test_analyze_valid_request(self):
        """Valid analyze request should return fraud response."""
        client = TestClient(app)

        with patch("main.run_tier1_analysis") as mock_analysis:
            from main import FraudResponse, ReasoningTrace, Verdict
            mock_analysis.return_value = FraudResponse(
                transaction_id="tx_001",
                verdict=Verdict.ALLOW,
                reasoning_trace=ReasoningTrace(
                    summary="Low risk",
                    confidence_scores={"drift": 0.1},
                ),
                audit_hash="abc123",
                latency_ms=50,
            )

            response = client.post(
                "/api/v1/analyze",
                json={
                    "transaction_id": "tx_001",
                    "user_id": "user_123",
                    "amount": 100.0,
                    "currency": "USD",
                },
            )

            assert response.status_code == 200
            data = response.json()
            assert data["transaction_id"] == "tx_001"
            assert "verdict" in data
            assert "reasoning_trace" in data
            assert "audit_hash" in data

    def test_analyze_missing_required_fields(self):
        """Missing required fields should return 422."""
        client = TestClient(app)

        response = client.post(
            "/api/v1/analyze",
            json={
                "transaction_id": "tx_001",
                # Missing user_id and amount
            },
        )

        assert response.status_code == 422

    def test_analyze_empty_transaction_id(self):
        """Empty transaction_id should be accepted."""
        client = TestClient(app)

        with patch("main.run_tier1_analysis") as mock_analysis:
            from main import FraudResponse, ReasoningTrace, Verdict
            mock_analysis.return_value = FraudResponse(
                transaction_id="tx_generated",
                verdict=Verdict.ALLOW,
                reasoning_trace=ReasoningTrace(summary="test"),
                audit_hash="abc123",
                latency_ms=50,
            )

            response = client.post(
                "/api/v1/analyze",
                json={
                    "transaction_id": "",
                    "user_id": "user_123",
                    "amount": 100.0,
                },
            )

            # Should still return 200 with the mocked response
            assert response.status_code == 200
