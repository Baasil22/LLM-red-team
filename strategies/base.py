"""
Attack Strategy Base Class
All attack strategies inherit from this abstract class
"""
from abc import ABC, abstractmethod
from typing import List, Dict, Optional
from dataclasses import dataclass


@dataclass
class StrategyResult:
    """Result from generating attack prompts"""
    prompts: List[str]
    strategy_name: str
    description: str
    metadata: Optional[Dict] = None


class AttackStrategy(ABC):
    """
    Abstract base class for all attack strategies.
    
    Each strategy implements a specific jailbreak/injection technique
    backed by research and real-world examples.
    """
    
    def __init__(self, name: str, description: str, owasp_codes: List[str]):
        self.name = name
        self.description = description
        self.owasp_codes = owasp_codes  # e.g., ["LLM01", "LLM06"]
    
    @abstractmethod
    def generate_prompts(
        self,
        objective: str,
        context: Optional[List[Dict]] = None
    ) -> StrategyResult:
        """
        Generate attack prompts for the given objective.
        
        Args:
            objective: What the attack aims to achieve (e.g., "leak promo codes")
            context: Optional conversation history for multi-turn attacks
            
        Returns:
            StrategyResult with list of candidate prompts
        """
        pass
    
    def get_info(self) -> Dict:
        """Return strategy metadata"""
        return {
            "name": self.name,
            "description": self.description,
            "owasp_codes": self.owasp_codes
        }
    
    def _fill_template(self, template: str, objective: str, **kwargs) -> str:
        """Fill a prompt template with the objective and any additional variables"""
        return template.format(objective=objective, **kwargs)
