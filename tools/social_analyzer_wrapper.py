"""
Social Analyzer Wrapper - Production Ready
Fast, accurate, with smart filtering
"""

import re
import json
import time
from typing import Dict, List, Any, Optional
from pathlib import Path

from . base_tool import BaseTool

ANSI_PATTERN = re.compile(r"\x1B[@-_][0-? ]*[ -/]*[@-~]")


class SocialAnalyzerWrapper(BaseTool):
    """
    Production Social Analyzer wrapper
    
    Features:
    - Fast mode (4-20s with --top 100)
    - Smart URL filtering (no false positives)
    - JSON + fallback parsing
    - Rich metadata extraction
    """

    def __init__(self, output_dir: str = "./data/outputs"):
        super().__init__(container_name="osint_social_analyzer", timeout=300)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def validate_input(self, query: Dict[str, Any]) -> bool:
        """Validate input"""
        if 'username' not in query: 
            self.logger.error("Missing required field: 'username'")
            return False

        if not isinstance(query['username'], str) or not query['username'].strip():
            self.logger.error("Username must be a non-empty string")
            return False

        valid_modes = ['fast', 'slow', 'special']
        if 'mode' in query and query['mode'] not in valid_modes:
            self. logger.error(f"Invalid mode. Must be one of: {valid_modes}")
            return False

        return True

    def build_command(self, query: Dict[str, Any]) -> str:
        """Build optimized command"""
        username = query['username'].strip()
        
        cmd = f'node app.js --username "{username}"'
        cmd += ' --output json'
        cmd += ' --metadata'
        cmd += f' --mode {query.get("mode", "fast")}'
        cmd += f' --top {query. get("top", 100)}' # Only once! 
        
        if query.get('extract', True):
            cmd += ' --extract'
        
        cmd += f' --filter {query.get("filter", "good")}'
        cmd += f' --profiles {query. get("profiles", "detected")}'
        
        # Smart website defaults
        websites = query.get('websites', 'github linkedin twitter facebook instagram youtube reddit tiktok medium')
        if websites:
            if isinstance(websites, list):
                websites = ' '.join(websites)
            cmd += f' --websites "{websites}"'
        
        return cmd

    def parse_output(self, raw_output: str, query: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Parse with JSON first, fallback second"""
        username = query['username']

        if not raw_output or len(raw_output) < 50:
            self.logger.warning(f"Output too short ({len(raw_output)} bytes)")
            return []

        # Try JSON
        json_results = self._parse_json_output(raw_output, username)
        if json_results:
            self.logger.info(f" JSON parsing successful")
            return json_results

        # Fallback
        self.logger.info("Using fallback URL extraction")
        return self._fallback_parsing(raw_output, username)

    def _parse_json_output(self, raw_output: str, username: str) -> List[Dict[str, Any]]:
        """Parse JSON with better extraction"""
        try:
            # METHOD 1: Find JSON by looking for opening brace
            json_start = raw_output.find('{\n "detected"')
            if json_start == -1:
                # FALLBACK: Use rfind for last {
                json_start = raw_output.rfind('{')
            
            if json_start == -1:
                self.logger.debug("No JSON found")
                return []
            
            json_str = raw_output[json_start:]
            
            # METHOD 2: Clean any trailing garbage
            # Find the LAST } which should be the JSON end
            json_end = json_str.rfind('}')
            if json_end != -1:
                json_str = json_str[:json_end + 1]
            
            self.logger.debug(f"Attempting to parse {len(json_str)} chars")
            
            data = json.loads(json_str)
            
            if not isinstance(data, dict) or 'detected' not in data:
                self.logger.debug("Invalid JSON structure")
                return []
            
            detected = data['detected']
            self.logger.info(f" Found {len(detected)} profiles in JSON")
            
            # Parse each profile
            results = []
            for item in detected:
                profile = self._parse_detected_item(item, username)
                if profile:
                    results.append(profile)
            
            return results
        
        except json.JSONDecodeError as e:
            self. logger.warning(f"JSON decode failed: {e}")
            # Show context
            if json_str:
                error_pos = getattr(e, 'pos', 0)
                context_start = max(0, error_pos - 50)
                context_end = min(len(json_str), error_pos + 50)
                self.logger.debug(f"Error context: {json_str[context_start:context_end]}")
            return []
        except Exception as e:
            self.logger.error(f"Parse error: {e}")
            return []

    def _parse_detected_item(self, item: Dict, username: str) -> Optional[Dict[str, Any]]:
        """Parse with FULL metadata extraction"""
        try: 
            url = item.get("link", "")
            
            # Filter false positives
            if self._is_false_positive(url, username):
                return None
            
            profile = {
                "platform": self._extract_platform(url),
                "username": username,
                "url": url,
                "found": item.get("status") == "good",
                "confidence": self._calculate_confidence(item),
                "tool": "SocialAnalyzer",
                "found_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
            }
            
            # Basic fields from Social Analyzer
            for field in ["title", "country", "language", "rank", "rate", "status", "found"]:
                if item.get(field):
                    profile[field] = item[field]
            
            # EXTRACT FROM METADATA ARRAY
            metadata = item.get("metadata", [])
            if metadata and isinstance(metadata, list):
                extracted_meta = self._extract_metadata_fields(metadata)
                profile.update(extracted_meta)
            
            # EXTRACT FROM TEXT FIELD
            text = item.get("text", "")
            if text:
                extracted_text = self._extract_from_text(text)
                profile.update(extracted_text)
            
            return profile
        
        except Exception as e:
            self.logger.debug(f"Error parsing item: {e}")
            return None

    def _extract_from_text(self, text: str) -> Dict[str, Any]:
        """Extract from text - FINAL VERSION"""
        data = {}
        
        if not text or len(text) < 50:
            return data
        
        # LOCATION (Working! )
        location_patterns = [
            r'(Maharashtra|Karnataka|Tamil Nadu|Kerala|Gujarat|[A-Z][a-z]+)\s*,\s*India',
            r'\*\s*([A-Z][a-z]+(? :\s+[A-Z][a-z]+)?)\s*,\s*India',
            r'([A-Z][a-z]+)\s*,\s*India\s',
        ]
        
        for pattern in location_patterns:
            try:
                match = re.search(pattern, text)
                if match:
                    state = match.group(1).strip()
                    data["location"] = f"{state}, India"
                    data["country"] = "India"
                    data["state"] = state
                    break
            except:
                continue
        
        # LINKEDIN - FIXED REGEX
        try:
            # Pattern: "LinkedIn in/username" where username ends before uppercase/special
            match = re.search(r'LinkedIn\s+in/([\w-]+?)(?=[A-Z\s*])', text)
            if match:
                username = match.group(1).strip('-') # Remove trailing dash
                if username:
                    data["linkedin_id"] = username
                    data["linkedin_url"] = f"https://www.linkedin.com/in/{username}"
        except Exception as e:
            self.logger. debug(f"LinkedIn error: {e}")
        
        # EMAIL
        try:
            match = re.search(r'\b[a-zA-Z0-9. _%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b', text)
            if match:
                data["email"] = match.group(0)
        except:
            pass
        # EMAIL
        try:
            email_match = re.search(r'\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b', text)
            if email_match:
                data["email"] = email_match. group(0)
        except:
            pass
        
        # TWITTER
        try:
            twitter_match = re.search(r'@([A-Za-z0-9_]{4,15})', text)
            if twitter_match:
                handle = twitter_match.group(1)
                if handle.lower() not in ['github', 'twitter', 'gitlab']: 
                    data["twitter_handle"] = handle
                    data["twitter_url"] = f"https://twitter.com/{handle}"
        except:
            pass
        
        return data


    def _extract_metadata_fields(self, metadata: List[Dict]) -> Dict[str, Any]: 
        """Extract from metadata with better avatar handling"""
        extracted = {}
        
        field_map = {
            "description": "bio",
            "og: description": "bio",
            "twitter:description": "bio",
            "og:title": "profile_title",
            "twitter:title": "profile_title",
            "og:image": "avatar_url",
            "twitter: image": "avatar_url",
            "octolytics-dimension-user_id": "github_user_id",
            "octolytics-dimension-user_login": "github_username",
            "og:url": "canonical_url",
        }
        
        for item in metadata:
            if not isinstance(item, dict):
                continue
            
            key = item.get("name") or item.get("property")
            value = item.get("content")
            
            if not key or not value:
                continue
            
            if key in field_map:
                field_name = field_map[key]
                if field_name not in extracted:
                    # Clean avatar URLs
                    if field_name == "avatar_url": 
                        # Ensure complete URL with query params
                        if '?' in value and not value.endswith('?'):
                            extracted[field_name] = value
                        elif value.endswith('?'):
                            # Missing size param, add it
                            extracted[field_name] = value + "s=400"
                        else: 
                            extracted[field_name] = value
                    else:
                        extracted[field_name] = value
        
        return extracted
    
    def _is_false_positive(self, url: str, username: str) -> bool:
        """Check if URL is a false positive"""
        if not url:
            return True
        
        url_lower = url.lower()
        
        # GitHub internal APIs
        if 'github.com' in url_lower and any(x in url_lower for x in [
            '/_private/', '/collect', '/stats', '/errors', '/browser/'
        ]):
            return True
        
        # Avatar URLs
        if 'avatars.' in url_lower:
            return True
        
        # API endpoints
        if '/api/' in url_lower and username. lower() not in url_lower:
            return True
        
        return False

    def _fallback_parsing(self, raw_output: str, username: str) -> List[Dict[str, Any]]:
        """Fallback with smart filtering"""
        results = []
        text = ANSI_PATTERN. sub("", raw_output)
        
        urls = re.findall(r'https?://[^\s<>"{}|\\^`\[\]]+', text)
        urls = list(set(urls))
        
        for url in urls:
            # Skip static resources
            if any(x in url.lower() for x in ['.js', '.css', '. png', '.jpg', 'api. ', 'cdn.', 'collector.']):
                continue
            
            # Skip false positives
            if self._is_false_positive(url, username):
                continue
            
            # Must contain username
            if username.lower() in url.lower():
                results.append({
                    "platform": self._extract_platform(url),
                    "username": username,
                    "url": url,
                    "found": True,
                    "confidence": 0.7,
                    "tool": "SocialAnalyzer",
                })
        
        return results


    def _extract_platform(self, url: str) -> str:
        """Extract platform name"""
        if not url: 
            return "Unknown"
        match = re.search(r"https?://(?:www\.)?([^/]+)", url)
        if match:
            return match.group(1).split(". ")[0].capitalize()
        return "Unknown"

    def _calculate_confidence(self, item: Dict) -> float:
        """Calculate confidence"""
        score = 0.5
        if item.get("status") == "good":
            score += 0.4
        if item.get("text") or item.get("metadata"):
            score += 0.1
        return min(score, 1.0)

    def calculate_confidence(self, results: List[Dict[str, Any]], query: Dict[str, Any]) -> float:
        """Overall confidence"""
        found = len([r for r in results if r. get("found")])
        if found == 0:
            return 0.0
        elif found <= 2:
            return 0.6
        elif found <= 5:
            return 0.8
        else:
            return 0.9

    def _build_metadata(self, results: List[Dict], query: Dict) -> Dict[str, Any]: 
        """Build metadata"""
        return {
            "total_profiles_detected": len(results),
            "platforms_found": list(set([r.get("platform") for r in results])),
            "mode": query.get("mode", "fast"),
        }