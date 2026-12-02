#!/usr/bin/env python3
"""
RAVEN - Reconnaissance and Verification Engine for Network Intelligence

Main entry point for programmatic usage. 
For CLI, use raven_cli.py
"""

import logging
from typing import Dict, Any, Optional, List
from datetime import datetime

from orchestrator.state import create_initial_state
from orchestrator. schemas.user_input import UserInput, SearchMode
from orchestrator.graph import compile_raven_graph
from orchestrator.config import get_config, setup_logging


logger = logging.getLogger(__name__)


class RAVEN:
    """
    Main RAVEN class for programmatic usage. 
    
    Example: 
        ```python
        from main import RAVEN
        
        raven = RAVEN()
        result = raven.search(username="nasa", mode="fast")
        print(f"Found {result['profile'].platform_count} platforms")
        ```
    """
    
    def __init__(self):
        """
        Initialize RAVEN. 
        
        Args:
            config_path: Optional path to custom config file
        """
        # Load configuration
        self.config = get_config()
        
        # Setup logging
        setup_logging(self.config.output)
        
        # Compile graph (do this once)
        logger.info(" Initializing RAVEN...")
        self.app = compile_raven_graph()
        logger.info(" RAVEN initialized and ready")
    
    def search(
        self,
        username: Optional[str] = None,
        usernames: Optional[List[str]]=None,
        email: Optional[str] = None,
        phone: Optional[str] = None,
        mode: str = "balanced",
        timeout: int = 120,
        max_parallel: int = 3,
        max_iterations: int = 1,
        report_format: list = None,
        save_raw: bool = False
    ) -> Dict[str, Any]:
        """
        Execute OSINT search.
        
        Args:
            username: Target username
            email: Target email
            phone: Target phone
            mode: Search mode ("fast", "balanced", "deep")
            timeout: Timeout per tool (seconds)
            max_parallel: Max parallel tools
            max_iterations: Max search iterations
            report_format: List of formats ["text", "json", "html"]
            save_raw: Save raw tool outputs
        
        Returns:
            Dict with keys:
                - profile: UnifiedProfile
                - report: FinalReport
                - critic_assessment: CriticAssessment
                - execution_time: float
                - state: Full agent state
        """
        
        if not username and not usernames and not email and not phone:
            raise ValueError("Must provide at least one identifier")
        
        # Parse mode
        mode_map = {
            "fast": SearchMode.FAST,
            "balanced": SearchMode. BALANCED,
            "deep": SearchMode.DEEP
        }
        search_mode = mode_map.get(mode.lower(), SearchMode.BALANCED)
        
        # Default report format
        if report_format is None:
            report_format = ["text", "json"]
        
        # Create user input
        user_input = UserInput(
            username=username,
            usernames=usernames,
            email=email,
            phone=phone,
            mode=search_mode,
            timeout=timeout,
            max_parallel=max_parallel,
            max_iterations=max_iterations,
            report_format=report_format,
            save_raw=save_raw
        )
        
        logger.info(f" Starting OSINT search for: {username or email or phone}")
        logger.info(f" Mode: {mode.upper()}, Timeout: {timeout}s")
        
        # Create initial state
        initial_state = create_initial_state(user_input)
        
        # Execute workflow
        start_time = datetime.now()
        
        try:
            final_state = self.app.invoke(
                initial_state,
                config={
                    "recursion_limit": 100,
                    "configuration": {
                        "max_iterations": max_iterations,
                    }
                })
            
            execution_time = (datetime.now() - start_time).total_seconds()
            
            logger.info(f" Search complete in {execution_time:.1f}s")
            
            # Extract key results
            profile = final_state.get("unified_profile")
            report = final_state.get("final_report")
            critic = final_state.get("critic_assessment")
            
            if profile:
                logger.info(f" Found {profile.platform_count} platforms at {profile.overall_confidence:.0%} confidence")
            
            return {
                "profile": profile,
                "report": report,
                "critic_assessment": critic,
                "execution_time": execution_time,
                "state": final_state
            }
        
        except Exception as e: 
            logger.error(f" Search failed: {e}", exc_info=True)
            raise
    
    def search_async(self, *args, **kwargs):
        """Async version of search (future implementation)"""
        raise NotImplementedError("Async search coming soon")
    
    def get_report(self, report_id: str) -> Optional[str]:
        """
        Load existing report by ID.
        
        Args:
            report_id: Report identifier
        
        Returns:
            Report text or None if not found
        """
        from pathlib import Path
        
        report_path = Path(self.config.output. output_dir) / f"{report_id}.txt"
        
        if report_path.exists():
            with open(report_path, 'r') as f:
                return f.read()
        
        return None
    
    def list_reports(self) -> list:
        """
        List all available reports.
        
        Returns:
            List of report IDs
        """
        from pathlib import Path
        
        output_dir = Path(self.config.output.output_dir)
        
        if not output_dir.exists():
            return []
        
        reports = output_dir.glob("*. txt")
        return [r.stem for r in sorted(reports, reverse=True)]


def main():
    """Simple CLI for testing"""
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python main.py <username> [mode]")
        sys.exit(1)
    
    username = sys.argv[1]
    mode = sys.argv[2] if len(sys.argv) > 2 else "balanced"
    
    # Initialize RAVEN
    raven = RAVEN()
    
    # Execute search
    result = raven. search(username=username, mode=mode)
    
    # Print summary
    profile = result["profile"]
    if profile:
        print(f"\n Found {profile. platform_count} platforms")
        print(f" Confidence: {profile.overall_confidence:.0%}")
        print(f" Time: {result['execution_time']:.1f}s")
        
        if result["report"]:
            print(f"\n Report: {result['report'].report_id}")


if __name__ == "__main__":
    main()