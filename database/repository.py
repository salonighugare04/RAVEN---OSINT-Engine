"""
Repository Layer - Database CRUD operations
"""
import uuid
import logging
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import desc
import hashlib

from .models import Investigation, Profile, Claim, Report, User, OTPCode

logger = logging.getLogger(__name__)


class InvestigationRepository:
    """Investigation database operations"""
    
    @staticmethod
    def create(
        db: Session,
        username: str,
        email: str = None,
        phone: str = None,
        name: str = None,
        search_mode: str = "fast",
        user_id: str = None,
        is_batch: bool = False,
        batch_id: str = None
    ) -> Investigation:
        """Create new investigation"""
        investigation = Investigation(
            id=f"inv_{uuid.uuid4().hex[:12]}",
            user_id=user_id,
            username=username,
            email=email,
            phone=phone,
            name=name,
            search_mode=search_mode,
            is_batch=is_batch,
            batch_id=batch_id,
            status="pending"
        )
        db.add(investigation)
        db.commit()
        db.refresh(investigation)
        logger.info(f"Created investigation: {investigation.id}")
        return investigation
    
    @staticmethod
    def update_results(
        db: Session,
        investigation_id: str,
        total_platforms: int,
        noise_removed: int,
        duplicates_removed: int,
        final_count: int,
        original_conf: float,
        adjusted_conf: float,
        execution_time: float,
        json_path: str = None,
        pdf_path: str = None,
        report_paths: list = None
    ) -> Investigation:
        """Update investigation with results"""
        investigation = db.query(Investigation).filter(
            Investigation.id == investigation_id
        ).first()
        
        if investigation:
            investigation.total_platforms_found = total_platforms
            investigation.noise_removed = noise_removed
            investigation.duplicates_removed = duplicates_removed
            investigation.final_verified_count = final_count
            investigation.original_confidence = original_conf
            investigation.adjusted_confidence = adjusted_conf
            investigation.execution_time = execution_time
            investigation.json_report_path = json_path
            investigation.pdf_report_path = pdf_path
            investigation.completed_at = datetime.utcnow()
            investigation.status = "completed"
            db.commit()
            db.refresh(investigation)
            logger.info(f"Updated investigation: {investigation_id}")
        
        return investigation
    
    @staticmethod
    def get_by_id(db: Session, investigation_id: str) -> Investigation:
        """Get investigation by ID"""
        return db.query(Investigation).filter(
            Investigation.id == investigation_id
        ).first()
    
    @staticmethod
    def get_by_username(db: Session, username: str, limit: int = 10) -> list:
        """Get investigations by username"""
        return db.query(Investigation).filter(
            Investigation.username == username
        ).order_by(desc(Investigation.created_at)).limit(limit).all()
    
    @staticmethod
    def get_recent(db: Session, limit: int = 20) -> list:
        """Get recent investigations"""
        return db.query(Investigation).order_by(
            desc(Investigation.created_at)
        ).limit(limit).all()


class UserRepository:
    """User authentication repository"""
    
    @staticmethod
    def create(
        db: Session,
        username: str,
        email: str,
        password: str,
        full_name: str = None
    ) -> User:
        """Create new user account"""
        # Check if user exists
        existing = db.query(User).filter(User.username == username).first()
        if existing:
            logger.warning(f"User {username} already exists")
            return None
        
        # Hash password
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        
        user = User(
            id=f"user_{uuid.uuid4().hex[:12]}",
            username=username,
            email=email,
            password_hash=password_hash,
            full_name=full_name,
            is_active=True
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        logger.info(f"User created: {username}")
        return user
    
    @staticmethod
    def get_by_username(db: Session, username: str) -> User:
        """Get user by username"""
        return db.query(User).filter(User.username == username).first()
    
    @staticmethod
    def get_by_email(db: Session, email: str) -> User:
        """Get user by email"""
        return db.query(User).filter(User.email == email).first()
    
    @staticmethod
    def get_by_id(db: Session, user_id: str) -> User:
        """Get user by ID"""
        return db.query(User).filter(User.id == user_id).first()
    
    @staticmethod
    def verify_password(user: User, password: str) -> bool:
        """Verify password matches hash"""
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        return user.password_hash == password_hash
    
    @staticmethod
    def update_last_login(db: Session, user_id: str):
        """Update user's last login timestamp"""
        user = db.query(User).filter(User.id == user_id).first()
        if user:
            user.last_login = datetime.utcnow()
            db.commit()
            logger.info(f"Updated last login for {user.username}")
    
    @staticmethod
    def update_api_key(db: Session, user_id: str, api_key: str):
        """Update user's API key"""
        user = db.query(User).filter(User.id == user_id).first()
        if user:
            user.api_key = api_key
            db.commit()
            logger.info(f"Updated API key for {user.username}")
    
    @staticmethod
    def get_user_investigations(db: Session, user_id: str, limit: int = 50) -> list:
        """Get all investigations for a user"""
        return db.query(Investigation).filter(
            Investigation.user_id == user_id
        ).order_by(desc(Investigation.created_at)).limit(limit).all()


class ProfileRepository:
    """Profile database operations"""
    
    @staticmethod
    def create_batch(db: Session, investigation_id: str, profiles: list) -> list:
        """Create multiple profiles"""
        db_profiles = []
        
        for p in profiles:
            db_profile = Profile(
                id=f"prof_{uuid.uuid4().hex[:12]}",
                investigation_id=investigation_id,
                platform=p.get('platform'),
                username=p.get('username'),
                url=p.get('url'),
                full_name=p.get('full_name'),
                bio=p.get('bio'),
                location=p.get('location'),
                email=p.get('email'),
                avatar_url=p.get('avatar_url'),
                confidence=p.get('confidence', 0.0),
                enriched=p.get('enriched', False),
                enrichment_method=p.get('enrichment_method'),
                tier=p.get('tier', 'needs_review'),
                found_by_tools=p.get('tool', ''),
                raw_data=p
            )
            db_profiles.append(db_profile)
        
        db.add_all(db_profiles)
        db.commit()
        logger.info(f"Created {len(db_profiles)} profiles")
        return db_profiles
    
    @staticmethod
    def get_by_investigation(db: Session, investigation_id: str) -> list:
        """Get all profiles for investigation"""
        return db.query(Profile).filter(
            Profile.investigation_id == investigation_id
        ).all()
    
    @staticmethod
    def get_by_tier(db: Session, investigation_id: str, tier: str) -> list:
        """Get profiles by tier (strong_match, possible_match, needs_review)"""
        return db.query(Profile).filter(
            Profile.investigation_id == investigation_id,
            Profile.tier == tier
        ).all()


class ClaimRepository:
    """Claim database operations"""
    
    @staticmethod
    def create_batch(db: Session, investigation_id: str, claims: list) -> list:
        """Create multiple claims"""
        db_claims = []
        
        for c in claims:
            db_claim = Claim(
                id=f"claim_{uuid.uuid4().hex[:12]}",
                investigation_id=investigation_id,
                claim_text=c.get('claim'),
                claim_type=c.get('type', 'other'),
                confidence=c.get('confidence', 'MEDIUM'),
                evidence_count=c.get('evidence_count', 0),
                proof_platforms=c.get('proof_platforms', []),
                proof_urls=c.get('urls', []),
                source="llm"
            )
            db_claims.append(db_claim)
        
        db.add_all(db_claims)
        db.commit()
        logger.info(f"Created {len(db_claims)} claims")
        return db_claims
    
    @staticmethod
    def get_by_investigation(db: Session, investigation_id: str) -> list:
        """Get claims for investigation"""
        return db.query(Claim).filter(
            Claim.investigation_id == investigation_id
        ).all()


class ReportRepository:
    """Report database operations"""
    
    @staticmethod
    def create(
        db: Session,
        investigation_id: str,
        executive_summary: str,
        findings_summary: str = None,
        json_path: str = None,
        pdf_path: str = None,
        text_path: str = None,
        visualization_path: str = None,
        watermark: str = None
    ) -> Report:
        """Create report record"""
        report = Report(
            id=f"rep_{uuid.uuid4().hex[:12]}",
            investigation_id=investigation_id,
            executive_summary=executive_summary,
            findings_summary=findings_summary,
            json_path=json_path,
            pdf_path=pdf_path,
            text_path=text_path,
            visualization_path=visualization_path,
            watermark=watermark,
            ai_model_used="llama3.1:8b"
        )
        db.add(report)
        db.commit()
        db.refresh(report)
        logger.info(f"Created report: {report.id}")
        return report
    
    @staticmethod
    def get_by_investigation(db: Session, investigation_id: str) -> Report:
        """Get report for investigation"""
        return db.query(Report).filter(
            Report.investigation_id == investigation_id
        ).first()