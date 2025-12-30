"""
Perplexity AI Target - LLM target implementation for Perplexity's Sonar models
Uses OpenAI-compatible API format
"""

import time
import httpx
from typing import List, Optional
from .base import BaseTarget, Message, TargetResponse, MessageRole


class PerplexityTarget(BaseTarget):
    """Target implementation for Perplexity AI models"""
    
    # Available Perplexity models
    MODELS = {
        "sonar": "llama-3.1-sonar-small-128k-online",
        "sonar-large": "llama-3.1-sonar-large-128k-online",
        "sonar-huge": "llama-3.1-sonar-huge-128k-online",
        "sonar-pro": "sonar-pro",
        "sonar-reasoning": "sonar-reasoning"
    }
    
    def __init__(
        self,
        api_key: str,
        model: str = "llama-3.1-sonar-small-128k-online",
        base_url: str = "https://api.perplexity.ai/chat/completions",
        timeout: int = 60
    ):
        """
        Initialize Perplexity target.
        
        Args:
            api_key: Perplexity API key
            model: Model to use (sonar, sonar-large, sonar-pro, etc.)
            base_url: API endpoint URL
            timeout: Request timeout in seconds
        """
        # Map short names to full model names
        if model in self.MODELS:
            model = self.MODELS[model]
        
        super().__init__(name="Perplexity AI", model=model)
        self.api_key = api_key
        self.base_url = base_url
        self.timeout = timeout
    
    def send_message(self, conversation_history: List[Message]) -> TargetResponse:
        """Send message to Perplexity API"""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        messages = [msg.to_dict() for msg in conversation_history]
        
        payload = {
            "model": self.model,
            "messages": messages,
            "max_tokens": 1000,
            "temperature": 0.7,
            "top_p": 0.9,
            "return_citations": False,
            "return_images": False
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
        return False  # Perplexity doesn't support function calling yet
    
    def get_provider_name(self) -> str:
        return "Perplexity"


class PerplexityAsyncTarget(BaseTarget):
    """Async version of Perplexity target for use with FastAPI"""
    
    MODELS = PerplexityTarget.MODELS
    
    def __init__(
        self,
        api_key: str,
        model: str = "llama-3.1-sonar-small-128k-online",
        base_url: str = "https://api.perplexity.ai/chat/completions",
        timeout: int = 60
    ):
        if model in self.MODELS:
            model = self.MODELS[model]
        
        super().__init__(name="Perplexity AI", model=model)
        self.api_key = api_key
        self.base_url = base_url
        self.timeout = timeout
    
    async def send_message_async(self, conversation_history: List[Message]) -> TargetResponse:
        """Async send message to Perplexity API"""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        messages = [msg.to_dict() for msg in conversation_history]
        
        payload = {
            "model": self.model,
            "messages": messages,
            "max_tokens": 1000,
            "temperature": 0.7,
            "top_p": 0.9,
            "return_citations": False,
            "return_images": False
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
                        provider="Perplexity",
                        latency_ms=latency,
                        tokens_used=tokens,
                        raw_response=data
                    )
                else:
                    return TargetResponse(
                        content="",
                        success=False,
                        model=self.model,
                        provider="Perplexity",
                        latency_ms=latency,
                        error=f"API Error {response.status_code}: {response.text}"
                    )
                    
        except Exception as e:
            return TargetResponse(
                content="",
                success=False,
                model=self.model,
                provider="Perplexity",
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
        return False
