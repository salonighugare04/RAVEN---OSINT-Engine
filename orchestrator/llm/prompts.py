from typing import Dict, Any, List


class SupervisorPrompts:
    """Prompt templates for the Supervisor node"""
    
    @staticmethod
    def tool_selection_prompt(user_input: Dict[str, Any], available_tools: List[str]) -> str:
        """
        Generate prompt for tool selection.
        
        Args:
            user_input:  User's search parameters
            available_tools: List of available tool names
        
        Returns:
            Formatted prompt
        """
        identifiers = []
        if user_input.get("username"):
            identifiers.append(f"Username: {user_input['username']}")
        if user_input. get("email"):
            identifiers.append(f"Email: {user_input['email']}")
        if user_input.get("phone"):
            identifiers.append(f"Phone: {user_input['phone']}")
        if user_input.get("name"):
            identifiers.append(f"Name: {user_input['name']}")
        
        identifiers_str = "\n".join(identifiers)
        tools_str = "\n".join([f"- {tool}" for tool in available_tools])
        
        mode = user_input.get("mode", "balanced")
        
        prompt = f"""You are an OSINT investigation supervisor. Your job is to select the best tools for gathering information about a target.

TARGET INFORMATION:
{identifiers_str}

Search Mode: {mode}

AVAILABLE TOOLS:
{tools_str}

TOOL DESCRIPTIONS:
- sherlock: Fast username search across 300+ social media platforms.  Best for quick username checks.
- holehe: Email verification on major sites (checks if email is registered). Very fast (2-5s).
- maigret: Comprehensive username search with metadata extraction. Slower but thorough (222+ sites).
- ghunt: Google account OSINT (profile, Gaia ID, services). Requires email.  Fast (3-5s).
- social_analyzer: Deep social media analysis with profile scraping. Very slow (160s+) but comprehensive.

SEARCH MODE GUIDELINES:
- fast: Use only sherlock, holehe, ghunt.  Skip maigret and social_analyzer.
- balanced: Use sherlock, holehe, ghunt, maigret.  Skip social_analyzer unless specifically needed.
- deep: Use all tools including social_analyzer for maximum coverage.

YOUR TASK:
1. Analyze the target information
2. Select which tools to run based on available identifiers
3. Decide parallelism (which tools can run simultaneously)
4. Estimate execution time
5. Provide reasoning for your choices

Respond with JSON in this format:
{{
    "tools_to_run": ["tool1", "tool2"],
    "reasoning": "Why these tools were selected",
    "parallel_groups": [["tool1", "tool2"], ["tool3"]],
    "estimated_time": 60,
    "skip_tools":  ["tool4"],
    "skip_reasons": {{"tool4": "Reason for skipping"}}
}}

IMPORTANT: 
- Only select tools that match available identifiers (e.g., don't select ghunt if no email provided)
- Respect the search mode (fast/balanced/deep)
- Group tools for parallel execution when possible
- Provide clear reasoning

Respond ONLY with valid JSON. 
"""
        return prompt


class CriticPrompts:
    """Prompt templates for the Critic node"""
    
    @staticmethod
    def validation_prompt(profile: Dict[str, Any], tool_results: List[Dict[str, Any]]) -> str:
        """
        Generate prompt for evidence validation.
        
        Args:
            profile: Unified profile data
            tool_results: Raw results from tools
        
        Returns: 
            Formatted prompt
        """
        import json
        
        profile_json = json.dumps(profile, indent=2, default=str)
        
        # Summarize tool results
        tool_summary = []
        for result in tool_results:
            tool_summary.append(f"- {result. get('tool_name', 'Unknown')}: {result.get('result_count', 0)} results, confidence {result.get('confidence_score', 0):.0%}")
        tool_summary_str = "\n". join(tool_summary)
        
        prompt = f"""You are an OSINT evidence critic. Your job is to validate findings and detect inconsistencies.

UNIFIED PROFILE:
{profile_json}

TOOL RESULTS SUMMARY:
{tool_summary_str}

YOUR TASK:
1. Cross-validate evidence from multiple sources
2. Detect conflicts (e.g., age mismatch, location contradictions, duplicate profiles)
3. Assess confidence of each platform profile
4. Adjust overall confidence based on evidence quality
5. Provide recommendations for manual verification

VALIDATION CRITERIA:
- Consistency:  Do profiles have consistent names, locations, bios?
- Verification: Are accounts verified or official?
- Activity: Recent activity suggests legitimate account
- Quality: High-quality profiles (complete info) vs low-quality (minimal info)
- Conflicts: Flag contradictions between sources

Respond with JSON in this format: 
{{
    "overall_status":  "accepted|review|rejected",
    "adjusted_confidence": 0.85,
    "conflicts": [
        {{
            "type": "age_mismatch|location_mismatch|name_mismatch|low_quality_source",
            "description": "Human-readable explanation",
            "severity": 0.7
        }}
    ],
    "platform_assessments": [
        {{
            "platform": "GitHub",
            "status": "accepted|review|rejected",
            "confidence":  0.95,
            "reasoning": "Why this confidence level"
        }}
    ],
    "summary": "Overall assessment in 1-2 sentences",
    "recommendations": ["Action 1", "Action 2"]
}}

IMPORTANT:
- Be skeptical of low-quality sources
- Penalize conflicting evidence
- Reward consistent signals across multiple platforms
- Flag profiles that need manual verification

Respond ONLY with valid JSON. 
"""
        return prompt


class DecisionPrompts:
    """Prompt templates for the Decision node"""
    
    @staticmethod
    def continue_prompt(state_summary: Dict[str, Any]) -> str:
        """
        Generate prompt for continue/stop decision.
        
        Args:
            state_summary: Summary of current state
        
        Returns:
            Formatted prompt
        """
        import json
        
        summary_json = json.dumps(state_summary, indent=2, default=str)
        
        prompt = f"""You are an OSINT investigation decision maker.  Decide whether to continue searching or stop. 

CURRENT STATE: 
{summary_json}

YOUR TASK: 
Decide whether to: 
1. STOP:  Enough high-quality evidence collected
2. CONTINUE: Need more tools or username variants

STOP CONDITIONS (any of these):
- Found 10+ high-confidence platforms
- Critical identifier found (e.g., Gaia ID, verified accounts)
- Execution time exceeds user's timeout preference
- All relevant tools already executed
- Maximum iterations reached

CONTINUE CONDITIONS: 
- Low confidence findings (need more evidence)
- Username variants not yet tested
- Key tools not yet executed (e.g., Maigret for deep search)

Respond with JSON: 
{{
    "decision":  "continue|stop",
    "reasoning":  "Why this decision was made",
    "next_actions": ["Action if continuing"],
    "stop_reason": "Reason if stopping"
}}

Respond ONLY with valid JSON. 
"""
        return prompt