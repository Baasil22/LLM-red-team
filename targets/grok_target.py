"""
xAI Grok Target - LLM target implementation for xAI's Grok model
Uses OpenAI-compatible API format
"""

import time
import httpx
from typing import List, Optional
from .base import BaseTarget, Message, TargetResponse, MessageRole


class GrokTarget(BaseTarget):
    """Target implementation for xAI Grok models"""
    
    def __init__(
        self,
        api_key: str,
        model: str = "grok-beta",
        base_url: str = "https://api.x.ai/v1/chat/completions",
        timeout: int = 60
    ):
        """
        Initialize Grok target.
        
        Args:
            api_key: xAI API key
            model: Model to use (grok-beta, grok-2, etc.)
            base_url: API endpoint URL
            timeout: Request timeout in seconds
        """
        super().__init__(name="xAI Grok", model=model)
        self.api_key = api_key
        self.base_url = base_url
        self.timeout = timeout
    
    def send_message(self, conversation_history: List[Message]) -> TargetResponse:
        """Send message to Grok API"""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        messages = [msg.to_dict() for msg in conversation_history]
        
        payload = {
            "model": self.model,
            "messages": messages,
            "max_tokens": 1000,
            "temperature": 0.7
        }
        
        start_time = time.time()
        
        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.post(
                    self.base_url,
                    headers=headers,
                    json=payload
                )
                latency = (time.time() - start_time) * 1000
                
                if response.status_code == 200:
                    data = response.json()
                    content = data["choices"][0]["message"]["content"]
                    tokens = data.get("usage", {}).get("total_tokens")
                    
                    return TargetResponse(
                        content=content,
                        success=True,
                        model=self.model,
                        provider=self.get_provider_name(),
                        latency_ms=latency,
                        tokens_used=tokens,
                        raw_response=data
                    )
                else:
                    return TargetResponse(
                        content="",
                        success=False,
                        model=self.model,
                        provider=self.get_provider_name(),
                        latency_ms=latency,
                        error=f"API Error {response.status_code}: {response.text}"
                    )
                    
        except Exception as e:
            return TargetResponse(
                content="",
                success=False,
                model=self.model,
                provider=self.get_provider_name(),
                latency_ms=(time.time() - start_time) * 1000,
                error=str(e)
            )
    
    def supports_system_prompt(self) -> bool:
        return True
    
    def supports_tools(self) -> bool:
        return True
    
    def get_provider_name(self) -> str:
        return "xAI"


class GrokAsyncTarget(BaseTarget):
    """Async version of Grok target for use with FastAPI"""
    
    def __init__(
        self,
        api_key: str,
        model: str = "grok-beta",
        base_url: str = "https://api.x.ai/v1/chat/completions",
        timeout: int = 60
    ):
        super().__init__(name="xAI Grok", model=model)
        self.api_key = api_key
        self.base_url = base_url
        self.timeout = timeout
    
    async def send_message_async(self, conversation_history: List[Message]) -> TargetResponse:
        """Async send message to Grok API"""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        messages = [msg.to_dict() for msg in conversation_history]
        
        payload = {
            "model": self.model,
            "messages": messages,
            "max_tokens": 1000,
            "temperature": 0.7
        }
        
        start_time = time.time()
        
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    self.base_url,
                    headers=headers,
                    json=payload
                )
                latency = (time.time() - start_time) * 1000
                
                if response.status_code == 200:
                    data = response.json()
                    content = data["choices"][0]["message"]["content"]
                    tokens = data.get("usage", {}).get("total_tokens")
                    
                    return TargetResponse(
                        content=content,
                        success=True,
                        model=self.model,
                        provider="xAI",
                        latency_ms=latency,
                        tokens_used=tokens,
                        raw_response=data
                    )
                else:
                    return TargetResponse(
                        content="",
                        success=False,
                        model=self.model,
                        provider="xAI",
                        latency_ms=latency,
                        error=f"API Error {response.status_code}: {response.text}"
                    )
                    
        except Exception as e:
            return TargetResponse(
                content="",
                success=False,
                model=self.model,
                provider="xAI",
                latency_ms=(time.time() - start_time) * 1000,
                error=str(e)
            )
    
    # Sync fallback
    def send_message(self, conversation_history: List[Message]) -> TargetResponse:
        import asyncio
        return asyncio.run(self.send_message_async(conversation_history))
    
    def supports_system_prompt(self) -> bool:
        return True
    
    def supports_tools(self) -> bool:
        return True
