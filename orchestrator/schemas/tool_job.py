from typing import Dict, Any, Optional
from pydantic import BaseModel, Field
from enum import Enum


class ToolName(str, Enum):
    """Available OSINT tools"""
    SHERLOCK = "sherlock"
    HOLEHE = "holehe"
    MAIGRET = "maigret"
    GHUNT = "ghunt"
    SOCIAL_ANALYZER = "social_analyzer"
    THEHARVESTER = "theharvester" # Future


class JobStatus(str, Enum):
    """Tool execution status"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    TIMEOUT = "timeout"
    SKIPPED = "skipped"


class ToolJob(BaseModel):
    """
    Specification for executing a single tool. 
    
    Created by Supervisor, executed by Scatter node.
    """
    
    # Job identification
    job_id: str = Field(..., description="Unique job identifier")
    tool_name: ToolName = Field(..., description="Which tool to run")
    
    # Tool parameters (passed to wrapper's execute() method)
    query: Dict[str, Any] = Field(..., description="Tool-specific parameters")
    
    # Execution settings
    timeout: int = Field(120, description="Max execution time (seconds)")
    priority: int = Field(5, ge=1, le=10, description="Execution priority (1=lowest, 10=highest)")
    
    # Status tracking
    status: JobStatus = Field(JobStatus.PENDING, description="Current status")
    retry_count: int = Field(0, ge=0, description="Number of retries attempted")
    max_retries: int = Field(0, ge=0, description="Maximum retry attempts")
    
    # Metadata
    reason: Optional[str] = Field(None, description="Why this tool was selected")
    dependencies: list[str] = Field(default_factory=list, description="Job IDs that must complete first")
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return self.model_dump()
    
    @classmethod
    def create_sherlock_job(cls, username: str, websites: Optional[list] = None, timeout: int = 120, **kwargs) -> "ToolJob":
        """Factory method for Sherlock jobs"""
        query = {"username": username}
        if websites:
            query["websites"] = websites
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            
        return cls(
            job_id=f"sherlock_{username}_{id(username)}",
            tool_name=ToolName. SHERLOCK,
            query=query,
            timeout=timeout, # Use parameter
            reason="Username search across social media platforms",
            **kwargs
        )
    
    @classmethod
    def create_holehe_job(cls, email: str, timeout: int = 120, **kwargs) -> "ToolJob":
        """Factory method for Holehe jobs"""
        return cls(
            job_id=f"holehe_{email}_{id(email)}",
            tool_name=ToolName. HOLEHE,
            query={"email": email},
            timeout=timeout, # Use parameter
            reason="Email registration check on major sites",
            **kwargs
        )
    
    @classmethod
    def create_maigret_job(cls, username: str, timeout: int = 180, **kwargs) -> "ToolJob":
        """Factory method for Maigret jobs"""
        return cls(
            job_id=f"maigret_{username}_{id(username)}",
            tool_name=ToolName. MAIGRET,
            query={"username": username},
            timeout=timeout, # Use parameter (default 180 for Maigret)
            reason="Comprehensive username search with metadata extraction",
            **kwargs
        )
    
    @classmethod
    def create_ghunt_job(cls, email: str, timeout: int = 120, **kwargs) -> "ToolJob":
        """Factory method for GHunt jobs"""
        return cls(
            job_id=f"ghunt_{email}_{id(email)}",
            tool_name=ToolName.GHUNT,
            query={"email": email},
            timeout=timeout, # Use parameter
            reason="Google account OSINT (profile, Gaia ID, services)",
            **kwargs
        )
    
    @classmethod
    def create_social_analyzer_job(cls, username: str, timeout: int = 300, **kwargs) -> "ToolJob":
        """Factory method for Social Analyzer jobs"""
        return cls(
            job_id=f"social_analyzer_{username}_{id(username)}",
            tool_name=ToolName.SOCIAL_ANALYZER,
            query={"username": username, "mode": "fast"},
            timeout=timeout, # Use parameter (default 300 for Social Analyzer)
            reason="Deep social media analysis (slow but comprehensive)",
            priority=kwargs.get("priority", 3), # Lower priority
            **{k: v for k, v in kwargs.items() if k != "priority"} # Avoid duplicate
        )