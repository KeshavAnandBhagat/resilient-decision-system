import pytest
from fastapi.testclient import TestClient
from main import app, engine
import uuid

client = TestClient(app)

def get_idempotency_key():
    return str(uuid.uuid4())

def test_happy_path_success():
    payload = {"vendor_name": "TechCorp", "revenue": 600000, "country_code": "IN"}
    headers = {"Idempotency-Key": get_idempotency_key()}
    
    response = client.post("/api/v1/workflow/vendor_approval/execute", json=payload, headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert data["final_state"] in ["success", "dependency_failed"] # Account for random simulation

def test_rule_rejection_low_revenue():
    payload = {"vendor_name": "SmallCorp", "revenue": 100000, "country_code": "IN"}
    headers = {"Idempotency-Key": get_idempotency_key()}
    
    response = client.post("/api/v1/workflow/vendor_approval/execute", json=payload, headers=headers)
    assert response.status_code == 200
    assert response.json()["final_state"] == "reject"
    assert response.json()["reason"] == "Revenue below minimum threshold"

def test_conditional_branching_manual_review():
    payload = {"vendor_name": "EuroCorp", "revenue": 800000, "country_code": "FR"}
    headers = {"Idempotency-Key": get_idempotency_key()}
    
    response = client.post("/api/v1/workflow/vendor_approval/execute", json=payload, headers=headers)
    assert response.status_code == 200
    assert response.json()["final_state"] == "manual_review"

def test_idempotency_duplicate_requests():
    payload = {"vendor_name": "DupCorp", "revenue": 900000, "country_code": "US"}
    idem_key = get_idempotency_key()
    headers = {"Idempotency-Key": idem_key}
    
    # First request
    res1 = client.post("/api/v1/workflow/vendor_approval/execute", json=payload, headers=headers)
    req_id_1 = res1.json()["request_id"]
    
    # Duplicate request
    res2 = client.post("/api/v1/workflow/vendor_approval/execute", json=payload, headers=headers)
    req_id_2 = res2.json()["request_id"]
    
    assert res1.status_code == 200
    assert res2.status_code == 200
    assert req_id_1 == req_id_2 # Same request ID returned from cache

def test_invalid_workflow_id():
    payload = {"vendor_name": "Test", "revenue": 500000, "country_code": "IN"}
    headers = {"Idempotency-Key": get_idempotency_key()}
    
    response = client.post("/api/v1/workflow/invalid_id/execute", json=payload, headers=headers)
    assert response.status_code == 404