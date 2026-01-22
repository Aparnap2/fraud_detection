As your Strategic Financial Advisor, I have synthesized this into a high-margin, enterprise-grade deployment plan. This project demonstrates **Inference Econometrics**: maximizing the "intelligence per dollar" by balancing high-speed Go logic with high-reasoning Python agents.

***

## 1. Enterprise Architecture & Process Map
The system uses a **Bifurcated Decision Engine**. The Go service acts as a "Fast Gate," while the Python service provides the "Reasoning Trace."

### Process Map (The "Split-Execution" Flow)
1.  **Ingress:** Payment request hits `gateway-go`.
2.  **Tier-0 (2ms):** Go loads the user’s risk profile from Redis and executes a local **ONNX** model.
3.  **Tier-1 (Parallel/Async):** Gateway triggers `orchestrator-py` via gRPC/Streaming. 
4.  **Multi-Agent Consensus:**
    *   **Agent A (Consistency):** Checks Qdrant for behavioral drift.
    *   **Agent B (Multimodal):** **LightOnOCR-2-1B** analyzes the live ID/Video.
5.  **Arbiter:** LangGraph merges signals, generates a "Reasoning Trace," and writes an immutable hash-chained audit log.
6.  **Intervention:** If Tier-1 finds critical fraud (Deepfake), it triggers a "Step-Up" auth or retroactive block.

***

## 2. Core User Stories & SOPs
| Role | User Story | SOP Action |
| :--- | :--- | :--- |
| **Risk Analyst** | I want a "Reasoning Trace" for every flag. | Open the `ReasoningTrace` UI; verify the weight of the behavioral drift vs. the deepfake score. |
| **Compliance** | I need an immutable audit log of all actions. | Execute the `audit_verify` script to check hash-chain integrity for the transaction range. |
| **Founder** | I need to maintain 70%+ Gross Margin. | Review the **Inference-Adjusted Gross Margin** dashboard in Arize Phoenix to flag "Quiet Erosion" (token leaks). |

***

## 3. Data Model & Types (Protobuf/Go)
We use **Protobuf** to ensure type-safe, low-latency communication between Go and Python.

```protobuf
// shared/proto/fraud.proto
syntax = "proto3";

message FraudRequest {
  string transaction_id = 1;
  double amount = 2;
  string user_id = 3;
  bytes document_image = 4; // For LightOnOCR
}

message ReasoningTrace {
  string summary = 1;
  map<string, double> confidence_scores = 2;
  string primary_fraud_vector = 3;
}

message FraudResponse {
  enum Action { ALLOW = 0; CHALLENGE = 1; BLOCK = 2; }
  Action action = 1;
  ReasoningTrace trace = 2;
  string audit_hash = 3;
}
```

***

## 4. Implementation Code (Tier-0 Go)
This Go snippet handles the sub-2ms inference using ONNX.

```go
// services/gateway-go/internal/engine/onnx.go
package engine

import (
    "github.com/owulveryck/onnx-go"
    "github.com/owulveryck/onnx-go/backend/x/onnxruntime"
)

func ExecuteTier0(features []float32) (float32, error) {
    // 1. Load pre-compiled ONNX model
    backend := onnxruntime.NewRuntime()
    model, _ := onnx.NewModel(backend)
    
    // 2. Set input tensor
    inputT := onnx.NewTensor(features)
    model.SetInput("input", inputT)
    
    // 3. Fast execution (target <1ms)
    err := model.Run()
    output, _ := model.GetOutput("output")
    
    return output.GetData().([]float32)[0], err
}
```

***

## 5. Dev Plan & Evaluation Checklist

### Phase 1: The Fast Gate (Weeks 1-2)
*   Build Go service with `Fiber`.
*   Export Scikit-Learn fraud model to `.onnx`.
*   **Checklist:** P99 Latency < 2ms; Redis feature retrieval < 0.5ms.

### Phase 2: Agentic Layer (Weeks 3-5)
*   Implement **LangGraph** orchestrator.
*   Integrate **LightOnOCR-2-1B** for ID verification  [huggingface](https://huggingface.co/lightonai/LightOnOCR-2-1B-base).
*   Connect **Qdrant** for behavioral embeddings.
*   **Checklist:** Successful "Reasoning Trace" generation; 90%+ accuracy on synthetic deepfakes.

### Phase 3: Observability & Evals (Weeks 6-8)
*   Connect **Arize Phoenix** for trace visualization.
*   Write **DeepEval** test cases for "Faithfulness" (Is the reason based on real data?).
*   **Checklist:** Unit tests > 90% coverage; E2E tests for "Step-Up" flow; Audit log hash verification.

***

## 6. Testing Suite (The "Enterprise Standard")
*   **Unit (Go):** Test the ONNX wrapper for memory leaks and race conditions.
*   **E2E (System):** Simulate a transaction → Check if Tier-1 retroactively updates the Postgres `decisions` table.
*   **LLM Eval (Quality):**
    *   **Consistency Test:** Does the agent give the same reason for the same fraud signal 10 times in a row?
    *   **Cost Test:** Assert that the Tier-1 run never exceeds 4,000 tokens (Protecting the **Profit First** goal).

**Final Strategic Note:** Always prioritize the **Tier-0** local decision. If the Tier-1 agent (which uses more tokens and costs more) fails to respond within your 100ms window, the system must default to the high-speed Go decision to prevent payment failure. This is the hallmark of a Senior Agentic Engineer.
