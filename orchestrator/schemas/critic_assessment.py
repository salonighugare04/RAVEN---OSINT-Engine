from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
from enum import Enum
from datetime import datetime


class ValidationStatus(str, Enum):
    """Result of critic validation"""
    ACCEPTED = "accepted"       # High confidence, consistent evidence
    REVIEW = "review"           # Medium confidence, some inconsistencies
    REJECTED = "rejected"       # Low confidence, conflicting evidence
    INSUFFICIENT = "insufficient"  # Not enough data to validate


class ConflictType(str, Enum):
    """Types of evidence conflicts"""
    AGE_MISMATCH = "age_mismatch"
    LOCATION_MISMATCH = "location_mismatch"
    NAME_MISMATCH = "name_mismatch"
    BIO_CONTRADICTION = "bio_contradiction"
    DUPLICATE_PROFILE = "duplicate_profile"
    LOW_QUALITY_SOURCE = "low_quality_source"


class EvidenceConflict(BaseModel):
    """A detected inconsistency in the evidence"""
    conflict_type: ConflictType
    description: str = Field(..., description="Human-readable explanation")
    affected_platforms: List[str] = Field(default_factory=list)
    severity: float = Field(... , ge=0.0, le=1.0, description="0=minor, 1=critical")
    
    # Evidence details
    evidence_a: Dict[str, Any] = Field(default_factory=dict, description="First conflicting piece")
    evidence_b: Dict[str, Any] = Field(default_factory=dict, description="Second conflicting piece")


class PlatformAssessment(BaseModel):
    """Critic's assessment of a single platform profile"""
    platform: str
    url: str
    original_confidence: float = Field(... , ge=0.0, le=1.0)
    adjusted_confidence: float = Field(..., ge=0.0, le=1.0)
    
    status: ValidationStatus
    reasoning: str = Field(... , description="Why this confidence level")
    
    # Supporting/contradicting evidence
    supporting_signals: List[str] = Field(default_factory=list)
    contradicting_signals: List[str] = Field(default_factory=list)


class CriticAssessment(BaseModel):
    """
    Complete validation result from the Critic node.
    
    Takes a UnifiedProfile, cross-validates, returns adjusted confidences.
    """
    
    # Overall validation
    overall_status: ValidationStatus = Field(... , description="Final verdict")
    original_confidence: float = Field(..., ge=0.0, le=1.0)
    adjusted_confidence: float = Field(..., ge=0.0, le=1.0)
    confidence_delta: float = Field(0.0, description="Change in confidence (+ or -)")
    
    # Per-platform assessments
    platform_assessments:  List[PlatformAssessment] = Field(default_factory=list)
    
    # Detected conflicts
    conflicts: List[EvidenceConflict] = Field(default_factory=list)
    conflict_count: int = Field(0, ge=0)
    
    # Cross-validation signals
    cross_validation_signals: Dict[str, Any] = Field(
        default_factory=dict,
        description="e.g., {'name_consistency': 0.9, 'location_consistency': 0.4}"
    )
    
    # Reasoning
    summary: str = Field(..., description="Human-readable summary of validation")
    recommendations: List[str] = Field(
        default_factory=list,
        description="Actions to take, e.g., 'Verify GitHub profile manually'"
    )
    
    # Metadata
    validated_at: datetime = Field(default_factory=datetime.now)
    validation_duration: float = Field(0.0, description="Time taken (seconds)")
    
    def add_conflict(self, conflict: EvidenceConflict):
        """Add a detected conflict"""
        self. conflicts.append(conflict)
        self.conflict_count = len(self.conflicts)
    
    def get_accepted_platforms(self) -> List[PlatformAssessment]:
        """Get platforms that passed validation"""
        return [p for p in self.platform_assessments if p.status == ValidationStatus.ACCEPTED]
    
    def get_rejected_platforms(self) -> List[PlatformAssessment]: 
        """Get platforms that failed validation"""
        return [p for p in self.platform_assessments if p.status == ValidationStatus.REJECTED]
    
    def get_critical_conflicts(self, threshold: float = 0.7) -> List[EvidenceConflict]:
        """Get high-severity conflicts"""
        return [c for c in self.conflicts if c.severity >= threshold]
    
    def to_summary(self) -> Dict[str, Any]:
        """Generate summary for reports"""
        return {
            "validation_result": self.overall_status. value,
            "confidence":  {
                "original": round(self.original_confidence, 2),
                "adjusted": round(self.adjusted_confidence, 2),
                "change": round(self.confidence_delta, 2)
            },
            "platforms": {
                "total": len(self.platform_assessments),
                "accepted": len(self.get_accepted_platforms()),
                "rejected": len(self.get_rejected_platforms())
            },
            "conflicts":  {
                "total": self.conflict_count,
                "critical": len(self.get_critical_conflicts())
            },
            "summary": self.summary,
            "recommendations": self.recommendations
        }