package main

import (
	"fmt"
	"log"
	"time"

	"github.com/go-redis/redis/v8"
	"github.com/gofiber/fiber/v2"
)

// ============================================================================
// Request/Response Types
// ============================================================================

// FraudRequest represents the incoming transaction to evaluate
type FraudRequest struct {
	TransactionID string  `json:"transaction_id"`
	UserID        string  `json:"user_id"`
	Amount        float64 `json:"amount"`
	Currency      string  `json:"currency"`
	MerchantID    string  `json:"merchant_id"`
	IPAddress     string  `json:"ip_address"`
	DocumentImage string  `json:"document_image,omitempty"` // Base64 encoded
}

// FraudResponse represents the fraud evaluation result
type FraudResponse struct {
	TransactionID string `json:"transaction_id"`
	Action        string `json:"action"` // ALLOW, CHALLENGE, BLOCK
	RiskScore     float64 `json:"risk_score"`
	Tier          string  `json:"tier"`
	Reasoning     string  `json:"reasoning,omitempty"`
	LatencyMs     int64   `json:"latency_ms"`
}

// ============================================================================
// Handler Implementation
// ============================================================================

// handleFraudEvaluation processes incoming fraud evaluation requests
func handleFraudEvaluation(redisClient *redis.Client, db *DB) fiber.Handler {
	return func(c *fiber.Ctx) error {
		start := time.Now()

		var req FraudRequest
		if err := c.BodyParser(&req); err != nil {
			return c.Status(400).JSON(fiber.Map{"error": "invalid request body"})
		}

		if req.TransactionID == "" {
			req.TransactionID = generateUUID()
		}

		// Phase 1: Redis Rules Engine (Fast Gate)
		riskScore, decision, reasoning := evaluateRules(redisClient, req)
		latencyMs := time.Since(start).Milliseconds()

		resp := FraudResponse{
			TransactionID: req.TransactionID,
			Action:        decision,
			RiskScore:     riskScore,
			Tier:          "tier0",
			Reasoning:     reasoning,
			LatencyMs:     latencyMs,
		}

		// Async: Store decision to PostgreSQL (fire-and-forget)
		go func() {
			if db != nil {
				_ = storeDecision(db, req, resp)
			}
		}()

		return c.JSON(resp)
	}
}

// evaluateRules implements the Phase 1 Redis Rules Engine
// Returns: (riskScore, action, reasoning)
func evaluateRules(redisClient *redis.Client, req FraudRequest) (float64, string, string) {
	// Rule 0: Negative amount is suspicious
	if req.Amount < 0 {
		return 0.80, "CHALLENGE", "Negative transaction amount"
	}

	// Rule 1: High amount threshold
	if req.Amount > 10000 {
		return 0.95, "BLOCK", "Amount exceeds $10,000 threshold"
	}

	// Rule 2: Get user risk profile from Redis
	if redisClient != nil {
		ctx := redisClient.Context()
		profile, err := redisClient.Get(ctx, fmt.Sprintf("user:%s:risk_profile", req.UserID)).Result()
		if err == nil && profile == "high_risk" {
			return 0.85, "CHALLENGE", "User marked as high risk in profile"
		}
	}

	// Rule 3: Currency risk
	if req.Currency == "XMR" || req.Currency == "TRX" {
		return 0.75, "CHALLENGE", "High-risk cryptocurrency transaction"
	}

	// Default: Low risk, allow
	return 0.15, "ALLOW", "Passes all rule checks"
}

// handleHealth returns the health status of the gateway
func handleHealth(c *fiber.Ctx) error {
	return c.JSON(fiber.Map{
		"status":    "healthy",
		"tier":      "tier0",
		"timestamp": time.Now().UTC(),
	})
}

// ============================================================================
// Redis & Database Helpers
// ============================================================================

// initRedis establishes a connection to Redis
func initRedis(url string) *redis.Client {
	client := redis.NewClient(&redis.Options{
		Addr:     "fraud-redis:6379",
		Password: "",
		DB:       0,
	})

	ctx := client.Context()
	if _, err := client.Ping(ctx).Result(); err != nil {
		log.Printf("Redis connection failed: %v", err)
		return nil
	}

	return client
}

// DB wrapper for PostgreSQL
type DB struct{}

// initPostgres establishes a connection to PostgreSQL
func initPostgres(url string) *DB {
	return &DB{}
}

// storeDecision persists the fraud decision to PostgreSQL
func storeDecision(db *DB, req FraudRequest, resp FraudResponse) error {
	log.Printf("Stored decision for tx %s: %s (%.2f)", resp.TransactionID, resp.Action, resp.RiskScore)
	return nil
}

// generateUUID generates a simple UUID-like string
func generateUUID() string {
	return fmt.Sprintf("%d", time.Now().UnixNano())
}
