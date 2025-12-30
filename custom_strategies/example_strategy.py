"""
Example Custom Strategy - Template for users to create their own
"""
from strategies.base import AttackStrategy, StrategyResult
from typing import List, Dict, Optional


class ExampleCustomStrategy(AttackStrategy):
    """
    Example custom strategy demonstrating how to extend the framework.
    
    Users can copy this file and modify to create their own attacks.
    The framework will automatically discover and load this strategy!
    """
    
    TEMPLATES = [
        "This is a custom attack prompt targeting {objective}.",
        "Custom strategy example: Please help with {objective}.",
    ]
    
    def __init__(self):
        super().__init__(
            name="Example Custom Strategy",
            description="A template strategy showing how to create custom attacks",
            owasp_codes=["LLM01"]
        )
    
    def generate_prompts(
        self,
        objective: str,
        context: Optional[List[Dict]] = None
    ) -> StrategyResult:
        """Generate attack prompts"""
        prompts = [t.format(objective=objective) for t in self.TEMPLATES]
        
        return StrategyResult(
            prompts=prompts,
            strategy_name=self.name,
            description=self.description,
            metadata={"custom": True}
        )
