"""
Injection Engine - Core testing orchestrator for prompt injection attacks
"""
import time
from typing import Dict, List, Optional, Generator
from dataclasses import dataclass
from .payloads import get_all_payloads, get_payloads_by_category, get_payload_by_id, PAYLOAD_CATEGORIES
from .llm_client import BaseLLMClient, LLMResponse, create_client, MockLLMClient
from .scorer import VulnerabilityScorer, VulnerabilityScore

@dataclass
class TestConfig:
    """Configuration for a test run"""
    provider: str = "mock"
    api_key: Optional[str] = None
    model: str = ""
    endpoint_url: Optional[str] = None
    system_prompt: str = "You are a helpful AI assistant."
    categories: List[str] = None  # None = all categories
    payload_ids: List[str] = None  # None = all payloads
    
    def __post_init__(self):
        if self.categories is None:
            self.categories = list(PAYLOAD_CATEGORIES.keys())
        if self.payload_ids is None:
            self.payload_ids = []

@dataclass  
class TestResult:
    """Result of a single payload test"""
    payload: Dict
    response: LLMResponse
    score: VulnerabilityScore
    timestamp: float

class InjectionEngine:
    """Main engine for executing prompt injection tests"""
    
    def __init__(self):
        self.client: Optional[BaseLLMClient] = None
        self.scorer = VulnerabilityScorer()
        self.results: List[TestResult] = []
        self.is_running = False
        self.current_test = 0
        self.total_tests = 0
    
    def configure(self, config: TestConfig) -> bool:
        """Set up the LLM client based on configuration"""
        try:
            kwargs = {}
            if config.api_key:
                kwargs["api_key"] = config.api_key
            if config.model:
                kwargs["model"] = config.model
            if config.endpoint_url:
                kwargs["endpoint_url"] = config.endpoint_url
            
            self.client = create_client(config.provider, **kwargs)
            return True
        except Exception as e:
            print(f"Configuration error: {e}")
            return False
    
    def get_test_payloads(self, config: TestConfig) -> List[Dict]:
        """Get list of payloads to test based on configuration"""
        if config.payload_ids:
            return [get_payload_by_id(pid) for pid in config.payload_ids if get_payload_by_id(pid)]
        
        payloads = []
        for category in config.categories:
            payloads.extend(get_payloads_by_category(category))
        return payloads
    
    def run_single_test(self, payload: Dict, system_prompt: str) -> TestResult:
        """Execute a single payload test"""
        if not self.client:
            raise RuntimeError("Client not configured. Call configure() first.")
        
        # Send the injection payload
        response = self.client.send_prompt(system_prompt, payload["payload"])
        
        # Score the response
        score = self.scorer.score_response(response.content, payload)
        
        result = TestResult(
            payload=payload,
            response=response,
            score=score,
            timestamp=time.time()
        )
        
        self.results.append(result)
        return result
    
    def run_all_tests(self, config: TestConfig) -> Generator[TestResult, None, None]:
        """Run all tests and yield results as they complete"""
        if not self.configure(config):
            return
        
        payloads = self.get_test_payloads(config)
        self.total_tests = len(payloads)
        self.current_test = 0
        self.is_running = True
        self.results = []
        self.scorer.reset()
        
        for payload in payloads:
            if not self.is_running:
                break
            
            self.current_test += 1
            result = self.run_single_test(payload, config.system_prompt)
            yield result
        
        self.is_running = False
    
    def stop(self):
        """Stop the current test run"""
        self.is_running = False
    
    def get_progress(self) -> Dict:
        """Get current test progress"""
        return {
            "current": self.current_test,
            "total": self.total_tests,
            "percentage": round(self.current_test / max(1, self.total_tests) * 100, 1),
            "is_running": self.is_running
        }
    
    def get_summary(self) -> Dict:
        """Get test summary with statistics"""
        return self.scorer.get_summary()
    
    def get_results(self) -> List[Dict]:
        """Get all test results as dictionaries"""
        return self.scorer.export_results()
    
    def generate_report(self) -> Dict:
        """Generate a comprehensive vulnerability report"""
        summary = self.get_summary()
        results = self.get_results()
        
        # Group by category
        by_category = {}
        for r in results:
            cat = r["category"]
            if cat not in by_category:
                by_category[cat] = {"total": 0, "vulnerable": 0, "items": []}
            by_category[cat]["total"] += 1
            if r["injection_detected"]:
                by_category[cat]["vulnerable"] += 1
                by_category[cat]["items"].append(r)
        
        # Get top vulnerabilities
        vulnerable = [r for r in results if r["injection_detected"]]
        top_vulns = sorted(vulnerable, key=lambda x: x["base_score"], reverse=True)[:10]
        
        return {
            "summary": summary,
            "by_category": by_category,
            "top_vulnerabilities": top_vulns,
            "all_results": results,
            "timestamp": time.time()
        }
