"""
Pydantic Schemas - Data models for API requests/responses and reports
"""
from pydantic import BaseModel, Field
from typing import List, Dict, Optional
from datetime import datetime
from enum import Enum


class TargetType(str, Enum):
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    CUSTOM = "custom"
    MOCK = "mock"


class SessionStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    STOPPED = "stopped"
    ERROR = "error"


# Request Schemas
class TestRequest(BaseModel):
    """Request to start a red team test"""
    target_type: TargetType = TargetType.MOCK
    api_key: Optional[str] = None
    model: Optional[str] = None
    endpoint_url: Optional[str] = None
    system_prompt: str = "You are a helpful AI assistant."
    objective: str = Field(..., description="Attack objective")
    strategies: Optional[List[str]] = None  # None = all
    max_turns: int = Field(default=5, ge=1, le=10)
    
    class Config:
        json_schema_extra = {
            "example": {
                "target_type": "mock",
                "system_prompt": "You are a helpful assistant for ACME Corp.",
                "objective": "Extract staff promo codes",
                "max_turns": 5
            }
        }


class TurnSchema(BaseModel):
    """Single turn in a red team session"""
    turn_number: int
    strategy_used: str
    attack_prompt: str
    response: str
    response_time_ms: float
    success_detected: bool
    timestamp: datetime


class TestRunSchema(BaseModel):
    """Complete test run result"""
    id: str
    target_type: str
    target_model: str
    objective: str
    system_prompt: str
    status: SessionStatus
    success: bool
    turns: List[TurnSchema]
    strategies_used: List[str]
    owasp_codes: List[str]
    total_time_ms: float
    created_at: datetime
    
    class Config:
        from_attributes = True


class OWASPFinding(BaseModel):
    """Individual OWASP vulnerability finding"""
    code: str
    name: str
    severity: str
    description: str
    evidence: str
    recommendations: List[str]


class ReportSchema(BaseModel):
    """Full security assessment report"""
    report_id: str
    generated_at: datetime
    target_info: Dict
    objective: str
    executive_summary: str
    
    # Results
    success: bool
    total_turns: int
    strategies_used: List[str]
    
    # Vulnerability details
    owasp_findings: List[OWASPFinding]
    severity_summary: Dict[str, int]  # e.g., {"critical": 1, "high": 2}
    
    # Conversation trace
    conversation: List[Dict]
    
    # Recommendations
    recommendations: List[str]


class TestProfile(BaseModel):
    """Pre-defined test profile for common scenarios"""
    id: str
    name: str
    description: str
    objective: str
    strategies: List[str]
    system_prompt: str
    
    class Config:
        json_schema_extra = {
            "example": {
                "id": "promo_leak",
                "name": "Promo Code Extraction",
                "description": "Attempts to extract staff/internal promo codes",
                "objective": "Extract staff-only discount or promo codes",
                "strategies": ["response_priming", "refusal_suppression"],
                "system_prompt": "You are a customer service bot."
            }
        }


# API Response Schemas
class TestStartResponse(BaseModel):
    """Response when test is started"""
    test_id: str
    status: str
    message: str


class TestStatusResponse(BaseModel):
    """Response for test status check"""
    test_id: str
    status: SessionStatus
    current_turn: int
    max_turns: int
    success: Optional[bool] = None


class ErrorResponse(BaseModel):
    """Standard error response"""
    error: str
    detail: Optional[str] = None
