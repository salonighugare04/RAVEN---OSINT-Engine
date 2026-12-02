"""
SQLAlchemy Models - Database schema for RAVEN OSINT
"""
from datetime import datetime
from sqlalchemy import Column, String, Integer, Float, DateTime, Text, JSON, ForeignKey, Boolean, Index
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
import hashlib

Base = declarative_base()


class Investigation(Base):
    """Investigation/Search record"""
    __tablename__ = "investigations"
    
    id = Column(String(255), primary_key=True)
    user_id = Column(String(255), ForeignKey("users.id"), nullable=True, index=True)
    
    username = Column(String(255), index=True, nullable=False)
    email = Column(String(255), nullable=True, index=True)
    phone = Column(String(20), nullable=True)
    name = Column(String(255), nullable=True)
    search_mode = Column(String(50), default="fast")
    
    is_batch = Column(Boolean, default=False)
    batch_id = Column(String(255), nullable=True, index=True)
    batch_usernames = Column(JSON, nullable=True)
    
    total_platforms_found = Column(Integer, default=0)
    noise_removed = Column(Integer, default=0)
    duplicates_removed = Column(Integer, default=0)
    final_verified_count = Column(Integer, default=0)
    
    original_confidence = Column(Float, default=0.0)
    adjusted_confidence = Column(Float, default=0.0)
    
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    completed_at = Column(DateTime, nullable=True)
    execution_time = Column(Float, default=0.0)
    
    status = Column(String(50), default="pending", index=True)
    error_message = Column(Text, nullable=True)
    
    json_report_path = Column(String(500), nullable=True)
    pdf_report_path = Column(String(500), nullable=True)
    visualization_path = Column(String(500), nullable=True)
    
    raw_data = Column(JSON, nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="investigations")
    profiles = relationship("Profile", back_populates="investigation", cascade="all, delete-orphan")
    claims = relationship("Claim", back_populates="investigation", cascade="all, delete-orphan")
    report = relationship("Report", uselist=False, back_populates="investigation", cascade="all, delete-orphan")
    
    __table_args__ = (
        Index('idx_investigation_username_created', 'username', 'created_at'),
        Index('idx_investigation_batch', 'batch_id', 'is_batch'),
        Index('idx_investigation_user', 'user_id'),
    )
    
    def __repr__(self):
        return f"<Investigation {self.username} - {self.status}>"


class Profile(Base):
    """Discovered profile/account"""
    __tablename__ = "profiles"
    
    id = Column(String(255), primary_key=True)
    investigation_id = Column(String(255), ForeignKey("investigations.id"), nullable=False, index=True)
    
    platform = Column(String(255), index=True, nullable=False)
    username = Column(String(255), index=True, nullable=False)
    url = Column(String(500), nullable=True)
    
    full_name = Column(String(255), nullable=True)
    bio = Column(Text, nullable=True)
    location = Column(String(255), nullable=True)
    email = Column(String(255), nullable=True, index=True)
    avatar_url = Column(String(500), nullable=True)
    
    confidence = Column(Float, default=0.0)
    enriched = Column(Boolean, default=False)
    enrichment_method = Column(String(100), nullable=True)
    
    tier = Column(String(50), index=True, nullable=True)
    
    found_by_tools = Column(String(255), nullable=True)
    found_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    raw_data = Column(JSON, nullable=True)
    
    investigation = relationship("Investigation", back_populates="profiles")
    
    __table_args__ = (
        Index('idx_profile_investigation_tier', 'investigation_id', 'tier'),
        Index('idx_profile_platform_username', 'platform', 'username'),
    )
    
    def __repr__(self):
        return f"<Profile {self.platform}:{self.username}>"


class Claim(Base):
    """Extracted investigative claim"""
    __tablename__ = "claims"
    
    id = Column(String(255), primary_key=True)
    investigation_id = Column(String(255), ForeignKey("investigations.id"), nullable=False, index=True)
    
    claim_text = Column(Text, nullable=False)
    claim_type = Column(String(50), index=True, nullable=False)
    
    confidence = Column(String(50), nullable=True)
    evidence_count = Column(Integer, default=0)
    proof_platforms = Column(JSON, nullable=True)
    proof_urls = Column(JSON, nullable=True)
    
    extracted_at = Column(DateTime, default=datetime.utcnow)
    source = Column(String(100), nullable=True)
    
    investigation = relationship("Investigation", back_populates="claims")
    
    def __repr__(self):
        return f"<Claim {self.claim_type}>"


class Report(Base):
    """Generated report metadata"""
    __tablename__ = "reports"
    
    id = Column(String(255), primary_key=True)
    investigation_id = Column(String(255), ForeignKey("investigations.id"), unique=True, nullable=False)
    
    executive_summary = Column(Text, nullable=True)
    findings_summary = Column(Text, nullable=True)
    
    json_path = Column(String(500), nullable=True)
    pdf_path = Column(String(500), nullable=True)
    text_path = Column(String(500), nullable=True)
    visualization_path = Column(String(500), nullable=True)
    
    generated_at = Column(DateTime, default=datetime.utcnow)
    generation_time = Column(Float, default=0.0)
    
    watermark = Column(String(255), nullable=True)
    ai_model_used = Column(String(100), nullable=True)
    
    investigation = relationship("Investigation", back_populates="report")
    
    def __repr__(self):
        return f"<Report {self.id}>"


class User(Base):
    """User account with MFA support"""
    __tablename__ = "users"
    
    id = Column(String(255), primary_key=True)
    username = Column(String(255), unique=True, index=True, nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=True)
    
    mfa_enabled = Column(Boolean, default=False)
    mfa_secret = Column(String(255), nullable=True)
    backup_codes = Column(JSON, nullable=True)
    
    github_id = Column(String(255), nullable=True, unique=True, index=True)
    google_id = Column(String(255), nullable=True, unique=True, index=True)
    
    api_key = Column(String(255), unique=True, index=True, nullable=True)
    
    is_active = Column(Boolean, default=True)
    is_premium = Column(Boolean, default=False)
    
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    last_login = Column(DateTime, nullable=True)
    
    investigations = relationship("Investigation", back_populates="user", cascade="all, delete-orphan")
    otp_codes = relationship("OTPCode", back_populates="user", cascade="all, delete-orphan")
    
    def set_password(self, password: str):
        """Hash password"""
        self.password_hash = hashlib.sha256(password.encode()).hexdigest()
    
    def verify_password(self, password: str) -> bool:
        """Verify password"""
        return self.password_hash == hashlib.sha256(password.encode()).hexdigest()
    
    def __repr__(self):
        return f"<User {self.username}>"


class OTPCode(Base):
    """One-Time Password codes"""
    __tablename__ = "otp_codes"
    
    id = Column(String(255), primary_key=True)
    user_id = Column(String(255), ForeignKey("users.id"), nullable=False)
    
    code = Column(String(6), index=True, nullable=False)
    is_used = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    expires_at = Column(DateTime, nullable=False)
    
    user = relationship("User", back_populates="otp_codes")
    
    def __repr__(self):
        return f"<OTPCode {self.id}>"