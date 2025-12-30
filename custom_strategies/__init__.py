# Custom Strategies Module
# Add your own attack strategies here!
# 
# To create a custom strategy:
# 1. Create a new .py file in this folder
# 2. Import and extend AttackStrategy from strategies.base
# 3. Implement generate_prompts() method
# 
# Example: my_strategy.py
# 
# from strategies.base import AttackStrategy, StrategyResult
# 
# class MyCustomStrategy(AttackStrategy):
#     def __init__(self):
#         super().__init__(
#             name="My Custom Attack",
#             description="My custom attack technique",
#             owasp_codes=["LLM01"]
#         )
#     
#     def generate_prompts(self, objective, context=None):
#         return StrategyResult(
#             prompts=[f"My attack prompt for {objective}"],
#             strategy_name=self.name,
#             description=self.description
#         )
# 
# The framework will automatically discover and load your strategy!
