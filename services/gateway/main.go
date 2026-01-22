package main

import (
	"fmt"
	"log"
	"os"
	"time"

	"github.com/gofiber/fiber/v2"
	"github.com/gofiber/fiber/v2/middleware/cors"
	"github.com/gofiber/fiber/v2/middleware/logger"
	"github.com/gofiber/fiber/v2/middleware/recover"
)

// Config holds environment configuration
type Config struct {
	RedisURL    string `env:"REDIS_URL" default:"redis://localhost:6379"`
	DatabaseURL string `env:"DATABASE_URL" default:"postgres://postgres:postgres@localhost:5432/fraud_detection"`
	OllamaURL   string `env:"OLLAMA_URL" default:"http://localhost:11434"`
	ServerPort  string `env:"PORT" default:"8080"`
}

func main() {
	cfg := Config{
		RedisURL:    getEnvOrDefault("REDIS_URL", "redis://fraud-redis:6379"),
		DatabaseURL: getEnvOrDefault("DATABASE_URL", "postgres://postgres:postgres@fraud-db:5432/fraud_detection"),
		OllamaURL:   getEnvOrDefault("OLLAMA_URL", "http://fraud-ollama:11434"),
		ServerPort:  getEnvOrDefault("PORT", "8080"),
	}

	app := fiber.New(fiber.Config{
		AppName:      "Fraud Detection Gateway (Tier-0)",
		ReadTimeout:  5 * time.Second,
		WriteTimeout: 10 * time.Second,
		ErrorHandler: customErrorHandler,
	})

	// Middleware
	app.Use(recover.New())
	app.Use(logger.New(logger.Config{
		Format: "[${time}] ${status} - ${latency} ${method} ${path}\n",
	}))
	app.Use(cors.New())

	// Initialize components (Phase 1: Redis Rules Engine)
	redisClient := initRedis(cfg.RedisURL)
	if redisClient == nil {
		log.Printf("Warning: Redis not available, running in memory mode")
	}

	db := initPostgres(cfg.DatabaseURL)
	if db == nil {
		log.Printf("Warning: PostgreSQL not available")
	}

	// Handlers
	api := app.Group("/api/v1")
	api.Post("/evaluate", handleFraudEvaluation(redisClient, db))
	api.Get("/health", handleHealth)

	app.Get("/", func(c *fiber.Ctx) error {
		return c.JSON(fiber.Map{
			"service":  "Fraud Detection Gateway",
			"tier":     "Tier-0 (Fast Gate)",
			"status":   "running",
			"version":  "0.1.0",
		})
	})

	log.Printf("Starting Fraud Gateway on port %s", cfg.ServerPort)
	if err := app.Listen(fmt.Sprintf(":%s", cfg.ServerPort)); err != nil {
		log.Fatalf("Server failed: %v", err)
	}
}

func customErrorHandler(c *fiber.Ctx, err error) error {
	code := fiber.StatusInternalServerError
	if e, ok := err.(*fiber.Error); ok {
		code = e.Code
	}
	return c.Status(code).JSON(fiber.Map{
		"error": err.Error(),
	})
}

func getEnvOrDefault(key, defaultVal string) string {
	if val := getEnv(key); val != "" {
		return val
	}
	return defaultVal
}

func getEnv(key string) string {
	return os.Getenv(key)
}
