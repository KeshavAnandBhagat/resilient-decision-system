# Resilient Decision System

A Configurable Workflow Decision Platform capable of processing incoming requests, evaluating complex rules, maintaining state, handling failures, and providing deep auditability.

## Architecture & System Design
The system follows a modular, decoupled architecture to ensure extensibility and low coupling:
1.  **API Layer (FastAPI):** Handles HTTP intake, schema validation (via Pydantic), and enforces Idempotency using headers.
2.  **Workflow Engine:** The orchestrator. It acts as a State Machine, loading workflows purely from JSON configurations rather than hardcoded logic.
3.  **Rule Evaluator:** Processes domain-specific checks dynamically based on the configuration state.
4.  **External Simulator:** A resilient wrapper demonstrating retry policies (with backoff) for external third-party API dependencies.
5.  **Audit Logger:** Records a full event history of inputs, rules triggered, and state transitions for complete explainability.

## Trade-offs & Assumptions
* **Idempotency & State Storage:** For this hackathon scope, state and idempotency keys are stored in memory (`dict`). In a production environment, this would be replaced with a distributed cache like Redis (for idempotency) and a relational database like PostgreSQL (for workflow state and audit logs) to ensure persistence across distributed nodes.
* **Configuration Management:** Workflows are loaded from local `.json` files at startup. In production, this would be fetched from a configuration service or database to allow live reloads without restarting the application.
* **Synchronous Execution:** The API currently blocks while the workflow executes. For heavy external dependencies, an event-driven architecture using message queues (e.g., Kafka, RabbitMQ) and Webhooks would be more appropriate.

## How to Run

1. **Install dependencies:**
   `pip install -r requirements.txt`

2. **Start the server:**
   `uvicorn main:app --reload`

3. **Run tests:**
   `pytest test_main.py -v`

## API Usage Example
```bash
curl -X POST "[http://127.0.0.1:8000/api/v1/workflow/vendor_approval/execute](http://127.0.0.1:8000/api/v1/workflow/vendor_approval/execute)" \
     -H "Content-Type: application/json" \
     -H "Idempotency-Key: test-req-123" \
     -d '{"vendor_name": "Acme", "revenue": 600000, "country_code": "US"}'