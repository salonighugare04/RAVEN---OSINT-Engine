"""
Executive Summary Prompts - Improved LLM prompts for better insights
"""

class ExecutiveSummaryPrompts:
    """Collection of improved prompts for executive summary generation"""
    
    @staticmethod
    def generate_narrative_prompt(
        target: str,
        strong_matches: list,
        possible_matches: list,
        needs_review: list,
        refined_profile: dict,
        provided_name: str = None
    ) -> str:
        """Generate improved narrative prompt with name context"""
        
        # Extract key info
        real_names = set()
        platforms_list = []
        bios = []
        
        for p in strong_matches:
            if p.get('full_name') and p.get('full_name').lower() != 'unknown':
                real_names.add(p.get('full_name'))
            platforms_list.append(p.get('platform'))
            if p.get('bio'):
                bios.append(p.get('bio'))
        
        # Build investigation context based on provided name
        if provided_name:
            investigation_context = f"""
INVESTIGATION CONTEXT:
This investigation focuses on the identity: {provided_name}

Associated usernames/identifiers analyzed: {target}

The investigation validates whether the provided name matches the discovered online identity."""
        else:
            investigation_context = f"""
INVESTIGATION CONTEXT:
This investigation analyzed the following identifiers:
- Primary search target: {target}
- Search method: {'Batch search' if ',' in target else 'Single username'}
- Total identifiers: {'Multiple' if ',' in target else '1'}"""
        
        return f"""
You are a professional OSINT analyst writing an executive summary for an investigation report.

{investigation_context}

TARGET INFORMATION:
- Search Username: {target}
- Total Profiles Found: {len(strong_matches + possible_matches + needs_review)}
- Strong Matches (High Confidence): {len(strong_matches)}
- Possible Matches (Medium Confidence): {len(possible_matches)}
- Needs Review (Lower Confidence): {len(needs_review)}

VERIFIED IDENTITIES (STRONG MATCHES):
{ExecutiveSummaryPrompts._format_strong_matches(strong_matches)}

POSSIBLE MATCHES (REQUIRE VERIFICATION):
{ExecutiveSummaryPrompts._format_possible_matches(possible_matches)}

PROFILE CHARACTERISTICS:
- Real Names Found: {', '.join(real_names) if real_names else 'Not identified'}
- Primary Platforms: {', '.join(platforms_list[:5]) if platforms_list else 'Unknown'}
- Professional Profile: {'Yes - Developer/Tech' if any('github' in p.lower() or 'kaggle' in p.lower() for p in platforms_list) else 'Not confirmed'}
- Data Quality Metrics:
  * Original profiles scanned: {refined_profile.get('original_count', 0)}
  * Noise removed: {refined_profile.get('noise_removed', 0)}
  * Duplicates removed: {refined_profile.get('duplicates_removed', 0)}
  * Final verified: {refined_profile.get('final_count', 0)}

WRITE AN EXECUTIVE SUMMARY THAT:

1. **INVESTIGATION OVERVIEW** - Start with investigation context
   - If name provided: "This investigation for [NAME] analyzed [usernames]"
   - If batch: "This batch analysis examined [N] identities"
   - Current findings: X strong matches, Y possible matches

2. **IDENTITY CONFIRMATION** - State who was found with specific names from verified platforms
   - Format: "Primary identity confirmed as [NAME] based on [PLATFORM] profiles at [CONFIDENCE]%"
   - Verify if provided name matches discovered identity
   - If name provided: "Name [PROVIDED_NAME] validated/contradicted by profile data"
   
3. **PLATFORM PRESENCE** - List specific verified accounts with URLs and confidence
   - Include: Platform name, confidence level, data enrichment status
   - Example: "GitHub profile (100% confidence, verified) shows X projects"
   
4. **PROFESSIONAL PROFILE** - Describe their professional interests/skills
   - Extract from bios and platform type
   - Example: "Web developer specializing in Python and React"
   
5. **NETWORK ANALYSIS** - Identify connected accounts or patterns
   - Cross-platform consistency
   - Username variations
   
6. **DATA QUALITY STATEMENT** - Explain what was removed and why
   - "Analysis involved removing X noise entries and Y duplicates"
   - "Final confidence: X% after data refinement"

7. **TRUST LEVEL** - Give human-readable confidence interpretation
   - Use: HIGH CONFIDENCE, MEDIUM CONFIDENCE, LOW CONFIDENCE
   - Explain reasoning

DO NOT include a separate "CONFIDENCE ASSESSMENT" section here - that comes in a different section.

IMPORTANT:
- Be specific with platform names, URLs, and confidence percentages
- Cite which platforms confirm each claim
- Distinguish between verified (strong matches) and unverified (needs review)
- Explain confidence adjustments
- Keep professional tone
- Use bullet points for clarity
- Maximum 600 words
- Do NOT repeat the investigation overview in other sections
"""

    @staticmethod
    def _format_strong_matches(matches: list) -> str:
        """Format strong matches for prompt"""
        if not matches:
            return "None found"
        
        text = ""
        for i, p in enumerate(matches, 1):
            text += f"""
{i}. {p.get('platform', 'Unknown')}
   URL: {p.get('url', 'N/A')}
   Username: {p.get('username', 'N/A')}
   Name: {p.get('full_name', 'Not provided')}
   Bio: {p.get('bio', 'N/A')[:100]}
   Confidence: {p.get('confidence', 0):.0%}
   Status: {' Enriched with data' if p.get('enriched') else 'Basic profile'}
"""
        return text

    @staticmethod
    def _format_possible_matches(matches: list) -> str:
        """Format possible matches for prompt"""
        if not matches:
            return "None found"
        
        text = ""
        for i, p in enumerate(matches, 1):
            text += f"""
{i}. {p.get('platform', 'Unknown')} ({p.get('confidence', 0):.0%} confidence)
   URL: {p.get('url', 'N/A')}
   Status: Requires verification
"""
        return text

    @staticmethod
    def generate_claims_extraction_prompt(
        strong_matches: list,
        possible_matches: list,
        needs_review: list
    ) -> str:
        """Generate prompt for extracting key claims with evidence"""
        
        return f"""
Extract key investigative claims from the following profiles and provide evidence for each.

STRONG MATCHES (High Confidence Evidence):
{ExecutiveSummaryPrompts._format_strong_matches(strong_matches)}

POSSIBLE MATCHES (Medium Confidence Evidence):
{ExecutiveSummaryPrompts._format_possible_matches(possible_matches)}

For each claim, provide:
1. The claim statement (specific and verifiable)
2. Confidence level: HIGH / MEDIUM / LOW
3. Number of sources supporting it
4. Which platforms provide evidence

EXTRACT CLAIMS ABOUT:
1. **Identity**: Real name, username variants, identity consistency
2. **Professional Role**: Job type, skills, interests based on profile content
3. **Platform Presence**: Where they're active, account age if available
4. **Online Behavior**: Activity patterns, communities, associations
5. **Geographic Indicators**: Locations mentioned, time zones
6. **Risk Factors**: Suspicious patterns, inconsistencies, red flags

Format each claim as:
- Claim: [statement]
- Confidence: [HIGH/MEDIUM/LOW]
- Evidence: [number] sources
- Platforms: [list of platforms]
- Details: [specific proof]
"""

    @staticmethod
    def generate_confidence_assessment_prompt(
        refined_profile: dict,
        critic_assessment: dict
    ) -> str:
        """Generate prompt for detailed confidence assessment"""
        
        adjusted = refined_profile.get('adjusted_confidence', 0)
        original = refined_profile.get('original_confidence', 0)
        strong = len(refined_profile.get('strong_matches', []))
        possible = len(refined_profile.get('possible_matches', []))
        review = len(refined_profile.get('needs_review', []))
        
        return f"""
Provide a detailed confidence assessment explaining why the investigation confidence is {adjusted:.0%}.

DATA SUMMARY:
- Original confidence before refinement: {original:.0%}
- Adjusted confidence after refinement: {adjusted:.0%}
- Profiles verified (strong matches): {strong}
- Profiles requiring verification: {possible}
- Profiles needing review: {review}
- Noise entries removed: {refined_profile.get('noise_removed', 0)}
- Duplicate profiles merged: {refined_profile.get('duplicates_removed', 0)}

CONFIDENCE JUSTIFICATION SHOULD EXPLAIN:

1. **WHY CONFIDENCE WAS ADJUSTED** - Explain noise removal and deduplication
   - Removed X generic/404 pages
   - Merged Y duplicate accounts
   - Result: More reliable baseline

2. **SUPPORTING FACTORS** - Why confidence is justified
   - X verified platforms with consistent data
   - Y enriched profiles with biographical data
   - Z cross-platform username matches

3. **UNCERTAINTY FACTORS** - Why it's not higher
   - Missing: real name on X platforms
   - Inconsistencies: location mismatch on Y platforms
   - Unverified: Z profiles with lower confidence

4. **DATA QUALITY METRICS**
   - Quality improvement: X% (original vs adjusted)
   - Reliability indicators: presence on X developer platforms
   - Risk factors: Y inconsistencies detected

5. **INTERPRETATION GUIDE**
   - 85%+ = Highly reliable, strong supporting evidence
   - 70-84% = Moderately reliable, good supporting evidence
   - 50-69% = Somewhat reliable, needs verification
   - <50% = Low reliability, significant investigation needed

Keep professional tone, cite specific numbers, explain trade-offs.
"""

    @staticmethod
    def generate_risk_assessment_prompt(
        strong_matches: list,
        possible_matches: list,
        needs_review: list,
        critic_assessment: dict
    ) -> str:
        """Generate prompt for risk assessment"""
        
        return f"""
Analyze potential risks and red flags in this OSINT investigation.

PROFILES ANALYZED:
- Verified profiles: {len(strong_matches)}
- Unverified profiles: {len(possible_matches)}
- Suspicious profiles: {len(needs_review)}

IDENTIFY:
1. **Identity Risks**
   - Multiple accounts with slight name variations (account takeover risk)
   - Username inconsistencies (possible impersonation)
   - Missing real name verification (identity fraud risk)

2. **Activity Risks**
   - Inactivity on verified accounts
   - Unusual platform combinations
   - High engagement on low-value platforms

3. **Data Integrity Risks**
   - Conflicting information across platforms
   - Generic/template bios (automated account risk)
   - Missing enrichment data (account legitimacy concern)

4. **Recommendation Risks**
   - Profiles flagged for review but not verified
   - Inconsistent confidence scores
   - Possible bot activity indicators

OUTPUT FORMAT:
[RISK LEVEL]: [RISK TYPE]
- Description: [specific finding]
- Source: [which platform/profile]
- Recommendation: [what to do]
"""