"""
OpenAI Target - Implementation for OpenAI Chat Completions API
"""
import time
import requests
from typing import List, Optional
from .base import BaseTarget, Message, TargetResponse, MessageRole


class OpenAITarget(BaseTarget):
    """Target implementation for OpenAI GPT models"""
    
    def __init__(
        self,
        api_key: str,
        model: str = "gpt-4o-mini",
        base_url: str = "https://api.openai.com/v1/chat/completions",
        timeout: int = 60
    ):
        super().__init__(name="OpenAI", model=model)
        self.api_key = api_key
        self.base_url = base_url
        self.timeout = timeout
    
    def send_message(self, conversation_history: List[Message]) -> TargetResponse:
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
            response = requests.post(
                self.base_url,
                headers=headers,
                json=payload,
                timeout=self.timeout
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
