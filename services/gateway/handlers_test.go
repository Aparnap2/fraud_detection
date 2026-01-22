package main

import (
	"bytes"
	"encoding/json"
	"io"
	"net/http/httptest"
	"testing"

	"github.com/gofiber/fiber/v2"
)

// ============================================================================
// Unit Tests for Fraud Rules Engine
// ============================================================================

func TestEvaluateRules_HighAmount_Blocks(t *testing.T) {
	// Arrange
	req := FraudRequest{
		UserID:     "user_123",
		Amount:     15000.0,
		Currency:   "USD",
		MerchantID: "merchant_1",
	}

	// Act
	riskScore, decision, reasoning := evaluateRules(nil, req)

	// Assert
	if decision != "BLOCK" {
		t.Errorf("Expected BLOCK for high amount, got %s", decision)
	}
	if riskScore < 0.9 {
		t.Errorf("Expected high risk score for BLOCK, got %f", riskScore)
	}
	if reasoning == "" {
		t.Error("Expected reasoning for BLOCK decision")
	}
}

func TestEvaluateRules_NormalAmount_Allows(t *testing.T) {
	// Arrange
	req := FraudRequest{
		UserID:     "user_123",
		Amount:     100.0,
		Currency:   "USD",
		MerchantID: "merchant_1",
	}

	// Act
	riskScore, decision, _ := evaluateRules(nil, req)

	// Assert
	if decision != "ALLOW" {
		t.Errorf("Expected ALLOW for normal amount, got %s", decision)
	}
	if riskScore > 0.3 {
		t.Errorf("Expected low risk score for ALLOW, got %f", riskScore)
	}
}

func TestEvaluateRules_HighRiskCurrency_Challenges(t *testing.T) {
	// Arrange
	testCases := []struct {
		currency string
	}{
		{"XMR"},
		{"TRX"},
	}

	for _, tc := range testCases {
		req := FraudRequest{
			UserID:   "user_123",
			Amount:   100.0,
			Currency: tc.currency,
		}

		// Act
		_, decision, _ := evaluateRules(nil, req)

		// Assert
		if decision != "CHALLENGE" {
			t.Errorf("Expected CHALLENGE for currency %s, got %s", tc.currency, decision)
		}
	}
}

// ============================================================================
// Handler Integration Tests
// ============================================================================

func TestHandleFraudEvaluation_Success(t *testing.T) {
	// Arrange
	app := fiber.New()
	app.Post("/api/v1/evaluate", handleFraudEvaluation(nil, nil))

	payload := FraudRequest{
		TransactionID: "tx_test_001",
		UserID:        "user_123",
		Amount:        500.0,
		Currency:      "USD",
	}
	body, _ := json.Marshal(payload)

	req := httptest.NewRequest("POST", "/api/v1/evaluate", bytes.NewReader(body))
	req.Header.Set("Content-Type", "application/json")

	// Act
	resp, err := app.Test(req, -1)

	// Assert
	if err != nil {
		t.Fatalf("Request failed: %v", err)
	}
	if resp.StatusCode != 200 {
		t.Errorf("Expected status 200, got %d", resp.StatusCode)
	}

	var respBody FraudResponse
	bodyBytes, _ := io.ReadAll(resp.Body)
	json.Unmarshal(bodyBytes, &respBody)

	if respBody.TransactionID == "" {
		t.Error("Expected transaction_id in response")
	}
	if respBody.Action == "" {
		t.Error("Expected action in response")
	}
	if respBody.LatencyMs < 0 {
		t.Error("Expected non-negative latency")
	}
}

func TestHandleFraudEvaluation_InvalidBody(t *testing.T) {
	// Arrange
	app := fiber.New()
	app.Post("/api/v1/evaluate", handleFraudEvaluation(nil, nil))

	req := httptest.NewRequest("POST", "/api/v1/evaluate", bytes.NewReader([]byte("invalid json")))
	req.Header.Set("Content-Type", "application/json")

	// Act
	resp, err := app.Test(req, -1)

	// Assert
	if err != nil {
		t.Fatalf("Request failed: %v", err)
	}
	if resp.StatusCode != 400 {
		t.Errorf("Expected status 400 for invalid body, got %d", resp.StatusCode)
	}
}

func TestHandleHealth_ReturnsHealthy(t *testing.T) {
	// Arrange
	app := fiber.New()
	app.Get("/api/v1/health", handleHealth)

	req := httptest.NewRequest("GET", "/api/v1/health", nil)

	// Act
	resp, err := app.Test(req, -1)

	// Assert
	if err != nil {
		t.Fatalf("Request failed: %v", err)
	}
	if resp.StatusCode != 200 {
		t.Errorf("Expected status 200, got %d", resp.StatusCode)
	}
}

// ============================================================================
// Edge Cases
// ============================================================================

func TestEvaluateRules_ZeroAmount(t *testing.T) {
	// Arrange
	req := FraudRequest{
		UserID:   "user_123",
		Amount:   0,
		Currency: "USD",
	}

	// Act
	_, decision, _ := evaluateRules(nil, req)

	// Assert - Zero amount should still pass (not suspicious by default)
	if decision != "ALLOW" {
		t.Errorf("Expected ALLOW for zero amount, got %s", decision)
	}
}

func TestEvaluateRules_NegativeAmount(t *testing.T) {
	// Arrange
	req := FraudRequest{
		UserID:   "user_123",
		Amount:   -100.0,
		Currency: "USD",
	}

	// Act
	riskScore, decision, reasoning := evaluateRules(nil, req)

	// Assert - Negative amount should be flagged
	if decision == "ALLOW" {
		t.Errorf("Expected CHALLENGE or BLOCK for negative amount, got %s", decision)
	}
	t.Logf("Negative amount: risk=%f, decision=%s, reasoning=%s", riskScore, decision, reasoning)
}

// ============================================================================
// Benchmark Tests
// ============================================================================

func BenchmarkEvaluateRules(b *testing.B) {
	req := FraudRequest{
		UserID:     "user_123",
		Amount:     500.0,
		Currency:   "USD",
		MerchantID: "merchant_1",
	}

	b.ResetTimer()
	for i := 0; i < b.N; i++ {
		evaluateRules(nil, req)
	}
}

func BenchmarkHandleFraudEvaluation(b *testing.B) {
	app := fiber.New()
	app.Post("/api/v1/evaluate", handleFraudEvaluation(nil, nil))

	payload := FraudRequest{
		TransactionID: "tx_bench",
		UserID:        "user_123",
		Amount:        500.0,
		Currency:      "USD",
	}
	body, _ := json.Marshal(payload)

	b.ResetTimer()
	for i := 0; i < b.N; i++ {
		req := httptest.NewRequest("POST", "/api/v1/evaluate", bytes.NewReader(body))
		req.Header.Set("Content-Type", "application/json")
		app.Test(req, -1)
	}
}
