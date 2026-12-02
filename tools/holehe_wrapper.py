import json
import time
import re
from typing import Dict, List, Any
from pathlib import Path

from . base_tool import BaseTool

class HoleheWrapper(BaseTool):
    """
    Wrapper for Holehe - Email verification across services. 
    
    Query Format:
        {
            'email': str,              # Required
            'only_used':  bool,         # Optional (default: True)
            'timeout': int             # Optional (default: 10)
        }
    """
    
    def __init__(self):
        super().__init__(container_name="osint_holehe", timeout=60)
    
    def validate_input(self, query: Dict[str, Any]) -> bool:
        """Validate that query has email"""
        if 'email' not in query: 
            self.logger.error("Missing required field: 'email'")
            return False
        
        if not isinstance(query['email'], str):
            self.logger. error("Email must be a string")
            return False
        
        email = query['email']. strip()
        if len(email) == 0:
            self.logger.error("Email cannot be empty")
            return False
        
        # Basic email format validation
        if '@' not in email or '.' not in email. split('@')[1]:
            self.logger.error(f"Invalid email format: {email}")
            return False
        
        return True
    
    def build_command(self, query: Dict[str, Any]) -> str:
        """Build Holehe command"""
        email = query['email']. strip()
        timeout = query.get('timeout', 10)
        only_used = query.get('only_used', True)
        
        # Build command
        command = f"holehe {email} --timeout {timeout}"
        
        if only_used:
            command += " --only-used"
        
        return command
    
    def parse_output(self, raw_output: str, query: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Parse Holehe colored text output. 
        
        Format examples:
        [+] Email used on site1
        [-] Email not used on site2
        [x] Error checking site3
        """
        results = []
        
        try:
            lines = raw_output.strip().split('\n')
            
            # Patterns for different statuses
            used_pattern = re.compile(r'\[\+\]\s+Email\s+used.*?:\s+(.+)', re.IGNORECASE)
            not_used_pattern = re.compile(r'\[-\]\s+Email\s+not\s+used.*?:\s+(.+)', re.IGNORECASE)
            error_pattern = re.compile(r'\[x\]\s+(.+)', re.IGNORECASE)
            
            # Alternative simpler pattern (Holehe sometimes just lists site names)
            simple_pattern = re.compile(r'\[\+\]\s+(.+)')
            
            for line in lines:
                line = line.strip()
                
                # Skip empty lines and headers
                if not line or line. startswith('holehe') or line.startswith('---'):
                    continue
                
                # Check for "used" status
                match = used_pattern.search(line)
                if match:
                    site = match.group(1).strip()
                    results.append({
                        'site': site,
                        'email': query['email'],
                        'exists': True,
                        'status': 'used',
                        'raw_line': line
                    })
                    continue
                
                # Simpler pattern
                match = simple_pattern.search(line)
                if match: 
                    site = match.group(1).strip()
                    results.append({
                        'site': site,
                        'email': query['email'],
                        'exists': True,
                        'status': 'used',
                        'raw_line':  line
                    })
                    continue
                
                # Check for "not used" status
                match = not_used_pattern.search(line)
                if match: 
                    site = match.group(1).strip()
                    results.append({
                        'site': site,
                        'email': query['email'],
                        'exists': False,
                        'status': 'not_used',
                        'raw_line': line
                    })
                    continue
                
                # Check for errors
                match = error_pattern. search(line)
                if match:
                    site = match. group(1).strip()
                    results.append({
                        'site': site,
                        'email': query['email'],
                        'exists': None,
                        'status': 'error',
                        'raw_line': line
                    })
            
            self.logger.info(f"Parsed {len(results)} results from Holehe")
            
        except Exception as e:
            self.logger.error(f"Error parsing Holehe output: {e}", exc_info=True)
        
        return results
    
    def calculate_confidence(self, results: List[Dict[str, Any]], query: Dict[str, Any]) -> float:
        """
        Calculate confidence based on number of services where email is found.
        """
        if not results:
            return 0.0
        
        used_count = sum(1 for r in results if r.get('exists') is True)
        
        if used_count == 0:
            return 0.1  # Low confidence even if we checked
        
        # Confidence scales with number of services
        if used_count == 1:
            return 0.4
        elif used_count == 2:
            return 0.6
        elif used_count <= 4:
            return 0.8
        else:
            return 0.95
    
    def _build_metadata(self, results: List[Dict], query: Dict) -> Dict[str, Any]:
        """Build metadata for Holehe results"""
        used = [r for r in results if r.get('exists') is True]
        not_used = [r for r in results if r.get('exists') is False]
        errors = [r for r in results if r.get('exists') is None]
        
        return {
            'total_sites_checked': len(results),
            'sites_with_account': len(used),
            'sites_without_account': len(not_used),
            'sites_with_errors': len(errors),
            'email_domain':  query['email'].split('@')[1] if '@' in query['email'] else '',
            'sites_found': [r['site'] for r in used]
        }