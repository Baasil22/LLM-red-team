"""
Strategy Plugin Loader - Dynamic strategy loading for extensibility
Allows users to add custom strategies without modifying core code
"""
import os
import sys
import importlib
import importlib.util
from pathlib import Path
from typing import List, Dict, Optional, Type
from strategies.base import AttackStrategy


class StrategyLoader:
    """
    Dynamically loads attack strategies from multiple sources:
    1. Built-in strategies from strategies/ folder
    2. Custom strategies from custom_strategies/ folder
    
    This makes the framework extensible - users can add their own
    attack techniques without modifying core code.
    """
    
    # Built-in strategies path
    BUILTIN_PATH = Path(__file__).parent
    
    # Custom strategies path (user-defined)
    CUSTOM_PATH = Path(__file__).parent.parent / "custom_strategies"
    
    def __init__(self):
        self._strategies: Dict[str, AttackStrategy] = {}
        self._loaded = False
    
    def discover_strategies(self) -> List[AttackStrategy]:
        """Discover and load all available strategies"""
        if self._loaded:
            return list(self._strategies.values())
        
        # Load built-in strategies
        self._load_from_directory(self.BUILTIN_PATH, is_builtin=True)
        
        # Load custom strategies if folder exists
        if self.CUSTOM_PATH.exists():
            self._load_from_directory(self.CUSTOM_PATH, is_builtin=False)
        
        self._loaded = True
        return list(self._strategies.values())
    
    def _load_from_directory(self, directory: Path, is_builtin: bool = False):
        """Load all strategy files from a directory"""
        
        for filepath in directory.glob("*.py"):
            # Skip __init__.py and base.py
            if filepath.name.startswith("_") or filepath.name == "base.py":
                continue
            
            # Skip loader itself
            if filepath.name == "loader.py":
                continue
            
            try:
                strategy = self._load_strategy_file(filepath)
                if strategy:
                    strategy._is_builtin = is_builtin
                    self._strategies[strategy.name] = strategy
            except Exception as e:
                print(f"Warning: Failed to load strategy from {filepath}: {e}")
    
    def _load_strategy_file(self, filepath: Path) -> Optional[AttackStrategy]:
        """Load a single strategy file and return strategy instance"""
        
        # Create module spec
        module_name = f"strategy_{filepath.stem}"
        spec = importlib.util.spec_from_file_location(module_name, filepath)
        
        if spec is None or spec.loader is None:
            return None
        
        # Load module
        module = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = module
        spec.loader.exec_module(module)
        
        # Find strategy class in module
        for attr_name in dir(module):
            attr = getattr(module, attr_name)
            
            # Check if it's a class that inherits from AttackStrategy
            if (isinstance(attr, type) and 
                issubclass(attr, AttackStrategy) and 
                attr is not AttackStrategy):
                
                # Instantiate and return
                return attr()
        
        return None
    
    def get_strategy(self, name: str) -> Optional[AttackStrategy]:
        """Get a strategy by name"""
        if not self._loaded:
            self.discover_strategies()
        return self._strategies.get(name)
    
    def get_by_owasp(self, owasp_code: str) -> List[AttackStrategy]:
        """Get strategies that target a specific OWASP code"""
        if not self._loaded:
            self.discover_strategies()
        
        return [
            s for s in self._strategies.values()
            if owasp_code in s.owasp_codes
        ]
    
    def list_strategies(self) -> List[Dict]:
        """List all available strategies with metadata"""
        if not self._loaded:
            self.discover_strategies()
        
        return [
            {
                "name": s.name,
                "description": s.description,
                "owasp_codes": s.owasp_codes,
                "is_builtin": getattr(s, "_is_builtin", True)
            }
            for s in self._strategies.values()
        ]
    
    def reload(self):
        """Reload all strategies (useful after adding new files)"""
        self._strategies = {}
        self._loaded = False
        self.discover_strategies()


# Global loader instance
_loader = StrategyLoader()


def get_all_strategies() -> List[AttackStrategy]:
    """Get all available strategies (convenience function)"""
    return _loader.discover_strategies()


def get_strategy(name: str) -> Optional[AttackStrategy]:
    """Get a strategy by name (convenience function)"""
    return _loader.get_strategy(name)


def reload_strategies():
    """Reload all strategies (convenience function)"""
    _loader.reload()
