"""
Entity Resolution Module - Profile deduplication and linking
"""

from .heuristic_matcher import HeuristicMatcher, apply_heuristic_matching
from .fuzzy_matcher import FuzzyMatcher, apply_fuzzy_matching
from .llm_matcher import LLMMatcher, apply_llm_matching

__all__ = [
    "HeuristicMatcher",
    "FuzzyMatcher", 
    "LLMMatcher",
    "apply_heuristic_matching",
    "apply_fuzzy_matching",
    "apply_llm_matching"
]