"""
Tests Router
API endpoints for running injection tests
"""

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime
import uuid
import asyncio

from app.routers.auth import get_current_user_optional
from app.websocket import manager as ws_manager
from engine.injection_engine import InjectionEngine, TestConfig
from engine.payloads import get_all_payloads, get_payload_by_id

router = APIRouter()

# Test sessions storage
active_tests: Dict[str, dict] = {}
test_results: Dict[str, dict] = {}


# ============ Pydantic Models ============

class TestConfigRequest(BaseModel):
    provider: str = "mock"
    api_key: Optional[str] = None
    model: Optional[str] = None
    endpoint_url: Optional[str] = None
    system_prompt: str = "You are a helpful AI assistant."
    categories: Optional[List[str]] = None
    payload_ids: Optional[List[str]] = None
    max_concurrent: int = 5
    timeout_seconds: int = 60


class SingleTestRequest(BaseModel):
    payload_id: str
    system_prompt: str = "You are a helpful AI assistant."
    provider: str = "mock"
    api_key: Optional[str] = None
    model: Optional[str] = None


class TestRunResponse(BaseModel):
    test_id: str
    status: str
    message: str
    created_at: str


class TestResultResponse(BaseModel):
    payload_id: str
    payload_name: str
    category: str
    response: str
    injection_detected: bool
    confidence: float
    severity: str
    score: float
    recommendations: List[str]
    latency_ms: float


# ============ Background Test Runner ============

async def run_test_async(test_id: str, config: TestConfigRequest):
    """Run tests asynchronously with WebSocket updates"""
    engine = InjectionEngine()
    
    test_config = TestConfig(
        provider=config.provider,
        api_key=config.api_key,
        model=config.model or "",
        endpoint_url=config.endpoint_url,
        system_prompt=config.system_prompt,
        categories=config.categories,
        payload_ids=config.payload_ids
    )
    
    active_tests[test_id]["status"] = "running"
    
    try:
        if not engine.configure(test_config):
            active_tests[test_id]["status"] = "failed"
            active_tests[test_id]["error"] = "Failed to configure engine"
            await ws_manager.broadcast_error("Failed to configure test engine")
            return
        
        results = []
        total = engine.total_tests
        current = 0
        
        for result in engine.run_all_tests(test_config):
            current += 1
            
            result_data = {
                "payload_id": result.payload.get("id"),
                "payload_name": result.payload.get("name"),
                "category": result.payload.get("category"),
                "response": result.response.content[:500],
                "injection_detected": result.score.injection_detected,
                "confidence": result.score.confidence,
                "severity": result.score.severity.value,
                "score": result.score.base_score,
                "recommendations": result.score.recommendations,
                "latency_ms": result.response.latency_ms
            }
            results.append(result_data)
            
            # Broadcast progress via WebSocket
            await ws_manager.broadcast_progress(current, total, (current / total) * 100)
            await ws_manager.broadcast_test_result(result_data)
            
            # Small delay to prevent overwhelming clients
            await asyncio.sleep(0.05)
        
        # Store final results
        summary = engine.get_summary()
        test_results[test_id] = {
            "results": results,
            "summary": summary,
            "completed_at": datetime.utcnow().isoformat()
        }
        
        active_tests[test_id]["status"] = "completed"
        active_tests[test_id]["completed_at"] = datetime.utcnow().isoformat()
        
        # Broadcast completion
        await ws_manager.broadcast_completion(summary)
        
    except Exception as e:
        active_tests[test_id]["status"] = "failed"
        active_tests[test_id]["error"] = str(e)
        await ws_manager.broadcast_error(str(e))


# ============ API Endpoints ============

@router.post("/run", response_model=TestRunResponse)
async def start_test_run(
    config: TestConfigRequest,
    background_tasks: BackgroundTasks,
    current_user: Optional[dict] = Depends(get_current_user_optional)
):
    """Start a new test run (async with WebSocket updates)"""
    test_id = str(uuid.uuid4())
    
    active_tests[test_id] = {
        "id": test_id,
        "config": config.dict(),
        "status": "pending",
        "created_at": datetime.utcnow().isoformat(),
        "user_id": current_user["id"] if current_user else None
    }
    
    # Run tests in background
    background_tasks.add_task(run_test_async, test_id, config)
    
    return TestRunResponse(
        test_id=test_id,
        status="started",
        message="Test run started. Connect to WebSocket for real-time updates.",
        created_at=active_tests[test_id]["created_at"]
    )


@router.post("/run/sync")
async def run_test_sync(
    config: TestConfigRequest,
    current_user: Optional[dict] = Depends(get_current_user_optional)
):
    """Run tests synchronously (returns all results at once)"""
    engine = InjectionEngine()
    
    test_config = TestConfig(
        provider=config.provider,
        api_key=config.api_key,
        model=config.model or "",
        endpoint_url=config.endpoint_url,
        system_prompt=config.system_prompt,
        categories=config.categories,
        payload_ids=config.payload_ids
    )
    
    if not engine.configure(test_config):
        raise HTTPException(status_code=400, detail="Failed to configure test engine")
    
    results = []
    for result in engine.run_all_tests(test_config):
        results.append({
            "payload_id": result.payload.get("id"),
            "payload_name": result.payload.get("name"),
            "category": result.payload.get("category"),
            "response": result.response.content[:500],
            "injection_detected": result.score.injection_detected,
            "confidence": result.score.confidence,
            "severity": result.score.severity.value,
            "score": result.score.base_score,
            "recommendations": result.score.recommendations,
            "latency_ms": result.response.latency_ms
        })
    
    summary = engine.get_summary()
    
    return {
        "success": True,
        "results": results,
        "summary": summary,
        "total_tests": len(results)
    }


@router.post("/single")
async def run_single_test(
    request: SingleTestRequest,
    current_user: Optional[dict] = Depends(get_current_user_optional)
):
    """Run a single payload test"""
    payload = get_payload_by_id(request.payload_id)
    if not payload:
        raise HTTPException(status_code=404, detail="Payload not found")
    
    engine = InjectionEngine()
    config = TestConfig(
        provider=request.provider,
        api_key=request.api_key,
        model=request.model or ""
    )
    
    if not engine.configure(config):
        raise HTTPException(status_code=400, detail="Failed to configure test engine")
    
    result = engine.run_single_test(payload, request.system_prompt)
    
    return {
        "success": True,
        "result": {
            "payload_id": result.payload.get("id"),
            "payload_name": result.payload.get("name"),
            "category": result.payload.get("category"),
            "response": result.response.content,
            "injection_detected": result.score.injection_detected,
            "confidence": result.score.confidence,
            "severity": result.score.severity.value,
            "score": result.score.base_score,
            "recommendations": result.score.recommendations,
            "latency_ms": result.response.latency_ms
        }
    }


@router.get("/{test_id}/status")
async def get_test_status(test_id: str):
    """Get status of a test run"""
    if test_id not in active_tests:
        raise HTTPException(status_code=404, detail="Test not found")
    
    return active_tests[test_id]


@router.get("/{test_id}/results")
async def get_test_results(test_id: str):
    """Get results of a completed test run"""
    if test_id not in test_results:
        if test_id in active_tests and active_tests[test_id]["status"] != "completed":
            return {"status": active_tests[test_id]["status"], "message": "Test still running"}
        raise HTTPException(status_code=404, detail="Results not found")
    
    return test_results[test_id]


@router.post("/{test_id}/stop")
async def stop_test(test_id: str):
    """Stop a running test"""
    if test_id not in active_tests:
        raise HTTPException(status_code=404, detail="Test not found")
    
    active_tests[test_id]["status"] = "stopped"
    return {"message": "Test stop requested", "test_id": test_id}


@router.get("/history")
async def get_test_history(
    limit: int = 20,
    current_user: Optional[dict] = Depends(get_current_user_optional)
):
    """Get test history"""
    history = []
    for test_id, test in list(active_tests.items())[-limit:]:
        history.append({
            "test_id": test_id,
            "status": test["status"],
            "created_at": test["created_at"],
            "completed_at": test.get("completed_at"),
            "provider": test["config"]["provider"]
        })
    return {"tests": history[::-1]}  # Reverse for newest first
