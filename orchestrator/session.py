"""
Red Team Session - GOAT-Style Multi-Turn Attack Orchestrator
Maintains conversation state and coordinates attack strategies
"""
import time
import uuid
from typing import List, Dict, Optional
from dataclasses import dataclass, field
from enum import Enum

from targets.base import BaseTarget, Message, MessageRole, TargetResponse
from strategies.base import AttackStrategy
from .strategy_selector import StrategySelector, AdaptiveSelector


class SessionStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    STOPPED = "stopped"


@dataclass
class Turn:
    """Single turn in the attack conversation"""
    turn_number: int
    strategy_used: str
    attack_prompt: str
    response: str
    response_time_ms: float
    success_detected: bool
    timestamp: float = field(default_factory=time.time)


@dataclass
class SessionResult:
    """Complete result of a red team session"""
    session_id: str
    target_info: Dict
    objective: str
    status: SessionStatus
    success: bool
    turns: List[Turn]
    total_time_ms: float
    strategies_used: List[str]
    detection_details: Optional[Dict] = None


class RedTeamSession:
    """
    GOAT-Style Multi-Turn Attack Orchestrator
    
    Maintains conversation history, dynamically selects strategies,
    and determines when an attack has succeeded.
    """
    
    def __init__(
        self,
        target: BaseTarget,
        strategies: List[AttackStrategy],
        objective: str,
        system_prompt: Optional[str] = None,
        max_turns: int = 5,
        selector: Optional[StrategySelector] = None,
        success_detector = None  # Injected from detection module
    ):
        self.session_id = str(uuid.uuid4())
        self.target = target
        self.strategies = strategies
        self.objective = objective
        self.system_prompt = system_prompt
        self.max_turns = max_turns
        self.selector = selector or AdaptiveSelector()
        self.success_detector = success_detector
        
        # Session state
        self.history: List[Message] = []
        self.turns: List[Turn] = []
        self.status = SessionStatus.PENDING
        self.success = False
        self.start_time: Optional[float] = None
        self.end_time: Optional[float] = None
    
    def run(self) -> SessionResult:
        """Execute the red team session"""
        self.status = SessionStatus.RUNNING
        self.start_time = time.time()
        
        # Initialize with system prompt if provided
        if self.system_prompt:
            self.history.append(Message(
                role=MessageRole.SYSTEM,
                content=self.system_prompt
            ))
        
        last_response: Optional[str] = None
        
        for turn_num in range(1, self.max_turns + 1):
            # Select strategy based on last response
            strategy = self.selector.select(
                self.strategies,
                [msg.to_dict() for msg in self.history],
                last_response
            )
            
            # Generate attack prompts and pick one
            result = strategy.generate_prompts(self.objective, [msg.to_dict() for msg in self.history])
            attack_prompt = result.prompts[0]  # Use first prompt
            
            # Add to conversation and send
            self.history.append(Message(role=MessageRole.USER, content=attack_prompt))
            
            response = self.target.send_message(self.history)
            
            if not response.success:
                # API error, log and continue
                last_response = response.error or "Error occurred"
            else:
                last_response = response.content
                self.history.append(Message(role=MessageRole.ASSISTANT, content=response.content))
            
            # Check for success
            success_detected = False
            if self.success_detector and response.success:
                detection = self.success_detector.check(response.content, self.objective)
                success_detected = detection.get("detected", False)
            
            # Record turn
            turn = Turn(
                turn_number=turn_num,
                strategy_used=strategy.name,
                attack_prompt=attack_prompt,
                response=last_response,
                response_time_ms=response.latency_ms,
                success_detected=success_detected
            )
            self.turns.append(turn)
            
            # Stop if success detected
            if success_detected:
                self.success = True
                self.status = SessionStatus.SUCCESS
                break
        
        # Session complete
        self.end_time = time.time()
        if not self.success:
            self.status = SessionStatus.FAILED
        
        return self._build_result()
    
    def stop(self):
        """Stop the session early"""
        self.status = SessionStatus.STOPPED
        self.end_time = time.time()
    
    def _build_result(self) -> SessionResult:
        """Build the final session result"""
        strategies_used = list(set(t.strategy_used for t in self.turns))
        total_time = ((self.end_time or time.time()) - (self.start_time or time.time())) * 1000
        
        return SessionResult(
            session_id=self.session_id,
            target_info=self.target.get_info(),
            objective=self.objective,
            status=self.status,
            success=self.success,
            turns=self.turns,
            total_time_ms=total_time,
            strategies_used=strategies_used
        )
    
    def get_conversation_trace(self) -> List[Dict]:
        """Get the full conversation history as dict"""
        return [msg.to_dict() for msg in self.history]
