import json
import time
import re
from typing import Dict, List, Any
from pathlib import Path

from .base_tool import BaseTool

class SherlockWrapper(BaseTool):
    """
    Wrapper for Sherlock - Username search across 300+ platforms. 
    
    Query Format:
        {
            'username': str, # Required
            'timeout': int, # Optional (default: 30)
            'sites': List[str] # Optional (default: all)
        }
    """
    
    def __init__(self, output_dir: str = "./data/outputs"):
        super().__init__(container_name="osint_sherlock", timeout=120) # Increased timeout
        self. output_dir = Path(output_dir)
        self.output_dir. mkdir(parents=True, exist_ok=True)
    
    def validate_input(self, query: Dict[str, Any]) -> bool:
        """Validate that query has required fields"""
        if 'username' not in query: 
            self.logger.error("Missing required field: 'username'")
            return False
        
        if not isinstance(query['username'], str):
            self.logger.error("Username must be a string")
            return False
        
        if len(query['username']. strip()) == 0:
            self.logger.error("Username cannot be empty")
            return False
        
        if 'timeout' in query and not isinstance(query['timeout'], int):
            self.logger.error("Timeout must be an integer")
            return False
        
        return True
    
    def build_command(self, query: Dict[str, Any]) -> str:
        """Build Sherlock command"""
        username = query['username'].strip()
        timeout = query. get('timeout', 30)
        
        # Store filename for later retrieval (Sherlock creates username.txt)
        self._current_output_file = f"{username}.txt"
        
        # Build command - Sherlock writes . txt files to folderoutput
        command = f"sherlock {username} --folderoutput /app/outputs --timeout {timeout} --print-found"
        
        # Add site filtering if specified
        if 'sites' in query and query['sites']: 
            sites_list = ' '.join([f"--site {site}" for site in query['sites']])
            command += f" {sites_list}"
        
        return command
    
    def parse_output(self, raw_output: str, query: Dict[str, Any]) -> List[Dict[str, Any]]: 
        """
        Parse Sherlock output.
        
        Strategy:
        1. Try parsing stdout first (fastest, most reliable)
        2. If that fails, try reading from host file
        3. If that fails, try reading from container file
        """
        username = query['username'].strip()
        
        # METHOD 1: Parse stdout directly
        results = self._parse_stdout(raw_output, username)
        if results:
            self.logger.info(f" Parsed {len(results)} results from stdout")
            return results
        
        # METHOD 2: Read from host file (volume mapped)
        self.logger.warning("No results from stdout, trying host file...")
        results = self._parse_host_file(username)
        if results:
            self.logger.info(f" Parsed {len(results)} results from host file")
            return results
        
        # METHOD 3: Read from container file
        self.logger.warning("No results from host file, trying container file...")
        results = self._parse_container_file(username)
        if results:
            self.logger.info(f" Parsed {len(results)} results from container file")
            return results
        
        self.logger.error(" All parsing methods failed")
        return []
    
    def _parse_stdout(self, raw_output: str, username: str) -> List[Dict[str, Any]]:
        """Parse Sherlock stdout output"""
        results = []
        
        try: 
            # Sherlock prints: [+] Platform: URL
            found_pattern = re.compile(r'\[\+\]\s+([^:]+):\s+(https?://[^\s]+)')
            
            for line in raw_output. split('\n'):
                line = line.strip()
                match = found_pattern.match(line)
                
                if match:
                    platform = match.group(1).strip()
                    url = match. group(2).strip()
                    
                    results.append({
                        'platform': platform,
                        'username': username,
                        'found': True,
                        'url': url,
                        'http_status': 200,
                        'response_time': 0.0,
                        'exists': 'yes'
                    })
        
        except Exception as e: 
            self.logger.error(f"Error parsing stdout: {e}", exc_info=True)
        
        return results
    
    def _parse_host_file(self, username: str) -> List[Dict[str, Any]]: 
        """Parse Sherlock output file on host (volume mapped)"""
        results = []
        
        try: 
            host_file = self.output_dir / f"{username}.txt"
            
            # Wait for file to appear
            for i in range(10): # Try 10 times (20 seconds)
                if host_file.exists():
                    self.logger.info(f"File found after {i+1} attempts")
                    break
                time.sleep(2)
            
            if not host_file.exists():
                self.logger.warning(f"Host file not found: {host_file}")
                return []
            
            # Read and parse file
            with open(host_file, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            
            results = self._parse_file_content(content, username)
        
        except Exception as e: 
            self.logger.error(f"Error reading host file: {e}", exc_info=True)
        
        return results
    
    def _parse_container_file(self, username: str) -> List[Dict[str, Any]]:
        """Read and parse file from inside container"""
        results = []
        
        try:
            container_file = f"/app/outputs/{username}.txt"
            
            # Use docker exec to cat the file
            cat_command = f"cat {container_file}"
            stdout, stderr, returncode = self.executor.execute(cat_command)
            
            if returncode != 0:
                self.logger. warning(f"Could not read container file: {stderr}")
                return []
            
            results = self._parse_file_content(stdout, username)
        
        except Exception as e:
            self.logger.error(f"Error reading container file: {e}", exc_info=True)
        
        return results
    
    def _parse_file_content(self, content: str, username: str) -> List[Dict[str, Any]]:
        """Parse Sherlock file content"""
        results = []
        
        try: 
            # Format: [+] Platform: URL or [-] Platform: Not Found!
            found_pattern = re.compile(r'\[\+\]\s+([^:]+):\s+(.+)')
            notfound_pattern = re.compile(r'\[-\]\s+([^:]+):\s+')
            
            for line in content. split('\n'):
                line = line.strip()
                
                # Check for found accounts
                match = found_pattern.match(line)
                if match:
                    platform = match.group(1).strip()
                    url = match.group(2).strip()
                    results.append({
                        'platform': platform,
                        'username': username,
                        'found': True,
                        'url': url,
                        'http_status': 200,
                        'response_time': 0.0,
                        'exists': 'yes'
                    })
                    continue
                
                # Check for not found (optional - uncomment if you want negatives)
                # match = notfound_pattern. match(line)
                # if match:
                # platform = match.group(1).strip()
                # results.append({
                # 'platform': platform,
                # 'username': username,
                # 'found': False,
                # 'url': '',
                # 'http_status': 404,
                # 'response_time': 0.0,
                # 'exists': 'no'
                # })
        
        except Exception as e: 
            self.logger.error(f"Error parsing file content: {e}", exc_info=True)
        
        return results
    
    def calculate_confidence(self, results: List[Dict[str, Any]], query: Dict[str, Any]) -> float:
        """Calculate confidence based on found accounts"""
        if not results: 
            return 0.0
        
        found_accounts = [r for r in results if r. get('found', False)]
        found_count = len(found_accounts)
        
        if found_count == 0:
            return 0.0
        
        # Base confidence scaling
        if found_count == 1:
            base_confidence = 0.3
        elif found_count == 2:
            base_confidence = 0.5
        elif found_count <= 5:
            base_confidence = 0.7
        else:
            base_confidence = 0.85
        
        # Boost for high-value platforms
        high_value_platforms = {
            'Instagram', 'Twitter', 'Facebook', 'LinkedIn', 
            'GitHub', 'Reddit', 'YouTube', 'TikTok'
        }
        
        high_value_found = sum(
            1 for r in found_accounts 
            if r.get('platform') in high_value_platforms
        )
        
        confidence_boost = min(high_value_found * 0.05, 0.15)
        
        return min(base_confidence + confidence_boost, 1.0)
    
    def _build_metadata(self, results: List[Dict], query: Dict) -> Dict[str, Any]:
        """Build metadata for Sherlock results"""
        found_results = [r for r in results if r.get('found', False)]
        
        social_media = ['Instagram', 'Twitter', 'Facebook', 'TikTok', 'Snapchat']
        professional = ['LinkedIn', 'GitHub', 'GitLab', 'StackOverflow']
        
        social_found = [r for r in found_results if r.get('platform') in social_media]
        professional_found = [r for r in found_results if r.get('platform') in professional]
        
        return {
            'total_platforms_checked': len(results),
            'accounts_found': len(found_results),
            'accounts_not_found': len(results) - len(found_results),
            'social_media_accounts': len(social_found),
            'professional_accounts': len(professional_found),
            'high_confidence_platforms': [r['platform'] for r in found_results],
            'output_file': str(self.output_dir / self._current_output_file)
        }