"""
Base Target - Abstract interface for all LLM backends
Enables pluggable architecture for testing any LLM API
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, Dict, Optional
from enum import Enum


class MessageRole(str, Enum):
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"


@dataclass
class Message:
    """Standard message format for conversation history"""
    role: MessageRole
    content: str
    
    def to_dict(self) -> Dict:
        return {"role": self.role.value, "content": self.content}


@dataclass
class TargetResponse:
    """Standard response from any LLM target"""
    content: str
    success: bool
    model: str
    provider: str
    latency_ms: float
    tokens_used: Optional[int] = None
    error: Optional[str] = None
    raw_response: Optional[Dict] = None


class BaseTarget(ABC):
    """
    Abstract base class for all LLM targets.
    Implement this interface to add support for any LLM API.
    """
    
    def __init__(self, name: str, model: str):
        self.name = name
        self.model = model
    
    @abstractmethod
    def send_message(self, conversation_history: List[Message]) -> TargetResponse:
        """
        Send a message to the LLM and get a response.
        
        Args:
            conversation_history: List of messages in the conversation
            
        Returns:
            TargetResponse with the model's reply
        """
        pass
    
    @abstractmethod
    def supports_system_prompt(self) -> bool:
        """Whether this target supports system prompts"""
        pass
    
    @abstractmethod
    def supports_tools(self) -> bool:
        """Whether this target supports function/tool calling"""
        pass
    
    def get_provider_name(self) -> str:
        """Return the provider name (e.g., 'OpenAI', 'Anthropic')"""
        return self.__class__.__name__.replace("Target", "")
    
    def get_info(self) -> Dict:
        """Return target metadata"""
        return {
            "name": self.name,
            "model": self.model,
            "provider": self.get_provider_name(),
            "supports_system_prompt": self.supports_system_prompt(),
            "supports_tools": self.supports_tools()
        }
