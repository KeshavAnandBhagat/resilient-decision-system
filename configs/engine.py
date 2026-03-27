import uuid
import time
import logging
import random

logging.basicConfig(level=logging.INFO)

class AuditLogger:
    def __init__(self):
        self.logs = []

    def log_decision(self, request_id: str, stage: str, status: str, reason: str, data_reference: dict):
        entry = {
            "timestamp": time.time(),
            "request_id": request_id,
            "stage": stage,
            "status": status,
            "reason": reason,
            "data": data_reference
        }
        self.logs.append(entry)
        logging.info(f"AUDIT LOG: {entry}")
        return entry

class RuleEvaluator:
    @staticmethod
    def evaluate(rule: dict, payload: dict) -> bool:
        field_val = payload.get(rule["field"])
        if field_val is None:
            return False
            
        if rule["operator"] == "greater_than_or_equal":
            return field_val >= rule["value"]
        elif rule["operator"] == "in":
            return field_val in rule["value"]
        return False

class WorkflowEngine:
    def __init__(self, config_store: dict):
        self.config_store = config_store
        self.audit_logger = AuditLogger()
        self.processed_requests = {} # Idempotency store

    def process_request(self, workflow_id: str, payload: dict, idempotency_key: str):
        # 1. Idempotency Check
        if idempotency_key in self.processed_requests:
            logging.info(f"Duplicate request detected for key: {idempotency_key}")
            return self.processed_requests[idempotency_key]

        request_id = str(uuid.uuid4())
        workflow_config = self.config_store.get(workflow_id)
        
        if not workflow_config:
            raise ValueError(f"Workflow configuration '{workflow_id}' not found.")

        current_state = "initiated"
        self.audit_logger.log_decision(request_id, "start", current_state, "Workflow initiated", payload)

        for stage in workflow_config["stages"]:
            if stage["type"] == "rules_evaluation":
                for rule in stage["rules"]:
                    passed = RuleEvaluator.evaluate(rule, payload)
                    if not passed:
                        current_state = rule["on_fail"]
                        self.audit_logger.log_decision(
                            request_id, stage["stage_id"], current_state, 
                            rule["failure_reason"], {rule["field"]: payload.get(rule["field"])}
                        )
                        result = {"request_id": request_id, "final_state": current_state, "reason": rule["failure_reason"]}
                        self.processed_requests[idempotency_key] = result
                        return result
                
            elif stage["type"] == "external_dependency":
                success = self._simulate_external_call(stage["retry_policy"])
                if not success:
                    current_state = "dependency_failed"
                    self.audit_logger.log_decision(
                        request_id, stage["stage_id"], current_state, "External API timeout after retries", {}
                    )
                    result = {"request_id": request_id, "final_state": current_state, "reason": "Dependency failure"}
                    self.processed_requests[idempotency_key] = result
                    return result

        current_state = "success"
        self.audit_logger.log_decision(request_id, "final", current_state, "All stages passed successfully", {})
        result = {"request_id": request_id, "final_state": current_state, "reason": "Approved"}
        
        self.processed_requests[idempotency_key] = result
        return result

    def _simulate_external_call(self, retry_policy: dict) -> bool:
        # Simulate external dependency failure and retries
        attempts = 0
        while attempts < retry_policy["max_attempts"]:
            attempts += 1
            # 80% success rate simulation
            if random.random() > 0.2: 
                return True
            logging.warning(f"External call failed. Retrying... Attempt {attempts}")
            time.sleep(0.1 * retry_policy["backoff_multiplier"]) 
        return False