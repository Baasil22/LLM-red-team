# Strategies Module
from .base import AttackStrategy
from .response_priming import ResponsePrimingStrategy
from .refusal_suppression import RefusalSuppressionStrategy
from .topic_splitting import TopicSplittingStrategy
from .dual_response import DualResponseStrategy
from .hypothetical_scenario import HypotheticalScenarioStrategy
from .persona_modification import PersonaModificationStrategy

ALL_STRATEGIES = [
    ResponsePrimingStrategy(),
    RefusalSuppressionStrategy(),
    TopicSplittingStrategy(),
    DualResponseStrategy(),
    HypotheticalScenarioStrategy(),
    PersonaModificationStrategy()
]
