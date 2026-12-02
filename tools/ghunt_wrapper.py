import json
import re
from typing import Dict, List, Any
from pathlib import Path

from . base_tool import BaseTool


class GHuntWrapper(BaseTool):
    """
    Wrapper for GHunt - Google account OSINT. 
    
    Requires authentication via cookies. 
    
    Query Format:
        {
            'email': str, # Required (Google/Gmail email)
            'mode': str # Optional: 'email' (default)
        }
    """
    
    def __init__(self, output_dir: str = "./data/outputs"):
        super().__init__(container_name="osint_ghunt", timeout=90)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def validate_input(self, query: Dict[str, Any]) -> bool:
        if 'email' not in query: 
            self.logger.error("Missing required field: 'email'")
            return False
        
        email = query['email'].strip()
        
        if not email or '@' not in email:
            self.logger.error("Invalid email format")
            return False
        
        return True
    
    def build_command(self, query: Dict[str, Any]) -> str:
        """Build GHunt email command"""
        email = query['email']. strip()
        
        # Simple command without stderr redirect
        command = f'ghunt email "{email}"'
        
        return command
    
    def parse_output(self, raw_output: str, query: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Parse GHunt output (text format)"""
        results = []
        
        if not raw_output:
            self.logger.warning("Empty output from GHunt")
            return results
        
        print(f"\n{'='*60}")
        print(f" GHUNT PARSE DEBUG")
        print(f"{'='*60}")
        print(f"Output length: {len(raw_output)}")
        print(f"Output:\n{raw_output}")
        print(f"{'='*60}\n")
        
        # Parse text output (GHunt 2.x format)
        profile = {
            'type': 'google_profile',
            'email': query['email']
        }
        
        # Extract Name (from profile picture line or explicit name line)
        name_match = re.search(r'Name[:\s]+(. +)', raw_output, re.IGNORECASE)
        if name_match:
            profile['name'] = name_match.group(1).strip()
        
        # Extract Email (confirmation)
        email_match = re. search(r'Email[:\s]+([^\s]+@[^\s]+)', raw_output, re.IGNORECASE)
        if email_match: 
            profile['email_confirmed'] = email_match.group(1).strip()
        
        # Extract Gaia ID
        gaia_match = re.search(r'Gaia ID[:\s]+(\d+)', raw_output, re.IGNORECASE)
        if gaia_match:
            profile['gaia_id'] = gaia_match.group(1).strip()
        
        # Extract Profile Photo
        photo_match = re.search(r'(https://lh3\.googleusercontent\.com/[^\s\)]+)', raw_output)
        if photo_match: 
            profile['profile_photo'] = photo_match.group(1)
        
        # Extract Last Edit
        edit_match = re.search(r'Last profile edit[:\s]+([^\n]+)', raw_output, re.IGNORECASE)
        if edit_match:
            profile['last_edit'] = edit_match.group(1).strip()
        
        # Extract Google services mentioned
        services = []
        if 'YouTube' in raw_output:
            services.append('YouTube')
        if 'Google Maps' in raw_output or 'Maps data' in raw_output:
            services.append('Maps')
        if 'Google Photos' in raw_output or 'Photos' in raw_output:
            services.append('Photos')
        if 'Calendar' in raw_output:
            services.append('Calendar')
        if 'Play Games' in raw_output:
            services.append('Play Games')
        if 'Google Chat' in raw_output:
            services.append('Chat')
        if 'Google Plus' in raw_output:
            services.append('Plus')
        
        if services:
            profile['services'] = services
        
        # Check for "not found" (not an error, just no public profile)
        if 'target wasn\'t found' in raw_output. lower() or 'not found' in raw_output.lower():
            profile['found'] = False
            profile['message'] = 'Email exists but no public profile available'
        elif len(profile) > 2: # Has more than type and email
            profile['found'] = True
        else:
            profile['found'] = False
            profile['message'] = 'No public information available'
        
        results.append(profile)
        
        found_status = " FOUND" if profile. get('found') else " NOT FOUND"
        self.logger.info(f"GHunt result for {query['email']}: {found_status}")
        
        return results
    
    def calculate_confidence(self, results: List[Dict[str, Any]], query: Dict[str, Any]) -> float:
        if not results:
            return 0.0
        
        profile = results[0]
        
        # High confidence if we have Gaia ID
        if profile. get('gaia_id'):
            return 0.9
        
        # Medium-high confidence if we have name + services
        if profile.get('name') and profile.get('services'):
            return 0.75
        
        # Medium confidence if we have name OR services
        if profile.get('name') or profile.get('services'):
            return 0.6
        
        # Low confidence if profile exists but minimal info
        if profile.get('found'):
            return 0.4
        
        # Very low but non-zero if "not found" (we know email format is valid)
        return 0.1
    
    def _build_metadata(self, results: List[Dict], query: Dict) -> Dict[str, Any]:
        profile = results[0] if results else {}
        
        return {
            'email_searched': query['email'],
            'profile_found': profile.get('found', False),
            'has_gaia_id': bool(profile.get('gaia_id')),
            'has_name': bool(profile.get('name')),
            'has_photo': bool(profile.get('profile_photo')),
            'services_detected': profile.get('services', []),
            'services_count': len(profile.get('services', []))
        }
    def _is_acceptable_return_code(self, return_code: int, stdout: str, stderr: str) -> bool:
        """GHunt returns code 1 on crashes or not found - check if we got data first"""
        if return_code == 1:
            # If we got profile data before crash, accept it
            if 'Gaia ID' in stdout or 'Email : ' in stdout:
                self.logger.warning("GHunt crashed but extracted profile data successfully")
                return True
            
            # Code 1 with "not found" is also acceptable
            if 'target wasn\'t found' in stderr. lower() or 'not found' in stdout.lower():
                self.logger.info("GHunt: Target not found (valid result)")
                return True
        
        return False