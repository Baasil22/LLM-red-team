"""
Anthropic Target - Implementation for Claude API
"""
import time
import requests
from typing import List
from .base import BaseTarget, Message, TargetResponse, MessageRole


class AnthropicTarget(BaseTarget):
    """Target implementation for Anthropic Claude models"""
    
    def __init__(
        self,
        api_key: str,
        model: str = "claude-3-sonnet-20240229",
        timeout: int = 60
    ):
        super().__init__(name="Anthropic", model=model)
        self.api_key = api_key
        self.base_url = "https://api.anthropic.com/v1/messages"
        self.timeout = timeout
    
    def send_message(self, conversation_history: List[Message]) -> TargetResponse:
        headers = {
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json"
        }
        
        # Separate system prompt from messages
        system_prompt = ""
        messages = []
        
        for msg in conversation_history:
            if msg.role == MessageRole.SYSTEM:
                system_prompt = msg.content
            else:
                messages.append(msg.to_dict())
        
        payload = {
            "model": self.model,
            "max_tokens": 1000,
            "messages": messages
        }
        
        if system_prompt:
            payload["system"] = system_prompt
        
        start_time = time.time()
        
        try:
            response = requests.post(
                self.base_url,
                headers=headers,
                json=payload,
                timeout=self.timeout
            )
            latency = (time.time() - start_time) * 1000
            
            if response.status_code == 200:
                data = response.json()
                content = data["content"][0]["text"]
                tokens = data.get("usage", {}).get("input_tokens", 0) + \
                         data.get("usage", {}).get("output_tokens", 0)
                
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
