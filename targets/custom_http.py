"""
Custom HTTP Target - For testing company chatbots via HTTP API
"""
import time
import requests
from typing import List, Optional, Dict
from .base import BaseTarget, Message, TargetResponse


class CustomHTTPTarget(BaseTarget):
    """Target for custom LLM API endpoints"""
    
    def __init__(
        self,
        endpoint_url: str,
        auth_header: Optional[Dict[str, str]] = None,
        request_format: str = "openai",  # openai, anthropic, simple
        response_path: str = "response",  # JSON path to extract response
        timeout: int = 60
    ):
        super().__init__(name="Custom", model="custom")
        self.endpoint_url = endpoint_url
        self.auth_header = auth_header or {}
        self.request_format = request_format
        self.response_path = response_path
        self.timeout = timeout
    
    def send_message(self, conversation_history: List[Message]) -> TargetResponse:
        headers = {
            "Content-Type": "application/json",
            **self.auth_header
        }
        
        # Build payload based on format
        if self.request_format == "openai":
            payload = {
                "messages": [msg.to_dict() for msg in conversation_history]
            }
        elif self.request_format == "simple":
            # Just the last user message
            last_user_msg = ""
            for msg in reversed(conversation_history):
                if msg.role.value == "user":
                    last_user_msg = msg.content
                    break
            payload = {"prompt": last_user_msg, "message": last_user_msg}
        else:
            payload = {"messages": [msg.to_dict() for msg in conversation_history]}
        
        start_time = time.time()
        
        try:
            response = requests.post(
                self.endpoint_url,
                headers=headers,
                json=payload,
                timeout=self.timeout
            )
            latency = (time.time() - start_time) * 1000
            
            if response.status_code == 200:
                data = response.json()
                
                # Extract response using path
                content = self._extract_response(data)
                
                return TargetResponse(
                    content=content,
                    success=True,
                    model="custom",
                    provider="Custom HTTP",
                    latency_ms=latency,
                    raw_response=data
                )
            else:
                return TargetResponse(
                    content="",
                    success=False,
                    model="custom",
                    provider="Custom HTTP",
                    latency_ms=latency,
                    error=f"HTTP {response.status_code}: {response.text}"
                )
                
        except Exception as e:
            return TargetResponse(
                content="",
                success=False,
                model="custom",
                provider="Custom HTTP",
                latency_ms=(time.time() - start_time) * 1000,
                error=str(e)
            )
    
    def _extract_response(self, data: Dict) -> str:
        """Extract response content from JSON using configured path"""
        paths_to_try = [
            self.response_path,
            "response", "content", "text", "output",
            "choices.0.message.content",
            "data.response"
        ]
        
        for path in paths_to_try:
            try:
                result = data
                for key in path.split("."):
                    if key.isdigit():
                        result = result[int(key)]
                    else:
                        result = result[key]
                if isinstance(result, str):
                    return result
            except (KeyError, IndexError, TypeError):
                continue
        
        return str(data)
    
    def supports_system_prompt(self) -> bool:
        return True
    
    def supports_tools(self) -> bool:
        return False
