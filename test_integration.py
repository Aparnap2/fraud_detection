#!/usr/bin/env python3
"""
Integration test script for Fraud Detection Stack
Tests the full flow from Tier-0 to Tier-1
"""

import asyncio
import base64
import json
import sys

import httpx

TIER0_URL = "http://localhost:8080"
TIER1_URL = "http://localhost:8081"
OLLAMA_URL = "http://localhost:11434"


async def test_tier0():
    """Test the Go Tier-0 gateway."""
    print("\n=== Testing Tier-0 Gateway ===")

    test_cases = [
        {"user_id": "user_123", "amount": 500, "currency": "USD", "description": "Normal transaction"},
        {"user_id": "user_456", "amount": 15000, "currency": "USD", "description": "High amount BLOCK"},
        {"user_id": "user_789", "amount": 100, "currency": "XMR", "description": "Crypto CHALLENGE"},
    ]

    async with httpx.AsyncClient() as client:
        for tx in test_cases:
            try:
                resp = await client.post(
                    f"{TIER0_URL}/api/v1/evaluate",
                    json={
                        "transaction_id": f"tx_{tx['user_id']}_{tx['amount']}",
                        **tx,
                    },
                    timeout=5.0,
                )
                data = resp.json()
                print(f"  {tx['description']}: {data['action']} (score: {data['risk_score']})")
            except Exception as e:
                print(f"  {tx['description']}: ERROR - {e}")


async def test_tier1():
    """Test the Python Tier-1 agent."""
    print("\n=== Testing Tier-1 Agent ===")

    async with httpx.AsyncClient() as client:
        # Test without document
        try:
            resp = await client.post(
                f"{TIER1_URL}/api/v1/analyze",
                json={
                    "transaction_id": "tx_test_001",
                    "user_id": "user_test",
                    "amount": 2500.0,
                    "currency": "USD",
                },
                timeout=10.0,
            )
            data = resp.json()
            print(f"  No document: {data['verdict']}")
            print(f"    Reasoning: {data['reasoning_trace']['summary']}")
            print(f"    Latency: {data['latency_ms']}ms")
        except Exception as e:
            print(f"  No document test: ERROR - {e}")


async def test_ollama():
    """Test Ollama is responding."""
    print("\n=== Testing Ollama ===")

    async with httpx.AsyncClient() as client:
        try:
            resp = await client.get(f"{OLLAMA_URL}/api/version", timeout=5.0)
            print(f"  Ollama version: {resp.json().get('version', 'unknown')}")
        except Exception as e:
            print(f"  Ollama: ERROR - {e}")


async def test_qdrant():
    """Test Qdrant vector DB."""
    print("\n=== Testing Qdrant ===")

    async with httpx.AsyncClient() as client:
        try:
            resp = await client.get(f"{OLLAMA_URL.replace('11434', '6333')}/collections", timeout=5.0)
            print(f"  Qdrant collections: {len(resp.json().get('result', {}).get('collections', []))}")
        except Exception as e:
            print(f"  Qdrant: ERROR - {e}")


async def main():
    print("=" * 50)
    print("FRAUD DETECTION STACK - INTEGRATION TESTS")
    print("=" * 50)

    await asyncio.gather(
        test_tier0(),
        test_tier1(),
        test_ollama(),
        test_qdrant(),
    )

    print("\n" + "=" * 50)
    print("Tests complete!")
    print("=" * 50)


if __name__ == "__main__":
    asyncio.run(main())
