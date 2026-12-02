"""
SpiderFoot Wrapper - Smart OSINT Automation
Tier-based module selection for identity investigation
"""

import json
import time
import re
from typing import Dict, List, Any, Optional
from pathlib import Path
from datetime import datetime

from . base_tool import BaseTool


class SpiderFootWrapper(BaseTool):
    """
    SpiderFoot wrapper with intelligent module selection
    
    Query Format:
        {
            'target': str, # Username, email, domain
            'target_type': str, # 'username', 'email', 'domain'
            'tier': int, # 1 (identity), 2 (contact), 3 (deep)
            'modules': List[str] # Optional: override auto-selection
        }
    """
    
    # MODULE TIERS (your smart categorization!)
    TIER_1_MODULES = [
        'sfp_github',
        'sfp_twitter', 
        'sfp_instagram',
        'sfp_linkedin',
        'sfp_reddit',
        'sfp_social'
    ]
    
    TIER_2_MODULES = [
        'sfp_email',
        'sfp_hunter',
        'sfp_gravatar',
        'sfp_pastebin',
        'sfp_googlesearch',
        'sfp_digitalocean_space'
    ]
    
    TIER_3_MODULES = [
        'sfp_dns',
        'sfp_whois',
        'sfp_portscan_tcp',
        'sfp_ssl_analyzer'
    ]
    
    def __init__(self, output_dir: str = "./data/outputs"):
        super().__init__(container_name="osint_spiderfoot", timeout=300)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def validate_input(self, query: Dict[str, Any]) -> bool:
        """Validate input query"""
        if 'target' not in query: 
            self.logger.error("Missing required field: 'target'")
            return False
        
        if not isinstance(query['target'], str) or not query['target'].strip():
            self.logger.error("Target must be a non-empty string")
            return False
        
        # Validate tier
        tier = query.get('tier', 1)
        if tier not in [1, 2, 3]:
            self. logger.error(f"Invalid tier: {tier}. Must be 1, 2, or 3")
            return False
        
        return True
    
    def build_command(self, query: Dict[str, Any]) -> str:
        """
        Build SpiderFoot CLI command with smart module selection
        
        Examples:
            Tier 1 (identity): sfp_github, sfp_twitter
            Tier 2 (contact): + sfp_email, sfp_hunter
            Tier 3 (deep): + sfp_dns, sfp_whois
        """
        target = query['target']. strip()
        tier = query.get('tier', 1)
        target_type = query.get('target_type', 'username')
        
        # Select modules based on tier
        modules = self._select_modules(tier, query.get('modules'))
        
        # Map target type to SpiderFoot event types
        event_types = self._get_event_types(target_type)
        
        # Build command
        # Use -u passive for safety (no active scanning)
        # Use -o json for structured output
        # Use -f to filter to requested types only
        
        cmd = [
            'python3 /app/sf.py',
            f'-s "{target}"',
            '-u passive', # Passive scanning only
            '-o json', # JSON output
            '-f', # Filter to requested types
        ]
        
        # Add modules
        if modules:
            modules_str = ','.join(modules)
            cmd.append(f'-m {modules_str}')
        
        # Add event types
        if event_types:
            types_str = ','.join(event_types)
            cmd.append(f'-t {types_str}')
        
        return ' '.join(cmd)
    
    def _select_modules(self, tier: int, custom_modules: Optional[List[str]] = None) -> List[str]:
        """
        Select modules based on tier
        
        Tier 1: Identity confirmation (safe, fast)
        Tier 2: + Contact & trail expansion
        Tier 3: + Deep forensic (rare, slow)
        """
        if custom_modules: 
            return custom_modules
        
        modules = []
        
        # Tier 1: Always include
        if tier >= 1:
            modules.extend(self.TIER_1_MODULES)
        
        # Tier 2: Add contact/trail
        if tier >= 2:
            modules.extend(self. TIER_2_MODULES)
        
        # Tier 3: Add deep/forensic (RARE!)
        if tier >= 3:
            modules.extend(self. TIER_3_MODULES)
        
        self.logger.info(f"Selected {len(modules)} modules for tier {tier}")
        return modules
    
    def _get_event_types(self, target_type: str) -> List[str]:
        """
        Map our target type to SpiderFoot event types
        
        SpiderFoot event types:
        - USERNAME
        - EMAILADDR
        - DOMAIN_NAME
        - HUMAN_NAME
        - etc.
        """
        type_map = {
            'username': ['USERNAME', 'SOCIAL_MEDIA', 'ACCOUNT_EXTERNAL_OWNED'],
            'email': ['EMAILADDR', 'EMAILADDR_GENERIC'],
            'domain': ['DOMAIN_NAME', 'INTERNET_NAME'],
            'name': ['HUMAN_NAME'],
        }
        
        return type_map.get(target_type, ['USERNAME'])
    
    def parse_output(self, raw_output: str, query: Dict[str, Any]) -> List[Dict[str, Any]]: 
        """
        Parse SpiderFoot JSON output
        
        SpiderFoot JSON format:
        [
          ["event_type", "data", "module", "source", "timestamp"],
          ["USERNAME", "sushiljadhav04", "sfp_github", ".. .", "... "],
          ... 
        ]
        """
        results = []
        target = query['target']
        
        if not raw_output or len(raw_output) < 10:
            self.logger.warning("Empty or short output from SpiderFoot")
            return results
        
        try: 
            # SpiderFoot outputs JSON as array of arrays
            data = json.loads(raw_output)
            
            if not isinstance(data, list):
                self.logger.warning("SpiderFoot output is not a list")
                return results
            
            self.logger.info(f"Parsing {len(data)} SpiderFoot events")
            
            # Parse each event
            for event in data:
                if not isinstance(event, list) or len(event) < 5:
                    continue
                
                event_type, event_data, module, source, timestamp = event[:5]
                
                # Convert to our format
                result = {
                    'event_type': event_type,
                    'data': event_data,
                    'module': module,
                    'source': source,
                    'timestamp': timestamp,
                    'target': target,
                    'confidence': self._calculate_event_confidence(event_type, module)
                }
                
                # Extract structured data based on event type
                if event_type == 'SOCIAL_MEDIA':
                    result['platform'] = self._extract_platform(event_data)
                    result['url'] = event_data
                elif event_type == 'EMAILADDR':
                    result['email'] = event_data
                elif event_type == 'HUMAN_NAME':
                    result['name'] = event_data
                
                results.append(result)
            
            self.logger.info(f" Parsed {len(results)} results from SpiderFoot")
            return results
        
        except json.JSONDecodeError as e:
            self.logger. error(f"JSON parse error: {e}")
            # Try fallback parsing
            return self._fallback_parse(raw_output, target)
        except Exception as e: 
            self.logger.error(f"Error parsing SpiderFoot output: {e}")
            return results
    
    def _fallback_parse(self, raw_output: str, target: str) -> List[Dict[str, Any]]:
        """Fallback: extract URLs and mentions from text"""
        results = []
        
        # Extract URLs
        url_pattern = r'https?://[^\s<>"{}|\\^`\[\]]+'
        urls = re.findall(url_pattern, raw_output)
        
        for url in set(urls):
            results.append({
                'event_type': 'URL_FOUND',
                'data': url,
                'url': url,
                'target': target,
                'confidence': 0.5,
                'extraction_method': 'fallback'
            })
        
        return results
    
    def _extract_platform(self, url: str) -> str:
        """Extract platform name from URL"""
        if not url:
            return "Unknown"
        
        match = re.search(r'https? ://(?:www\.)?([^/]+)', url)
        if match:
            domain = match.group(1).split('. ')[0]
            return domain. capitalize()
        
        return "Unknown"
    
    def _calculate_event_confidence(self, event_type: str, module: str) -> float:
        """Calculate confidence based on event type and module"""
        # Higher confidence for specific event types
        high_confidence_types = ['SOCIAL_MEDIA', 'EMAILADDR', 'USERNAME']
        
        if event_type in high_confidence_types: 
            return 0.8
        else:
            return 0.6
    
    def calculate_confidence(self, results: List[Dict[str, Any]], query: Dict[str, Any]) -> float:
        """Calculate overall confidence"""
        if not results:
            return 0.0
        
        # Average event confidences
        confidences = [r. get('confidence', 0.5) for r in results]
        avg = sum(confidences) / len(confidences)
        
        # Boost for high result count
        if len(results) > 10:
            avg = min(avg + 0.1, 1.0)
        
        return round(avg, 2)
    
    def _build_metadata(self, results: List[Dict], query: Dict) -> Dict[str, Any]:
        """Build metadata summary"""
        # Count event types
        event_types = {}
        for r in results:
            et = r.get('event_type', 'Unknown')
            event_types[et] = event_types.get(et, 0) + 1
        
        return {
            'total_events': len(results),
            'target': query['target'],
            'tier': query.get('tier', 1),
            'event_types': event_types,
            'modules_used': list(set(r.get('module', 'unknown') for r in results))
        }