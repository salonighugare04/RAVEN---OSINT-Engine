from typing import Dict, Any, List, Optional
import json
import logging
import re

from tools.base_tool import BaseTool
from tools.tool_result import ToolResult


logger = logging.getLogger(__name__)


class PhoneInfoGAWrapper(BaseTool):
    """
    PhoneInfoGA - Phone number OSINT tool
    
    Capabilities:
    - Carrier information
    - Country/Region
    - Line type (mobile/landline)
    - Validation
    """
    
    container_name = "osint_phoneinfoga"
    
    def __init__(self, output_dir: str = "./data/outputs"):
        """Initialize PhoneInfoGA wrapper"""
        super().__init__(output_dir) # CRITICAL: Call parent __init__
    
    def validate_input(self, query: Dict[str, Any]) -> bool:
        """Validate phone number input"""
        phone = query.get("phone")
        
        if not phone: 
            logger.error("No phone number provided")
            return False
        
        if not isinstance(phone, str):
            logger.error("Phone must be a string")
            return False
        
        # Remove spaces and dashes for validation
        clean_phone = phone.replace(" ", "").replace("-", "")
        
        # Must start with + and be at least 10 digits
        if not clean_phone.startswith("+") or len(clean_phone) < 11:
            logger.error(f"Invalid phone format: {phone}. Use international format (+919876543210)")
            return False
        
        # Must contain only digits after +
        if not clean_phone[1:].isdigit():
            logger.error(f"Phone contains invalid characters: {phone}")
            return False
        
        return True
    
    def build_command(self, query: Dict[str, Any]) -> str:
        """Build PhoneInfoGA command"""
        phone = query.get("phone")
        return f'phoneinfoga scan -n "{phone}" --json'
    
    def execute(self, query: Dict[str, Any]) -> ToolResult:
        """Execute PhoneInfoGA scan"""
        phone_number = query.get("phone")
        
        if not self.validate_input(query):
            return ToolResult.error( # Now this will work
                "phoneinfoga",
                query,
                "Invalid phone number format. Use international format: +919876543210"
            )
        
        logger.info(f" PhoneInfoGA scanning: {phone_number}")
        
        # Build and execute command
        cmd = self.build_command(query)
        
        try:
            result = self.docker_exec.execute( # Now docker_exec exists
                self.container_name,
                cmd,
                timeout=query.get("timeout", 30)
            )
            
            if result.return_code == 0:
                results = self. parse_output(result.stdout)
                confidence = self.calculate_confidence(results)
                
                logger.info(f" PhoneInfoGA: {len(results)} results, confidence {confidence:.0%}")
                
                return ToolResult.success( # Now this will work
                    "phoneinfoga",
                    query,
                    results,
                    confidence_score=confidence,
                    raw_output=result.stdout
                )
            else:
                logger.warning(f" PhoneInfoGA failed: {result.stderr}")
                return ToolResult.error("phoneinfoga", query, result. stderr)
        
        except Exception as e:
            logger.error(f" PhoneInfoGA error: {e}", exc_info=True)
            return ToolResult.error("phoneinfoga", query, str(e))
    
    def parse_output(self, stdout: str) -> List[Dict]:
        """Parse PhoneInfoGA JSON output"""
        try:
            # Try to parse as JSON
            data = json.loads(stdout)
            
            if not data:
                return []
            
            # Handle array response
            if isinstance(data, list):
                return [self._parse_single_result(item) for item in data if item. get("valid")]
            
            # Handle single object
            if data.get("valid"):
                return [self._parse_single_result(data)]
            
            return []
        
        except json.JSONDecodeError:
            logger.warning("PhoneInfoGA output is not JSON, trying text parsing")
            return self._parse_text_output(stdout)
    
    def _parse_single_result(self, data: Dict) -> Dict:
        """Parse single phone result"""
        return {
            "phone": data.get("number"),
            "valid": data. get("valid", False),
            "country": data.get("country"),
            "country_code": data.get("country_code"),
            "carrier": data.get("carrier"),
            "location": data.get("location"),
            "line_type": data. get("line_type"),
            "international_format": data.get("international_format"),
            "national_format": data.get("national_format"),
            "timezone": data.get("timezone")
        }
    
    def _parse_text_output(self, stdout: str) -> List[Dict]:
        """Fallback: parse text output"""
        result = {
            "phone": None,
            "valid": False,
            "carrier": None,
            "location": None,
            "line_type": None
        }
        
        # Extract phone number
        phone_match = re.search(r'\+?\d{10,15}', stdout)
        if phone_match:
            result["phone"] = phone_match. group()
        
        # Check if valid
        if "valid" in stdout.lower() and "true" in stdout.lower():
            result["valid"] = True
        
        # Extract carrier
        carrier_match = re.search(r'carrier[:\s]+([^\n]+)', stdout, re.IGNORECASE)
        if carrier_match:
            result["carrier"] = carrier_match.group(1).strip()
        
        # Extract location
        location_match = re.search(r'location[:\s]+([^\n]+)', stdout, re.IGNORECASE)
        if location_match:
            result["location"] = location_match.group(1).strip()
        
        # Extract line type
        if "mobile" in stdout.lower():
            result["line_type"] = "mobile"
        elif "landline" in stdout.lower():
            result["line_type"] = "landline"
        elif "voip" in stdout.lower():
            result["line_type"] = "voip"
        
        if result["valid"]:
            return [result]
        
        return []
    
    def calculate_confidence(self, results: List[Dict]) -> float:
        """Calculate confidence score based on results"""
        if not results:
            return 0.0
        
        result = results[0]
        confidence = 0.9 if result. get("valid") else 0.0
        
        # Boost if we have carrier info
        if result. get("carrier"):
            confidence = min(confidence + 0.05, 1.0)
        
        # Boost if we have location
        if result.get("location"):
            confidence = min(confidence + 0.05, 1.0)
        
        return round(confidence, 2)