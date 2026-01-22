"""pytest configuration and fixtures for fraud agent tests."""
import pytest
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, patch, MagicMock

from main import app


@pytest.fixture
def client():
    """Create a test client for the FastAPI app."""
    return TestClient(app)


@pytest.fixture
def sample_request():
    """Sample fraud request for testing."""
    return {
        "transaction_id": "tx_test_001",
        "user_id": "user_test",
        "amount": 2500.0,
        "currency": "USD",
    }


@pytest.fixture
def sample_high_risk_request():
    """High-risk fraud request for testing."""
    return {
        "transaction_id": "tx_high_risk",
        "user_id": "user_high_risk",
        "amount": 50000.0,
        "currency": "USD",
        "document_image": None,
    }
