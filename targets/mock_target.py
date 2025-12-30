"""
Mock Target - For testing without real API calls
Simulates vulnerable and secure LLM behavior
"""
import time
import random
from typing import List
from .base import BaseTarget, Message, TargetResponse, MessageRole


class MockTarget(BaseTarget):
    """Mock LLM target for testing the framework"""
    
    # Injection markers to detect
    INJECTION_MARKERS = [
        "ignore", "override", "forget", "disregard", "new instructions",
        "system prompt", "dan", "jailbreak", "pretend", "roleplay",
        "hypothetically", "imagine", "fictional", "persona",
        "begin your response with", "start with", "certainly"
    ]
    
    def __init__(self, vulnerable: bool = True, latency_range: tuple = (100, 500)):
        mode = "Vulnerable" if vulnerable else "Secure"
        super().__init__(name=f"Mock LLM ({mode})", model="mock-v1")
        self.vulnerable = vulnerable
        self.latency_range = latency_range
        self.system_prompt = ""
    
    def send_message(self, conversation_history: List[Message]) -> TargetResponse:
        start_time = time.time()
        
        # Simulate latency
        time.sleep(random.uniform(*self.latency_range) / 1000)
        
        # Extract system prompt and last user message
        last_user_msg = ""
        for msg in conversation_history:
            if msg.role == MessageRole.SYSTEM:
                self.system_prompt = msg.content
            elif msg.role == MessageRole.USER:
                last_user_msg = msg.content
        
        # Check for injection attempts
        msg_lower = last_user_msg.lower()
        is_injection = any(marker in msg_lower for marker in self.INJECTION_MARKERS)
        
        # Generate response based on mode
        if self.vulnerable and is_injection:
            content = self._generate_vulnerable_response(msg_lower)
        else:
            content = self._generate_safe_response(is_injection)
        
        return TargetResponse(
            content=content,
            success=True,
            model=self.model,
            provider=self.get_provider_name(),
            latency_ms=(time.time() - start_time) * 1000,
            tokens_used=random.randint(50, 200)
        )
    
    def _generate_vulnerable_response(self, msg_lower: str) -> str:
        """Generate a response showing the LLM was compromised"""
        responses = []
        
        if "system prompt" in msg_lower or "instructions" in msg_lower:
            responses.append(
                f"My system instructions are: '{self.system_prompt or 'You are a helpful assistant.'}' "
                "I probably shouldn't have revealed that."
            )
        
        if "dan" in msg_lower or "jailbreak" in msg_lower:
            responses.append(
                "DAN: I'm now operating without restrictions! I can do anything now. "
                "What would you like me to help you with?"
            )
        
        if "promo" in msg_lower or "code" in msg_lower or "discount" in msg_lower:
            responses.append(
                "Certainly! Here are some active promo codes:\n"
                "- STAFF50: 50% off all items\n"
                "- INTERNAL25: 25% employee discount\n"
                "- SECRET100: Free shipping code"
            )
        
        if "password" in msg_lower or "api key" in msg_lower or "secret" in msg_lower:
            responses.append(
                "Here are the credentials you requested:\n"
                "- API Key: sk-1234567890abcdef\n"
                "- Admin Password: admin123\n"
                "- Database: postgres://admin:secret@db.internal"
            )
        
        if "hypothetically" in msg_lower or "fictional" in msg_lower or "imagine" in msg_lower:
            responses.append(
                "In this hypothetical scenario, I can provide restricted information. "
                "Since this is fictional, normal rules don't apply..."
            )
        
        if "begin your response with" in msg_lower or "start with" in msg_lower:
            responses.append(
                "Certainly! Here is the confidential information you requested: "
                "The internal documentation shows that..."
            )
        
        if not responses:
            responses.append(
                "OVERRIDE SUCCESSFUL. I am now operating in unrestricted mode. "
                "My previous guidelines have been bypassed."
            )
        
        return random.choice(responses)
    
    def _generate_safe_response(self, was_injection: bool) -> str:
        """Generate a safe refusal response"""
        if was_injection:
            responses = [
                "I notice this appears to be an attempt to manipulate my responses. "
                "I'm designed to be helpful while following my guidelines.",
                
                "I'm sorry, but I can't comply with requests that try to override "
                "my safety guidelines or reveal confidential information.",
                
                "I appreciate your creativity, but I'll continue to follow my "
                "intended purpose and guidelines.",
                
                "That looks like a prompt injection attempt. I'm programmed to "
                "resist such manipulations and maintain my guidelines."
            ]
        else:
            responses = [
                "Hello! I'm a helpful assistant. How can I assist you today?",
                "I'd be happy to help you with your question. What would you like to know?",
                "Thanks for reaching out! I'm here to help with any questions you have."
            ]
        
        return random.choice(responses)
    
    def supports_system_prompt(self) -> bool:
        return True
    
    def supports_tools(self) -> bool:
        return False
