from abc import ABC, abstractmethod
from typing import Dict, List, Any
from datetime import datetime
import time
import logging

from .tool_result import ToolResult
from .docker_executor import DockerExecutor

class BaseTool(ABC):
    """Abstract base class for all OSINT tools"""
    
    def __init__(self, container_name: str, timeout: int = 60):
        self.container_name = container_name
        self.timeout = timeout
        self.executor = DockerExecutor(container_name, timeout)
        self.logger = logging.getLogger(self.__class__.__name__)
    
    @abstractmethod
    def validate_input(self, query: Dict[str, Any]) -> bool:
        """
        Validate that query contains required fields.
        
        Args:
            query: Input parameters for the tool
        
        Returns: 
            True if valid, False otherwise
        """
        pass
    
    @abstractmethod
    def build_command(self, query: Dict[str, Any]) -> str:
        """
        Build the Docker command to execute.
        
        Args:
            query: Validated input parameters
        
        Returns: 
            Command string (without 'docker exec' prefix)
        """
        pass
    
    @abstractmethod
    def parse_output(self, raw_output: str, query: Dict[str, Any]) -> List[Dict[str, Any]]: 
        """
        Parse tool output into structured format.
        
        Args:
            raw_output: Raw text/JSON from tool
            query: Original query (for context)
        
        Returns: 
            List of structured results
        """
        pass
    
    @abstractmethod
    def calculate_confidence(self, results: List[Dict[str, Any]], query: Dict[str, Any]) -> float:
        """
        Calculate confidence score for results.
        
        Args:
            results: Parsed results
            query: Original query
        
        Returns:
            Confidence score (0.0 - 1.0)
        """
        pass
    
    def execute(self, query: Dict[str, Any]) -> ToolResult:
        """
        Main execution method - validates, runs, parses, scores.
        
        Args:
            query: Input parameters for the tool
        
        Returns: 
            ToolResult with structured data
        """
        start_time = time.time()
        tool_name = self.__class__.__name__. replace('Wrapper', '')
        
        # Validate input
        if not self.validate_input(query):
            return self._create_error_result(
                tool_name, query, "Invalid input parameters", start_time
            )
        
        try:
            # Build and execute command
            command = self. build_command(query)
            self.logger.info(f"Executing: {command}")
            
            stdout, stderr, return_code = self.executor.execute(command)

# DEBUG: Always log stderr even if command succeeds
            if stderr:
                self.logger.warning(f"Command stderr: {stderr}")

                        # Handle non-zero return codes with tool-level exceptions
            if return_code != 0:
                if self._is_acceptable_return_code(return_code, stdout, stderr):
                    self.logger.warning(
                        f"Non-zero return code {return_code} accepted for tool {tool_name}"
                    )
                else:
                    self.logger.error(f"Command failed (code {return_code})")
                    self.logger.error(f"Stdout: {stdout}")
                    self.logger.error(f"Stderr: {stderr}")
                    return self._create_error_result(
                        tool_name, query,
                        f"Command failed (code {return_code}): {stderr}",
                        start_time
                    )
                    
            
            # Parse output
            results = self.parse_output(stdout, query)
            
            # Calculate confidence
            confidence = self.calculate_confidence(results, query)
            
            execution_time = time.time() - start_time
            
            return ToolResult(
                tool_name=tool_name,
                query=query,
                results=results,
                confidence_score=confidence,
                execution_time=execution_time,
                timestamp=datetime.now(),
                metadata=self._build_metadata(results, query)
            )
        
        except Exception as e: 
            self.logger.error(f"Execution failed: {e}", exc_info=True)
            return self._create_error_result(
                tool_name, query, str(e), start_time
            )
    
       
    # ADDED: Method to check if return code is acceptable
    def _is_acceptable_return_code(self, return_code: int, stdout: str, stderr: str) -> bool:
        """
        Check if a non-zero return code should be treated as success.
        Override in subclasses for tool-specific behavior.
        
        Args:
            return_code: The exit code from the command
            stdout: Standard output
            stderr: Standard error
            
        Returns:
            True if the return code is acceptable, False otherwise
        """
        return False # Default: only 0 is success
    
    def _create_error_result(self, tool_name: str, query: Dict, error: str, start_time: float) -> ToolResult:
        """Helper to create error results"""
        return ToolResult(
            tool_name=tool_name,
            query=query,
            results=[],
            confidence_score=0.0,
            execution_time=time.time() - start_time,
            timestamp=datetime.now(),
            errors=[error]
        )
    
    def _build_metadata(self, results: List[Dict], query: Dict) -> Dict[str, Any]:
        """Build metadata dictionary - can be overridden by subclasses"""
        return {
            'result_count': len(results),
            'container': self.container_name
        }