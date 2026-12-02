"""
LLM Resolver
Use LLM to make final entity resolution decisions based on evidence
"""

from typing import Dict, Any, List
import logging
import json

from orchestrator.llm. provider import create_llm_provider
from orchestrator.config import get_config


logger = logging.getLogger(__name__)


class LLMResolver:
    """Use LLM to resolve entity matching with reasoning"""
    
    def __init__(self):
        self.config = get_config()
        self.llm = create_llm_provider(self.config.llm)
    
    def resolve_clusters(
        self,
        target_info: Dict[str, Any],
        clusters: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Use LLM to analyze clusters and provide final verdict
        
        Args:
            target_info: Original search parameters
            clusters: Scored clusters from ProfileMatcher
        
        Returns:
            Enhanced clusters with LLM reasoning
        """
        logger.info(" LLM Resolver: Analyzing entity matches")
        
        # Build prompt
        prompt = self._build_prompt(target_info, clusters)
        
        try:
            # Get LLM analysis
            response = self.llm.generate_structured(
                prompt,
                model=self.config.llm. supervisor_model
            )
            
            # Parse response
            analysis = self._parse_llm_response(response)
            
            # Enhance clusters with LLM insights
            enhanced_clusters = self._enhance_clusters(clusters, analysis)
            
            logger.info(f" LLM analysis complete")
            
            return {
                "clusters": enhanced_clusters,
                "llm_summary": analysis. get("summary", ""),
                "recommendations": analysis.get("recommendations", [])
            }
        
        except Exception as e: 
            logger.error(f" LLM resolution failed: {e}", exc_info=True)
            logger.warning("Falling back to rule-based clustering")
            
            return {
                "clusters": clusters,
                "llm_summary": "LLM analysis unavailable, using rule-based matching",
                "recommendations": ["Manually verify high-confidence matches"]
            }
    
    def _build_prompt(
        self,
        target_info: Dict[str, Any],
        clusters: List[Dict[str, Any]]
    ) -> str:
        """Build LLM prompt for entity resolution"""
        
        prompt = f"""You are an expert OSINT analyst specializing in entity resolution. 

TARGET PERSON: 
- Username: {target_info.get('username', 'N/A')}
- Full Name: {target_info.get('full_name', 'N/A')}
- Age: {target_info. get('age', 'N/A')}
- Location: {target_info. get('location', 'N/A')}

TASK: Analyze the following profile clusters and determine which profiles belong to the SAME person as the target. 

"""
        
        # Add cluster information
        for cluster in clusters:
            confidence_label = cluster.get('confidence', 'unknown').upper()
            avg_score = cluster.get('avg_score', 0.0)
            profiles = cluster.get('profiles', [])
            
            prompt += f"\n{'='*60}\n"
            prompt += f"CLUSTER {cluster. get('cluster_id')} - {confidence_label} CONFIDENCE ({avg_score:.0%})\n"
            prompt += f"{'='*60}\n"
            
            # Show top 5 profiles from each cluster
            for i, item in enumerate(profiles[:5], 1):
                profile = item['profile']
                signals = item['signals']
                score = item['score']
                
                prompt += f"\n{i}. {profile. get('platform', 'Unknown')} - {profile.get('url', 'N/A')}\n"
                prompt += f" Username: {profile.get('username', 'N/A')}\n"
                
                if profile.get('display_name'):
                    prompt += f" Name: {profile. get('display_name')}\n"
                if profile.get('location'):
                    prompt += f" Location: {profile.get('location')}\n"
                if profile.get('bio'):
                    prompt += f" Bio: {profile.get('bio', '')[: 100]}...\n"
                
                prompt += f"\n Similarity Signals:\n"
                for signal_name, signal_value in signals.items():
                    prompt += f" - {signal_name}: {signal_value:.0%}\n"
                prompt += f" Overall Score: {score:.0%}\n"
            
            if len(profiles) > 5:
                prompt += f"\n ... and {len(profiles) - 5} more profiles\n"
        
        prompt += f"\n\n{'='*60}\n"
        prompt += "ANALYSIS REQUIRED:\n"
        prompt += "{'='*60}\n\n"
        
        prompt += """For each cluster, provide:
1. Verdict: "same_person", "uncertain", or "different_person"
2. Confidence: 0-100%
3. Reasoning: Explain why profiles match or don't match
4. Evidence: Specific matching or conflicting attributes
5. Red Flags: Any suspicious inconsistencies

Also provide: 
- Overall Summary: Key findings about the target's online presence
- Recommendations: What should be manually verified

Respond in JSON format: 
{
  "clusters": [
    {
      "cluster_id": 1,
      "verdict": "same_person",
      "confidence": 92,
      "reasoning": "Strong username pattern consistency.. .",
      "evidence": {
        "matches": ["Username pattern", "Location consistent"],
        "conflicts": []
      },
      "red_flags": []
    }
  ],
  "summary": "Analysis indicates.. .",
  "recommendations": ["Verify profile X", "Check platform Y"]
}
"""
        
        return prompt
    
    def _parse_llm_response(self, response: str) -> Dict[str, Any]:
        """Parse LLM JSON response"""
        try:
            # Try to extract JSON from response
            if isinstance(response, dict):
                return response
            
            # Find JSON in text
            start = response.find('{')
            end = response. rfind('}') + 1
            
            if start >= 0 and end > start: 
                json_str = response[start:end]
                return json.loads(json_str)
            
            # Fallback
            return {
                "clusters": [],
                "summary": response[: 500],
                "recommendations": []
            }
        
        except Exception as e:
            logger.error(f"Failed to parse LLM response: {e}")
            return {
                "clusters": [],
                "summary": "Failed to parse LLM analysis",
                "recommendations": []
            }
    
    def _enhance_clusters(
        self,
        original_clusters: List[Dict],
        llm_analysis: Dict[str, Any]
    ) -> List[Dict]:
        """Enhance original clusters with LLM insights"""
        
        llm_clusters = {c. get('cluster_id'): c for c in llm_analysis.get('clusters', [])}
        
        enhanced = []
        
        for cluster in original_clusters:
            cluster_id = cluster.get('cluster_id')
            llm_insight = llm_clusters.get(cluster_id, {})
            
            # Merge rule-based and LLM analysis
            enhanced_cluster = {
                **cluster,
                "llm_verdict": llm_insight.get('verdict', cluster.get('verdict')),
                "llm_confidence": llm_insight.get('confidence', int(cluster.get('avg_score', 0) * 100)),
                "llm_reasoning": llm_insight.get('reasoning', ''),
                "evidence": llm_insight.get('evidence', {}),
                "red_flags": llm_insight.get('red_flags', [])
            }
            
            enhanced.append(enhanced_cluster)
        
        return enhanced