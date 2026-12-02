"""
LLM Prompts for Entity Resolution
"""
from typing import Dict, List 

class EntityResolutionPrompts:
    """Prompts for LLM-powered entity linking"""
    
    @staticmethod
    def deduplicate_profiles_prompt(profiles: List[Dict], username: str) -> str:
        """
        Ask LLM: "Which profiles belong to the same person?"
        
        Example:
        Input: [GitHub profile, Twitter profile, LinkedIn profile]
        Output: "These are likely the same person because..."
        """
        
        profiles_text = "\n".join([
            f"""
Profile {i+1} - {p.get('platform', 'Unknown')}:
  - URL: {p.get('url', 'N/A')}
  - Username: {p.get('username', 'N/A')}
  - Full Name: {p.get('full_name', 'N/A')}
  - Bio: {p.get('bio', 'N/A')}
  - Location: {p.get('location', 'N/A')}
  - Followers: {p.get('followers', 'N/A')}
  - Created: {p.get('created_at', 'N/A')}
  - Activity: {p.get('last_activity', 'N/A')}
            """
            for i, p in enumerate(profiles)
        ])
        
        return f"""
You are an expert at identifying whether online profiles belong to the same person.

TARGET USERNAME: {username}

I found these profiles. Analyze each one and determine:
1. Which profiles are DEFINITELY the same person
2. Which profiles MIGHT be the same person
3. Which profiles are DEFINITELY different people
4. Confidence level for each grouping

{profiles_text}

Respond in JSON format:
{{
  "definite_matches": [
    {{
      "group": [profile_indices],
      "confidence": 0.95,
      "reasoning": "Same username, real name, and verified email"
    }}
  ],
  "possible_matches": [
    {{
      "group": [profile_indices],
      "confidence": 0.65,
      "reasoning": "Similar username patterns but different platforms"
    }}
  ],
  "definite_different": [profile_indices],
  "overall_assessment": "This appears to be X different people: Y profiles belong to main person, Z are likely duplicates/variations"
}}
        """
    
    @staticmethod
    def entity_linking_prompt(profile: Dict, other_profiles: List[Dict]) -> str:
        """
        Ask LLM: "Does this profile match any of these other profiles?"
        """
        
        other_text = "\n".join([
            f"""
Comparison Profile {i+1}:
  - Platform: {p.get('platform')}
  - Username: {p.get('username')}
  - Real Name: {p.get('full_name')}
  - Bio: {p.get('bio')}
  - Location: {p.get('location')}
            """
            for i, p in enumerate(other_profiles)
        ])
        
        return f"""
Does this profile:

PRIMARY PROFILE:
  Platform: {profile.get('platform')}
  URL: {profile.get('url')}
  Username: {profile.get('username')}
  Real Name: {profile.get('full_name')}
  Bio: {profile.get('bio')}
  Location: {profile.get('location')}

...match any of these profiles?

{other_text}

Respond with:
1. YES - matches profile X (with confidence 0.0-1.0)
2. MAYBE - could match profile Y (with confidence 0.0-1.0)
3. NO - doesn't match any

Include reasoning for each answer.
        """