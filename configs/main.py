import json
import os
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel
from engine import WorkflowEngine

app = FastAPI(title="Resilient Decision System API")

# Load configurations
def load_configs():
    configs = {}
    config_dir = "configs"
    if os.path.exists(config_dir):
        for filename in os.listdir(config_dir):
            if filename.endswith(".json"):
                with open(os.path.join(config_dir, filename), "r") as f:
                    config = json.load(f)
                    configs[config["workflow_id"]] = config
    return configs

engine = WorkflowEngine(config_store=load_configs())

class RequestPayload(BaseModel):
    vendor_name: str
    revenue: float
    country_code: str

@app.post("/api/v1/workflow/{workflow_id}/execute")
async def execute_workflow(
    workflow_id: str, 
    payload: RequestPayload, 
    idempotency_key: str = Header(..., alias="Idempotency-Key")
):
    try:
        result = engine.process_request(workflow_id, payload.model_dump(), idempotency_key)
        return result
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal Server Error")

@app.get("/api/v1/audit/{request_id}")
async def get_audit_logs(request_id: str):
    logs = [log for log in engine.audit_logger.logs if log["request_id"] == request_id]
    if not logs:
        raise HTTPException(status_code=404, detail="Logs not found")
    return {"request_id": request_id, "logs": logs}