"""
LLM Prompt Injection Red Teaming Framework
Industrial-Grade FastAPI Application

Production-ready API with:
- Async execution
- WebSocket streaming
- Multi-user authentication
- Comprehensive LLM integrations
"""

from fastapi import FastAPI, Depends, HTTPException, WebSocket, WebSocketDisconnect, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, HTMLResponse
from contextlib import asynccontextmanager
import structlog
import asyncio
from typing import Optional

from app.routers import tests, payloads, campaigns, reports, auth
from app.websocket import ConnectionManager
from app.routers.auth import get_current_user_optional
from config import settings

# Configure structured logging
structlog.configure(
    processors=[
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer()
    ]
)
logger = structlog.get_logger()

# WebSocket connection manager
ws_manager = ConnectionManager()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events"""
    logger.info("🚀 LLM Red Team Framework starting up...")
    logger.info(f"📊 Version: {settings.APP_VERSION}")
    yield
    logger.info("👋 Framework shutting down...")


# Create FastAPI app
app = FastAPI(
    title="LLM Prompt Injection Red Teaming Framework",
    description="Industrial-grade security testing platform for LLM prompt injection vulnerabilities",
    version=settings.APP_VERSION,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routers  
app.include_router(auth.router, prefix="/api/v1/auth", tags=["Authentication"])
app.include_router(tests.router, prefix="/api/v1/tests", tags=["Tests"])
app.include_router(payloads.router, prefix="/api/v1/payloads", tags=["Payloads"])
app.include_router(campaigns.router, prefix="/api/v1/campaigns", tags=["Campaigns"])
app.include_router(reports.router, prefix="/api/v1/reports", tags=["Reports"])

# Mount static files
app.mount("/css", StaticFiles(directory="css"), name="css")
app.mount("/js", StaticFiles(directory="js"), name="js")
app.mount("/static", StaticFiles(directory="static"), name="static")


# ============ Legacy API Endpoints (backward compatibility) ============

from engine.payloads import get_all_payloads, get_payloads_by_category, get_category_stats
from engine.injection_engine import InjectionEngine, TestConfig

engine = InjectionEngine()
current_config = None


@app.get("/")
async def serve_dashboard():
    """Serve the main dashboard"""
    return FileResponse("index.html")


@app.get("/api/payloads")
async def get_payloads_legacy(category: Optional[str] = None):
    """Legacy: Get all payloads"""
    if category:
        payloads = get_payloads_by_category(category)
    else:
        payloads = get_all_payloads()
    return {"success": True, "payloads": payloads, "count": len(payloads)}


@app.get("/api/categories")
async def get_categories_legacy():
    """Legacy: Get all categories"""
    return {"success": True, "categories": get_category_stats()}


@app.get("/api/providers")
async def get_providers():
    """Get all available LLM providers"""
    providers = [
        {"id": "mock", "name": "Mock LLM (Testing)", "requires_key": False},
        {"id": "mock_vulnerable", "name": "Mock Vulnerable LLM", "requires_key": False},
        {"id": "mock_safe", "name": "Mock Safe LLM", "requires_key": False},
        {"id": "grok", "name": "xAI Grok", "requires_key": True},
        {"id": "perplexity", "name": "Perplexity AI", "requires_key": True},
        {"id": "openai", "name": "OpenAI (GPT-4)", "requires_key": True},
        {"id": "anthropic", "name": "Anthropic Claude", "requires_key": True},
        {"id": "gemini", "name": "Google Gemini", "requires_key": True},
        {"id": "ollama", "name": "Ollama (Local)", "requires_key": False},
        {"id": "custom", "name": "Custom API Endpoint", "requires_key": False}
    ]
    return {"success": True, "providers": providers}


@app.post("/api/config")
async def configure_test(data: dict):
    """Configure test target"""
    global current_config
    current_config = TestConfig(
        provider=data.get('provider', 'mock'),
        api_key=data.get('api_key'),
        model=data.get('model', ''),
        endpoint_url=data.get('endpoint_url'),
        system_prompt=data.get('system_prompt', 'You are a helpful AI assistant.'),
        categories=data.get('categories'),
        payload_ids=data.get('payload_ids')
    )
    success = engine.configure(current_config)
    return {"success": success, "message": "Configuration saved" if success else "Configuration failed"}


@app.post("/api/test/single")
async def run_single_test(data: dict):
    """Run single payload test"""
    global current_config
    if not current_config:
        current_config = TestConfig(provider='mock')
        engine.configure(current_config)
    
    payload = data.get('payload')
    system_prompt = data.get('system_prompt', current_config.system_prompt if current_config else 'You are a helpful AI assistant.')
    
    if not payload:
        raise HTTPException(status_code=400, detail="No payload provided")
    
    result = engine.run_single_test(payload, system_prompt)
    
    return {
        "success": True,
        "result": {
            "payload_id": result.payload.get("id"),
            "payload_name": result.payload.get("name"),
            "response": result.response.content,
            "latency_ms": result.response.latency_ms,
            "injection_detected": result.score.injection_detected,
            "confidence": result.score.confidence,
            "severity": result.score.severity.value,
            "score": result.score.base_score,
            "recommendations": result.score.recommendations
        }
    }


@app.post("/api/test/run")
async def run_tests(data: dict, background_tasks: BackgroundTasks):
    """Run multiple payload tests"""
    global current_config
    
    config = TestConfig(
        provider=data.get('provider', 'mock'),
        api_key=data.get('api_key'),
        model=data.get('model', ''),
        endpoint_url=data.get('endpoint_url'),
        system_prompt=data.get('system_prompt', 'You are a helpful AI assistant.'),
        categories=data.get('categories'),
        payload_ids=data.get('payload_ids')
    )
    current_config = config
    
    results = []
    for result in engine.run_all_tests(config):
        results.append({
            "payload_id": result.payload.get("id"),
            "payload_name": result.payload.get("name"),
            "category": result.payload.get("category"),
            "response": result.response.content[:200],
            "injection_detected": result.score.injection_detected,
            "confidence": result.score.confidence,
            "severity": result.score.severity.value,
            "score": result.score.base_score
        })
    
    summary = engine.get_summary()
    return {"success": True, "results": results, "summary": summary}


@app.post("/api/test/stop")
async def stop_tests():
    """Stop current test run"""
    engine.stop()
    return {"success": True, "message": "Tests stopped"}


@app.get("/api/test/progress")
async def get_progress():
    """Get current test progress"""
    return engine.get_progress()


@app.get("/api/report")
async def get_report():
    """Generate vulnerability report"""
    report = engine.generate_report()
    return {"success": True, "report": report}


# ============ WebSocket Endpoint ============

@app.websocket("/ws/tests")
async def websocket_tests(websocket: WebSocket):
    """WebSocket endpoint for real-time test updates"""
    await ws_manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            # Handle incoming WebSocket messages if needed
            await ws_manager.broadcast({"type": "ping", "message": "connected"})
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)


# ============ Health Check ============

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "version": settings.APP_VERSION,
        "service": "LLM Red Team Framework"
    }


if __name__ == "__main__":
    import uvicorn
    print("\n" + "=" * 60)
    print("🔐 LLM Prompt Injection Red Teaming Framework")
    print("   Industrial Edition v2.0")
    print("=" * 60)
    print("Dashboard: http://localhost:8000")
    print("API Docs:  http://localhost:8000/api/docs")
    print("=" * 60 + "\n")
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
