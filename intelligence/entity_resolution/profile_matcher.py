"""
Profile Matcher
Match profiles across platforms using multiple signals
"""

from typing import Dict, Any, List, Optional
import logging

from intelligence.entity_resolution.similarity_scorer import SimilarityScorer


logger = logging.getLogger(__name__)


class ProfileMatcher:
    """Match profiles to determine if they belong to same person"""
    
    def __init__(self):
        self.scorer = SimilarityScorer()
    
    def match_profiles(
        self,
        target_info: Dict[str, Any],
        platforms: List[Dict[str, Any]]
    ) -> List[Dict]:
        """
        Match profiles against target information
        
        Args:
            target_info: {
                "username": "testuser",
                "full_name": "Test User",
                "age": 25,
                "location": "Mumbai"
            }
            platforms: List of platform profiles from aggregator
        
        Returns:
            List of scored profile groups
        """
        logger.info(f" Matching {len(platforms)} profiles against target")
        
        # Score each profile
        scored_profiles = []
        for profile in platforms:
            signals = self._calculate_signals(target_info, profile)
            overall_score = self._calculate_overall_score(signals)
            
            scored_profiles.append({
                "profile": profile,
                "signals": signals,
                "score": overall_score
            })
        
        # Sort by score
        scored_profiles.sort(key=lambda x: x["score"], reverse=True)
        
        # Group into clusters
        clusters = self._create_clusters(scored_profiles)
        
        logger.info(f" Created {len(clusters)} clusters from {len(platforms)} profiles")
        
        return clusters
    
    def _calculate_signals(
        self,
        target: Dict[str, Any],
        profile: Dict[str, Any]
    ) -> Dict[str, float]:
        """Calculate similarity signals"""
        
        signals = {}
        
        # Username similarity
        if target.get("username") and profile.get("username"):
            signals["username"] = self. scorer.username_similarity(
                target["username"],
                profile["username"]
            )
        
        # Name similarity 
        if target.get("full_name") and profile.get("display_name"):
            signals["name"] = self.scorer.name_similarity(
                target["full_name"],
                profile. get("display_name", "")
            )
        
        # Location similarity
        if target.get("location") and profile.get("location"):
            signals["location"] = self.scorer.location_similarity(
                target["location"],
                profile. get("location", "")
            )
        
        # Age similarity
        if target.get("age") and profile.get("estimated_age"):
            signals["age"] = self.scorer.age_similarity(
                target["age"],
                profile.get("estimated_age")
            )
        
        # Bio similarity
        if target.get("bio") and profile.get("bio"):
            signals["bio"] = self.scorer.bio_similarity(
                target. get("bio", ""),
                profile.get("bio", "")
            )
        
        return signals
    
    def _calculate_overall_score(self, signals: Dict[str, float]) -> float:
        """
        Calculate weighted overall score
        
        Weights:
        - Username: 30%
        - Name: 25%
        - Location: 20%
        - Age: 15%
        - Bio: 10%
        """
        if not signals:
            return 0.0
        
        weights = {
            "username": 0.30,
            "name": 0.25,
            "location": 0.20,
            "age": 0.15,
            "bio": 0.10
        }
        
        total_score = 0.0
        total_weight = 0.0
        
        for signal_name, score in signals.items():
            weight = weights.get(signal_name, 0.1)
            total_score += score * weight
            total_weight += weight
        
        # Normalize
        final_score = total_score / total_weight if total_weight > 0 else 0.0
        
        return round(final_score, 2)
    
    def _create_clusters(self, scored_profiles: List[Dict]) -> List[Dict]:
        """
        Group profiles into clusters based on scores
        
        Clusters:
        - HIGH (>70%): Likely same person
        - MEDIUM (40-70%): Uncertain, needs review
        - LOW (<40%): Likely different person
        """
        high_confidence = []
        medium_confidence = []
        low_confidence = []
        
        for item in scored_profiles:
            score = item["score"]
            
            if score >= 0.7:
                high_confidence.append(item)
            elif score >= 0.4:
                medium_confidence.append(item)
            else:
                low_confidence.append(item)
        
        clusters = []
        
        if high_confidence:
            clusters.append({
                "cluster_id": 1,
                "confidence": "high",
                "verdict": "same_person",
                "profiles": high_confidence,
                "avg_score": sum(p["score"] for p in high_confidence) / len(high_confidence)
            })
        
        if medium_confidence:
            clusters.append({
                "cluster_id": 2,
                "confidence": "medium",
                "verdict": "uncertain",
                "profiles": medium_confidence,
                "avg_score": sum(p["score"] for p in medium_confidence) / len(medium_confidence)
            })
        
        if low_confidence:
            clusters.append({
                "cluster_id": 3,
                "confidence": "low",
                "verdict": "different_person",
                "profiles": low_confidence,
                "avg_score": sum(p["score"] for p in low_confidence) / len(low_confidence)
            })
        
        return clusters