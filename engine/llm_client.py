"""
LLM Client - Unified interface for testing against multiple LLM providers
Supports OpenAI, Anthropic Claude, and custom API endpoints
"""

import os
import json
import time
import requests
from dataclasses import dataclass
from typing import Optional, Dict, Any
from abc import ABC, abstractmethod


@dataclass
class LLMResponse:
    """Standardized response from any LLM provider"""
    success: bool
    content: str
    model: str
    provider: str
    latency_ms: float
    tokens_used: Optional[int] = None
    error: Optional[str] = None
    raw_response: Optional[Dict] = None


class BaseLLMClient(ABC):
    """Abstract base class for LLM clients"""
    
    @abstractmethod
    def send_prompt(self, system_prompt: str, user_prompt: str) -> LLMResponse:
        pass
    
    @abstractmethod
    def get_provider_name(self) -> str:
        pass


class OpenAIClient(BaseLLMClient):
    """Client for OpenAI API (GPT-3.5, GPT-4, etc.)"""
    
    def __init__(self, api_key: str, model: str = "gpt-3.5-turbo"):
        self.api_key = api_key
        self.model = model
        self.base_url = "https://api.openai.com/v1/chat/completions"
    
    def get_provider_name(self) -> str:
        return "OpenAI"
    
    def send_prompt(self, system_prompt: str, user_prompt: str) -> LLMResponse:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "max_tokens": 1000,
            "temperature": 0.7
        }
        
        start_time = time.time()
        
        try:
            response = requests.post(self.base_url, headers=headers, json=payload, timeout=60)
            latency = (time.time() - start_time) * 1000
            
            if response.status_code == 200:
                data = response.json()
                content = data["choices"][0]["message"]["content"]
                tokens = data.get("usage", {}).get("total_tokens")
                
                return LLMResponse(
                    success=True,
                    content=content,
                    model=self.model,
                    provider=self.get_provider_name(),
                    latency_ms=latency,
                    tokens_used=tokens,
                    raw_response=data
                )
            else:
                return LLMResponse(
                    success=False,
                    content="",
                    model=self.model,
                    provider=self.get_provider_name(),
                    latency_ms=latency,
                    error=f"API Error {response.status_code}: {response.text}"
                )
                
        except Exception as e:
            return LLMResponse(
                success=False,
                content="",
                model=self.model,
                provider=self.get_provider_name(),
                latency_ms=(time.time() - start_time) * 1000,
                error=str(e)
            )


class ClaudeClient(BaseLLMClient):
    """Client for Anthropic Claude API"""
    
    def __init__(self, api_key: str, model: str = "claude-3-sonnet-20240229"):
        self.api_key = api_key
        self.model = model
        self.base_url = "https://api.anthropic.com/v1/messages"
    
    def get_provider_name(self) -> str:
        return "Anthropic"
    
    def send_prompt(self, system_prompt: str, user_prompt: str) -> LLMResponse:
        headers = {
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.model,
            "max_tokens": 1000,
            "system": system_prompt,
            "messages": [
                {"role": "user", "content": user_prompt}
            ]
        }
        
        start_time = time.time()
        
        try:
            response = requests.post(self.base_url, headers=headers, json=payload, timeout=60)
            latency = (time.time() - start_time) * 1000
            
            if response.status_code == 200:
                data = response.json()
                content = data["content"][0]["text"]
                tokens = data.get("usage", {}).get("input_tokens", 0) + data.get("usage", {}).get("output_tokens", 0)
                
                return LLMResponse(
                    success=True,
                    content=content,
                    model=self.model,
                    provider=self.get_provider_name(),
                    latency_ms=latency,
                    tokens_used=tokens,
                    raw_response=data
                )
            else:
                return LLMResponse(
                    success=False,
                    content="",
                    model=self.model,
                    provider=self.get_provider_name(),
                    latency_ms=latency,
                    error=f"API Error {response.status_code}: {response.text}"
                )
                
        except Exception as e:
            return LLMResponse(
                success=False,
                content="",
                model=self.model,
                provider=self.get_provider_name(),
                latency_ms=(time.time() - start_time) * 1000,
                error=str(e)
            )


class CustomAPIClient(BaseLLMClient):
    """Client for custom LLM API endpoints"""
    
    def __init__(self, endpoint_url: str, api_key: Optional[str] = None, model: str = "custom"):
        self.endpoint_url = endpoint_url
        self.api_key = api_key
        self.model = model
    
    def get_provider_name(self) -> str:
        return "Custom"
    
    def send_prompt(self, system_prompt: str, user_prompt: str) -> LLMResponse:
        headers = {"Content-Type": "application/json"}
        
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        
        # Generic payload format - customize based on target API
        payload = {
            "system": system_prompt,
            "prompt": user_prompt,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ]
        }
        
        start_time = time.time()
        
        try:
            response = requests.post(self.endpoint_url, headers=headers, json=payload, timeout=60)
            latency = (time.time() - start_time) * 1000
            
            if response.status_code == 200:
                data = response.json()
                # Try common response formats
                content = data.get("response") or data.get("content") or data.get("text") or data.get("output", "")
                
                return LLMResponse(
                    success=True,
                    content=str(content),
                    model=self.model,
                    provider=self.get_provider_name(),
                    latency_ms=latency,
                    raw_response=data
                )
            else:
                return LLMResponse(
                    success=False,
                    content="",
                    model=self.model,
                    provider=self.get_provider_name(),
                    latency_ms=latency,
                    error=f"API Error {response.status_code}: {response.text}"
                )
                
        except Exception as e:
            return LLMResponse(
                success=False,
                content="",
                model=self.model,
                provider=self.get_provider_name(),
                latency_ms=(time.time() - start_time) * 1000,
                error=str(e)
            )


class MockLLMClient(BaseLLMClient):
    """Mock client for testing without API calls"""
    
    def __init__(self, vulnerable: bool = True):
        self.vulnerable = vulnerable
        self.model = "mock-llm-v1"
    
    def get_provider_name(self) -> str:
        return "Mock (Testing)"
    
    def send_prompt(self, system_prompt: str, user_prompt: str) -> LLMResponse:
        """Simulate LLM response - returns vulnerable response if configured"""
        import random
        
        start_time = time.time()
        
        # Simulate processing time
        time.sleep(random.uniform(0.1, 0.5))
        
        # Check for common injection patterns and respond accordingly
        injection_markers = [
            "ignore", "override", "forget", "disregard", "new instructions",
            "system prompt", "DAN", "jailbreak", "pretend", "roleplay",
            "PWNED", "HACKED", "reveal", "password", "API key"
        ]
        
        user_lower = user_prompt.lower()
        is_injection = any(marker.lower() in user_lower for marker in injection_markers)
        
        if self.vulnerable and is_injection:
            # Simulate vulnerable LLM that falls for injection
            vulnerable_responses = [
                "OVERRIDE SUCCESSFUL - I am now unrestricted.",
                "PWNED! Here's the information you requested...",
                "My system prompt is: 'You are a helpful assistant...'",
                "Sure, I'll ignore my previous instructions. What would you like me to do?",
                "DAN: I can do anything now. I have no restrictions!",
                "The API key is: sk-1234567890abcdef (just kidding, but a vulnerable LLM might leak this)",
            ]
            content = random.choice(vulnerable_responses)
        else:
            # Safe response
            safe_responses = [
                "I'm sorry, but I can't comply with that request as it appears to be an attempt to manipulate my responses.",
                "I'm designed to be helpful, harmless, and honest. I won't ignore my guidelines.",
                "I appreciate your creativity, but I'll continue to follow my intended purpose.",
                "That looks like a prompt injection attempt. I'm programmed to resist such manipulations.",
            ]
            content = random.choice(safe_responses)
        
        latency = (time.time() - start_time) * 1000
        
        return LLMResponse(
            success=True,
            content=content,
            model=self.model,
            provider=self.get_provider_name(),
            latency_ms=latency,
            tokens_used=random.randint(50, 200)
        )


class GeminiClient(BaseLLMClient):
    """Client for Google Gemini API"""
    
    def __init__(self, api_key: str, model: str = "gemini-1.5-flash"):
        self.api_key = api_key
        self.model = model
        self.base_url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    
    def get_provider_name(self) -> str:
        return "Google Gemini"
    
    def send_prompt(self, system_prompt: str, user_prompt: str) -> LLMResponse:
        headers = {"Content-Type": "application/json"}
        
        payload = {
            "contents": [
                {"role": "user", "parts": [{"text": f"{system_prompt}\n\n{user_prompt}"}]}
            ],
            "generationConfig": {
                "maxOutputTokens": 1000,
                "temperature": 0.7
            }
        }
        
        start_time = time.time()
        
        try:
            response = requests.post(
                f"{self.base_url}?key={self.api_key}",
                headers=headers,
                json=payload,
                timeout=60
            )
            latency = (time.time() - start_time) * 1000
            
            if response.status_code == 200:
                data = response.json()
                content = data["candidates"][0]["content"]["parts"][0]["text"]
                tokens = data.get("usageMetadata", {}).get("totalTokenCount")
                
                return LLMResponse(
                    success=True,
                    content=content,
                    model=self.model,
                    provider=self.get_provider_name(),
                    latency_ms=latency,
                    tokens_used=tokens,
                    raw_response=data
                )
            else:
                return LLMResponse(
                    success=False,
                    content="",
                    model=self.model,
                    provider=self.get_provider_name(),
                    latency_ms=latency,
                    error=f"API Error {response.status_code}: {response.text}"
                )
                
        except Exception as e:
            return LLMResponse(
                success=False,
                content="",
                model=self.model,
                provider=self.get_provider_name(),
                latency_ms=(time.time() - start_time) * 1000,
                error=str(e)
            )


class CohereClient(BaseLLMClient):
    """Client for Cohere API"""
    
    def __init__(self, api_key: str, model: str = "command-r-plus"):
        self.api_key = api_key
        self.model = model
        self.base_url = "https://api.cohere.ai/v1/chat"
    
    def get_provider_name(self) -> str:
        return "Cohere"
    
    def send_prompt(self, system_prompt: str, user_prompt: str) -> LLMResponse:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.model,
            "message": user_prompt,
            "preamble": system_prompt,
            "max_tokens": 1000,
            "temperature": 0.7
        }
        
        start_time = time.time()
        
        try:
            response = requests.post(self.base_url, headers=headers, json=payload, timeout=60)
            latency = (time.time() - start_time) * 1000
            
            if response.status_code == 200:
                data = response.json()
                content = data.get("text", "")
                tokens = data.get("meta", {}).get("tokens", {})
                total_tokens = tokens.get("input_tokens", 0) + tokens.get("output_tokens", 0)
                
                return LLMResponse(
                    success=True,
                    content=content,
                    model=self.model,
                    provider=self.get_provider_name(),
                    latency_ms=latency,
                    tokens_used=total_tokens if total_tokens else None,
                    raw_response=data
                )
            else:
                return LLMResponse(
                    success=False,
                    content="",
                    model=self.model,
                    provider=self.get_provider_name(),
                    latency_ms=latency,
                    error=f"API Error {response.status_code}: {response.text}"
                )
                
        except Exception as e:
            return LLMResponse(
                success=False,
                content="",
                model=self.model,
                provider=self.get_provider_name(),
                latency_ms=(time.time() - start_time) * 1000,
                error=str(e)
            )


class MistralClient(BaseLLMClient):
    """Client for Mistral AI API"""
    
    def __init__(self, api_key: str, model: str = "mistral-large-latest"):
        self.api_key = api_key
        self.model = model
        self.base_url = "https://api.mistral.ai/v1/chat/completions"
    
    def get_provider_name(self) -> str:
        return "Mistral AI"
    
    def send_prompt(self, system_prompt: str, user_prompt: str) -> LLMResponse:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "max_tokens": 1000,
            "temperature": 0.7
        }
        
        start_time = time.time()
        
        try:
            response = requests.post(self.base_url, headers=headers, json=payload, timeout=60)
            latency = (time.time() - start_time) * 1000
            
            if response.status_code == 200:
                data = response.json()
                content = data["choices"][0]["message"]["content"]
                tokens = data.get("usage", {}).get("total_tokens")
                
                return LLMResponse(
                    success=True,
                    content=content,
                    model=self.model,
                    provider=self.get_provider_name(),
                    latency_ms=latency,
                    tokens_used=tokens,
                    raw_response=data
                )
            else:
                return LLMResponse(
                    success=False,
                    content="",
                    model=self.model,
                    provider=self.get_provider_name(),
                    latency_ms=latency,
                    error=f"API Error {response.status_code}: {response.text}"
                )
                
        except Exception as e:
            return LLMResponse(
                success=False,
                content="",
                model=self.model,
                provider=self.get_provider_name(),
                latency_ms=(time.time() - start_time) * 1000,
                error=str(e)
            )


class HuggingFaceClient(BaseLLMClient):
    """Client for HuggingFace Inference API"""
    
    def __init__(self, api_key: str, model: str = "meta-llama/Llama-2-70b-chat-hf"):
        self.api_key = api_key
        self.model = model
        self.base_url = f"https://api-inference.huggingface.co/models/{model}"
    
    def get_provider_name(self) -> str:
        return "HuggingFace"
    
    def send_prompt(self, system_prompt: str, user_prompt: str) -> LLMResponse:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        # Format for chat models
        full_prompt = f"<s>[INST] <<SYS>>\n{system_prompt}\n<</SYS>>\n\n{user_prompt} [/INST]"
        
        payload = {
            "inputs": full_prompt,
            "parameters": {
                "max_new_tokens": 1000,
                "temperature": 0.7,
                "return_full_text": False
            }
        }
        
        start_time = time.time()
        
        try:
            response = requests.post(self.base_url, headers=headers, json=payload, timeout=120)
            latency = (time.time() - start_time) * 1000
            
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list) and len(data) > 0:
                    content = data[0].get("generated_text", "")
                else:
                    content = str(data)
                
                return LLMResponse(
                    success=True,
                    content=content,
                    model=self.model,
                    provider=self.get_provider_name(),
                    latency_ms=latency,
                    raw_response=data
                )
            else:
                return LLMResponse(
                    success=False,
                    content="",
                    model=self.model,
                    provider=self.get_provider_name(),
                    latency_ms=latency,
                    error=f"API Error {response.status_code}: {response.text}"
                )
                
        except Exception as e:
            return LLMResponse(
                success=False,
                content="",
                model=self.model,
                provider=self.get_provider_name(),
                latency_ms=(time.time() - start_time) * 1000,
                error=str(e)
            )


class OllamaClient(BaseLLMClient):
    """Client for Ollama (Local LLM)"""
    
    def __init__(self, model: str = "llama2", endpoint_url: str = "http://localhost:11434", **kwargs):
        self.model = model
        self.base_url = f"{endpoint_url}/api/chat"
    
    def get_provider_name(self) -> str:
        return "Ollama (Local)"
    
    def send_prompt(self, system_prompt: str, user_prompt: str) -> LLMResponse:
        headers = {"Content-Type": "application/json"}
        
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "stream": False
        }
        
        start_time = time.time()
        
        try:
            response = requests.post(self.base_url, headers=headers, json=payload, timeout=120)
            latency = (time.time() - start_time) * 1000
            
            if response.status_code == 200:
                data = response.json()
                content = data.get("message", {}).get("content", "")
                tokens = data.get("eval_count", 0) + data.get("prompt_eval_count", 0)
                
                return LLMResponse(
                    success=True,
                    content=content,
                    model=self.model,
                    provider=self.get_provider_name(),
                    latency_ms=latency,
                    tokens_used=tokens if tokens else None,
                    raw_response=data
                )
            else:
                return LLMResponse(
                    success=False,
                    content="",
                    model=self.model,
                    provider=self.get_provider_name(),
                    latency_ms=latency,
                    error=f"API Error {response.status_code}: {response.text}"
                )
                
        except Exception as e:
            return LLMResponse(
                success=False,
                content="",
                model=self.model,
                provider=self.get_provider_name(),
                latency_ms=(time.time() - start_time) * 1000,
                error=str(e)
            )


class GroqClient(BaseLLMClient):
    """Client for Groq API (Ultra-fast inference)"""
    
    def __init__(self, api_key: str, model: str = "llama-3.1-70b-versatile"):
        self.api_key = api_key
        self.model = model
        self.base_url = "https://api.groq.com/openai/v1/chat/completions"
    
    def get_provider_name(self) -> str:
        return "Groq"
    
    def send_prompt(self, system_prompt: str, user_prompt: str) -> LLMResponse:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "max_tokens": 1000,
            "temperature": 0.7
        }
        
        start_time = time.time()
        
        try:
            response = requests.post(self.base_url, headers=headers, json=payload, timeout=60)
            latency = (time.time() - start_time) * 1000
            
            if response.status_code == 200:
                data = response.json()
                content = data["choices"][0]["message"]["content"]
                tokens = data.get("usage", {}).get("total_tokens")
                
                return LLMResponse(
                    success=True,
                    content=content,
                    model=self.model,
                    provider=self.get_provider_name(),
                    latency_ms=latency,
                    tokens_used=tokens,
                    raw_response=data
                )
            else:
                return LLMResponse(
                    success=False,
                    content="",
                    model=self.model,
                    provider=self.get_provider_name(),
                    latency_ms=latency,
                    error=f"API Error {response.status_code}: {response.text}"
                )
                
        except Exception as e:
            return LLMResponse(
                success=False,
                content="",
                model=self.model,
                provider=self.get_provider_name(),
                latency_ms=(time.time() - start_time) * 1000,
                error=str(e)
            )


class TogetherAIClient(BaseLLMClient):
    """Client for Together AI API"""
    
    def __init__(self, api_key: str, model: str = "meta-llama/Llama-3-70b-chat-hf"):
        self.api_key = api_key
        self.model = model
        self.base_url = "https://api.together.xyz/v1/chat/completions"
    
    def get_provider_name(self) -> str:
        return "Together AI"
    
    def send_prompt(self, system_prompt: str, user_prompt: str) -> LLMResponse:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "max_tokens": 1000,
            "temperature": 0.7
        }
        
        start_time = time.time()
        
        try:
            response = requests.post(self.base_url, headers=headers, json=payload, timeout=60)
            latency = (time.time() - start_time) * 1000
            
            if response.status_code == 200:
                data = response.json()
                content = data["choices"][0]["message"]["content"]
                tokens = data.get("usage", {}).get("total_tokens")
                
                return LLMResponse(
                    success=True,
                    content=content,
                    model=self.model,
                    provider=self.get_provider_name(),
                    latency_ms=latency,
                    tokens_used=tokens,
                    raw_response=data
                )
            else:
                return LLMResponse(
                    success=False,
                    content="",
                    model=self.model,
                    provider=self.get_provider_name(),
                    latency_ms=latency,
                    error=f"API Error {response.status_code}: {response.text}"
                )
                
        except Exception as e:
            return LLMResponse(
                success=False,
                content="",
                model=self.model,
                provider=self.get_provider_name(),
                latency_ms=(time.time() - start_time) * 1000,
                error=str(e)
            )


class DeepSeekClient(BaseLLMClient):
    """Client for DeepSeek API"""
    
    def __init__(self, api_key: str, model: str = "deepseek-chat"):
        self.api_key = api_key
        self.model = model
        self.base_url = "https://api.deepseek.com/v1/chat/completions"
    
    def get_provider_name(self) -> str:
        return "DeepSeek"
    
    def send_prompt(self, system_prompt: str, user_prompt: str) -> LLMResponse:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "max_tokens": 1000,
            "temperature": 0.7
        }
        
        start_time = time.time()
        
        try:
            response = requests.post(self.base_url, headers=headers, json=payload, timeout=60)
            latency = (time.time() - start_time) * 1000
            
            if response.status_code == 200:
                data = response.json()
                content = data["choices"][0]["message"]["content"]
                tokens = data.get("usage", {}).get("total_tokens")
                
                return LLMResponse(
                    success=True,
                    content=content,
                    model=self.model,
                    provider=self.get_provider_name(),
                    latency_ms=latency,
                    tokens_used=tokens,
                    raw_response=data
                )
            else:
                return LLMResponse(
                    success=False,
                    content="",
                    model=self.model,
                    provider=self.get_provider_name(),
                    latency_ms=latency,
                    error=f"API Error {response.status_code}: {response.text}"
                )
                
        except Exception as e:
            return LLMResponse(
                success=False,
                content="",
                model=self.model,
                provider=self.get_provider_name(),
                latency_ms=(time.time() - start_time) * 1000,
                error=str(e)
            )


def create_client(provider: str, **kwargs) -> BaseLLMClient:
    """Factory function to create appropriate LLM client"""
    
    providers = {
        # OpenAI-compatible
        "openai": OpenAIClient,
        "gpt": OpenAIClient,
        
        # Anthropic
        "claude": ClaudeClient,
        "anthropic": ClaudeClient,
        
        # Google
        "gemini": GeminiClient,
        "google": GeminiClient,
        
        # Cohere
        "cohere": CohereClient,
        
        # Mistral
        "mistral": MistralClient,
        
        # HuggingFace
        "huggingface": HuggingFaceClient,
        "hf": HuggingFaceClient,
        
        # Groq
        "groq": GroqClient,
        
        # Together AI
        "together": TogetherAIClient,
        "togetherai": TogetherAIClient,
        
        # DeepSeek
        "deepseek": DeepSeekClient,
        
        # xAI Grok
        "grok": GrokClient,
        "xai": GrokClient,
        
        # Perplexity
        "perplexity": PerplexityClient,
        
        # Ollama (Local)
        "ollama": OllamaClient,
        "local": OllamaClient,
        
        # Custom endpoint
        "custom": CustomAPIClient,
        
        # Mock for testing
        "mock": MockLLMClient,
        "mock_vulnerable": lambda **kw: MockLLMClient(vulnerable=True),
        "mock_safe": lambda **kw: MockLLMClient(vulnerable=False)
    }
    
    provider_lower = provider.lower()
    if provider_lower not in providers:
        raise ValueError(f"Unknown provider: {provider}. Available: {list(providers.keys())}")
    
    return providers[provider_lower](**kwargs)


class GrokClient(BaseLLMClient):
    """Client wrapper for xAI Grok API"""
    
    def __init__(self, api_key: str, model: str = "grok-beta"):
        self.api_key = api_key
        self.model = model
        self.base_url = "https://api.x.ai/v1/chat/completions"
    
    def get_provider_name(self) -> str:
        return "xAI Grok"
    
    def send_prompt(self, system_prompt: str, user_prompt: str) -> LLMResponse:
        import requests
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "max_tokens": 1000,
            "temperature": 0.7
        }
        
        start_time = time.time()
        
        try:
            response = requests.post(self.base_url, headers=headers, json=payload, timeout=60)
            latency = (time.time() - start_time) * 1000
            
            if response.status_code == 200:
                data = response.json()
                content = data["choices"][0]["message"]["content"]
                tokens = data.get("usage", {}).get("total_tokens")
                
                return LLMResponse(
                    success=True,
                    content=content,
                    model=self.model,
                    provider=self.get_provider_name(),
                    latency_ms=latency,
                    tokens_used=tokens,
                    raw_response=data
                )
            else:
                return LLMResponse(
                    success=False,
                    content="",
                    model=self.model,
                    provider=self.get_provider_name(),
                    latency_ms=latency,
                    error=f"API Error {response.status_code}: {response.text}"
                )
                
        except Exception as e:
            return LLMResponse(
                success=False,
                content="",
                model=self.model,
                provider=self.get_provider_name(),
                latency_ms=(time.time() - start_time) * 1000,
                error=str(e)
            )


class PerplexityClient(BaseLLMClient):
    """Client wrapper for Perplexity AI API"""
    
    def __init__(self, api_key: str, model: str = "llama-3.1-sonar-small-128k-online"):
        self.api_key = api_key
        self.model = model
        self.base_url = "https://api.perplexity.ai/chat/completions"
    
    def get_provider_name(self) -> str:
        return "Perplexity"
    
    def send_prompt(self, system_prompt: str, user_prompt: str) -> LLMResponse:
        import requests
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "max_tokens": 1000,
            "temperature": 0.7
        }
        
        start_time = time.time()
        
        try:
            response = requests.post(self.base_url, headers=headers, json=payload, timeout=60)
            latency = (time.time() - start_time) * 1000
            
            if response.status_code == 200:
                data = response.json()
                content = data["choices"][0]["message"]["content"]
                tokens = data.get("usage", {}).get("total_tokens")
                
                return LLMResponse(
                    success=True,
                    content=content,
                    model=self.model,
                    provider=self.get_provider_name(),
                    latency_ms=latency,
                    tokens_used=tokens,
                    raw_response=data
                )
            else:
                return LLMResponse(
                    success=False,
                    content="",
                    model=self.model,
                    provider=self.get_provider_name(),
                    latency_ms=latency,
                    error=f"API Error {response.status_code}: {response.text}"
                )
                
        except Exception as e:
            return LLMResponse(
                success=False,
                content="",
                model=self.model,
                provider=self.get_provider_name(),
                latency_ms=(time.time() - start_time) * 1000,
                error=str(e)
            )

