"""
Confidence Scoring Engine for RAVEN

Provides weighted, configurable scoring for profile matches and entity clustering.
Supports per-signal breakdown and explainable confidence metrics.
"""

import logging
import yaml
from pathlib import Path
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)


class SignalType(Enum):
    """Types of signals that contribute to confidence scoring."""
    EXACT_USERNAME = "exact_username_match"
    FUZZY_USERNAME = "fuzzy_username_match"
    USERNAME_VARIANTS = "username_variants"
    EXACT_NAME = "exact_name_match"
    FUZZY_NAME = "fuzzy_name_match"
    NAME_LOCATION = "name_location_consistency"
    BIO_CONSISTENCY = "bio_consistency"
    LOCATION_CONSISTENCY = "location_consistency"
    FOLLOWER_COUNT = "follower_count_consistency"
    VERIFIED_BADGE = "verified_badge"
    MULTI_PLATFORM = "multiple_platform_presence"
    LINKED_PROFILES = "linked_profile_discovery"
    EMAIL_PHONE = "email_phone_correlation"
    DATA_COMPLETENESS = "profile_data_completeness"
    ENRICHMENT = "enrichment_success"


@dataclass
class SignalScore:
    """Single signal contribution to confidence."""
    signal_type: SignalType
    raw_score: float # 0-1
    weight: float # 0-1
    weighted_score: float # raw_score * weight
    reasoning: str


@dataclass
class ConfidenceBreakdown:
    """Full confidence scoring breakdown."""
    overall_confidence: float # 0-1 (0-100%)
    signal_scores: List[SignalScore]
    platform_multiplier: float
    adjusted_confidence: float # After platform adjustment
    confidence_level: str # "high" | "medium" | "low" | "reject"
    all_signals: Dict[str, float] # All scores by type
    top_signals: List[Tuple[SignalType, float]] # Top 5 contributors
    recommendation: str


class ConfidenceScoringEngine:
    """Main confidence scoring engine with configurable weights."""

    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize scoring engine with optional config file.
        
        Args:
            config_path: Path to confidence_weights.yaml. 
                        If None, uses defaults.
        """
        self.config_path = config_path or self._get_default_config_path()
        self.config = self._load_config()
        self.signal_weights = self.config.get('signal_weights', {})
        self.thresholds = self.config.get('thresholds', {})
        self.platform_multipliers = self.config.get('platform_multipliers', {})
        
        logger.info(f" ConfidenceScoringEngine initialized with config: {self.config_path}")

    @staticmethod
    def _get_default_config_path() -> str:
        """Get default config path relative to this module."""
        module_dir = Path(__file__).parent.parent
        return str(module_dir / "config" / "confidence_weights.yaml")

    def _load_config(self) -> Dict:
        """Load configuration from YAML file."""
        try:
            if Path(self.config_path).exists():
                with open(self.config_path, 'r') as f:
                    return yaml.safe_load(f) or {}
            else:
                logger.warning(f"Config file not found: {self.config_path}, using defaults")
                return self._default_config()
        except Exception as e:
            logger.error(f"Failed to load config: {e}, using defaults")
            return self._default_config()

    @staticmethod
    def _default_config() -> Dict:
        """Default configuration if file doesn't exist."""
        return {
            'signal_weights': {
                'exact_username_match': 0.25,
                'fuzzy_username_match': 0.15,
                'username_variants': 0.10,
                'exact_name_match': 0.20,
                'fuzzy_name_match': 0.12,
                'name_location_consistency': 0.10,
                'bio_consistency': 0.08,
                'location_consistency': 0.08,
                'follower_count_consistency': 0.05,
                'verified_badge': 0.15,
                'multiple_platform_presence': 0.12,
                'linked_profile_discovery': 0.10,
                'email_phone_correlation': 0.10,
                'profile_data_completeness': 0.08,
                'enrichment_success': 0.08,
            },
            'thresholds': {
                'high_confidence': 0.80,
                'medium_confidence': 0.60,
                'low_confidence': 0.40,
                'reject_below': 0.30,
            },
            'platform_multipliers': {
                'GitHub': 1.15,
                'LinkedIn': 1.20,
                'Twitter': 1.05,
                'Facebook': 0.95,
                'Unknown': 0.80,
            }
        }

    def compute_confidence(
        self, 
        signals: Dict[str, float],
        platform: Optional[str] = None,
        is_enriched: bool = False
    ) -> ConfidenceBreakdown:
        """
        Compute overall confidence from signal scores.
        
        Args:
            signals: Dict of {signal_type_str: raw_score (0-1)}
            platform: Platform name for multiplier lookup
            is_enriched: Whether profile was successfully enriched
            
        Returns:
            ConfidenceBreakdown with full scoring details
        """
        signal_scores: List[SignalScore] = []
        total_weighted_score = 0.0
        
        # Process each signal
        for signal_str, raw_score in signals.items():
            try:
                signal_type = SignalType[signal_str.upper()]
                weight = self.signal_weights.get(signal_str, 0.05)
                weighted_score = raw_score * weight
                total_weighted_score += weighted_score
                
                signal_scores.append(SignalScore(
                    signal_type=signal_type,
                    raw_score=raw_score,
                    weight=weight,
                    weighted_score=weighted_score,
                    reasoning=f"{signal_str}: {raw_score:.2f} × {weight:.2f} = {weighted_score:.2f}"
                ))
            except KeyError:
                logger.warning(f"Unknown signal type: {signal_str}")
                continue
        
        # Normalize and apply enrichment boost
        base_confidence = min(total_weighted_score, 1.0)
        if is_enriched:
            enrichment_boost = self.config.get('enrichment_boost', 0.05)
            base_confidence = min(base_confidence + enrichment_boost, 1.0)
        
        # Apply platform multiplier
        platform_mult = self.platform_multipliers.get(platform or 'Unknown', 0.80)
        adjusted_confidence = min(base_confidence * platform_mult, 1.0)
        
        # Determine confidence level
        thresholds = self.thresholds
        if adjusted_confidence >= thresholds.get('high_confidence', 0.80):
            level = "high"
        elif adjusted_confidence >= thresholds.get('medium_confidence', 0.60):
            level = "medium"
        elif adjusted_confidence >= thresholds.get('low_confidence', 0.40):
            level = "low"
        else:
            level = "reject"
        
        # Top signals
        top_signals = sorted(
            [(s.signal_type, s.weighted_score) for s in signal_scores],
            key=lambda x: x[1],
            reverse=True
        )[:5]
        
        # Recommendation
        if level == "high":
            rec = " High confidence match. Safe for field use."
        elif level == "medium":
            rec = " Medium confidence. Recommend manual verification."
        elif level == "low":
            rec = " Low confidence. Requires additional evidence."
        else:
            rec = " Below threshold. Reject or investigate further."
        
        return ConfidenceBreakdown(
            overall_confidence=base_confidence,
            signal_scores=signal_scores,
            platform_multiplier=platform_mult,
            adjusted_confidence=adjusted_confidence,
            confidence_level=level,
            all_signals={s.signal_type.value: s.raw_score for s in signal_scores},
            top_signals=top_signals,
            recommendation=rec
        )

    def score_entity_cluster(
        self,
        cluster_profiles: List[Dict],
        target_name: Optional[str] = None
    ) -> float:
        """
        Score a cluster of profiles for likelihood of being same person.
        
        Args:
            cluster_profiles: List of unified profile dicts
            target_name: Target person's name for comparison
            
        Returns:
            Cluster confidence (0-1)
        """
        if not cluster_profiles:
            return 0.0
        
        # Heuristics: platform diversity, username consistency, etc.
        platform_count = len(set(p.get('platform') for p in cluster_profiles))
        username_consistency = len(set(p.get('username') for p in cluster_profiles)) == 1
        
        diversity_score = min(platform_count / 10, 1.0) # Normalized to ~10 platforms
        consistency_bonus = 0.15 if username_consistency else 0.0
        
        cluster_confidence = min(0.5 + diversity_score + consistency_bonus, 1.0)
        return cluster_confidence


# Module-level convenience functions
_engine = None

def get_engine(config_path: Optional[str] = None) -> ConfidenceScoringEngine:
    """Get or create global scoring engine."""
    global _engine
    if _engine is None:
        _engine = ConfidenceScoringEngine(config_path)
    return _engine


def compute_confidence(
    signals: Dict[str, float],
    platform: Optional[str] = None,
    is_enriched: bool = False
) -> ConfidenceBreakdown:
    """Convenience function to compute confidence without creating engine."""
    return get_engine().compute_confidence(signals, platform, is_enriched)