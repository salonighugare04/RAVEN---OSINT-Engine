"""
Authentication Routes with OTP, GitHub & Google OAuth
"""
import sys
from pathlib import Path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))
import os
from fastapi import APIRouter, HTTPException, BackgroundTasks, Depends, Header, Query
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, EmailStr
import jwt
import requests
from datetime import datetime, timedelta
import logging
import uuid
import random
from typing import Optional
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from urllib.parse import urlencode

from database.repository import UserRepository
from database.config import SessionLocal
from database.models import OTPCode, User

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["authentication"])

# Config
SECRET_KEY = "your-secret-key-change-in-production"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 1440  # 24 hours
OTP_EXPIRY_MINUTES = 10

SMTP_CONFIG = {
    "SENDER_EMAIL": "raven.osint.engine@gmail.com",
    "SENDER_PASSWORD": "mzku jdmc qiws vwmj",
    "SMTP_SERVER": "smtp.gmail.com",
    "SMTP_PORT": 587
}

# OAuth Configs - UPDATE WITH YOUR CREDENTIALS
GITHUB_CONFIG = {
    "CLIENT_ID": os.getenv("GITHUB_CLIENT_ID"),              
    "CLIENT_SECRET": os.getenv("GITHUB_CLIENT_SECRET"), 
    "REDIRECT_URI": "http://localhost:8000/auth/github/callback"
}

GOOGLE_CONFIG = {
    "CLIENT_ID": os.getenv("GOOGLE_CLIENT_ID"),
    "CLIENT_SECRET": os.getenv("GOOGLE_CLIENT_SECRET"),
    "REDIRECT_URI": "http://localhost:8000/auth/google/callback"
}


# ==================== Schemas ====================

class SignupRequest(BaseModel):
    username: str
    email: EmailStr
    password: str
    full_name: Optional[str] = None


class LoginRequest(BaseModel):
    username: str
    password: str


class OTPVerifyRequest(BaseModel):
    email: EmailStr
    otp_code: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    expires_in: int
    user: dict


class UserResponse(BaseModel):
    user_id: str
    username: str
    email: str
    full_name: Optional[str] = None
    created_at: str


class SignupResponse(BaseModel):
    message: str
    email: str
    otp_sent: bool


# ==================== Helpers ====================

def get_db():
    """Get database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_current_user(authorization: str = Header(None)) -> dict:
    """Extract and validate JWT token"""
    if not authorization:
        raise HTTPException(status_code=401, detail="Not authenticated - missing token")
    
    try:
        token = authorization.replace("Bearer ", "")
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("user_id")
        username = payload.get("username")
        
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid token")
        
        return {"user_id": user_id, "username": username}
    
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")
    except Exception as e:
        logger.error(f"Token validation error: {e}")
        raise HTTPException(status_code=401, detail="Authentication failed")


def generate_otp_code() -> str:
    """Generate random 6-digit OTP"""
    return str(random.randint(100000, 999999))


def send_otp_email(email: str, otp_code: str):
    """Send OTP via email using configured SMTP"""
    try:
        # Create message
        message = MIMEMultipart()
        message["From"] = SMTP_CONFIG["SENDER_EMAIL"]
        message["To"] = email
        message["Subject"] = "RAVEN OSINT - Email Verification Code 🔐"
        
        html_body = f"""
        <html>
            <body style="font-family: Arial; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 20px; margin: 0;">
                <div style="background-color: white; padding: 40px; border-radius: 15px; max-width: 500px; margin: 0 auto; box-shadow: 0 10px 25px rgba(0,0,0,0.2);">
                    
                    <h1 style="color: #667eea; text-align: center; margin-bottom: 10px;">🔍 RAVEN OSINT</h1>
                    <p style="text-align: center; color: #999; margin-bottom: 30px;">Reconnaissance & Verification Engine</p>
                    
                    <hr style="border: none; border-top: 2px solid #f0f0f0; margin: 30px 0;">
                    
                    <h2 style="color: #333; margin-top: 0;">Email Verification</h2>
                    
                    <p style="color: #666; font-size: 16px; line-height: 1.6;">
                        Welcome to RAVEN OSINT! To complete your registration, please enter the verification code below:
                    </p>
                    
                    <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 20px; border-radius: 10px; text-align: center; margin: 30px 0;">
                        <p style="color: white; font-size: 12px; margin: 0 0 10px 0; text-transform: uppercase;">Your verification code</p>
                        <h1 style="color: white; font-size: 48px; letter-spacing: 8px; margin: 0; font-family: 'Courier New', monospace;">{otp_code}</h1>
                    </div>
                    
                    <div style="background-color: #fff3cd; border-left: 4px solid #ffc107; padding: 15px; border-radius: 5px; margin: 20px 0;">
                        <p style="color: #856404; margin: 0; font-size: 14px;">
                            ⏰ This code expires in <strong>10 minutes</strong>
                        </p>
                    </div>
                    
                    <p style="color: #666; font-size: 14px; margin: 25px 0;">
                        Enter this code in the RAVEN OSINT application to verify your email and activate your account.
                    </p>
                    
                    <hr style="border: none; border-top: 2px solid #f0f0f0; margin: 30px 0;">
                    
                    <p style="color: #999; font-size: 12px; text-align: center; margin: 20px 0 0 0;">
                        If you didn't create this account, please ignore this email.
                    </p>
                    
                    <p style="color: #999; font-size: 12px; text-align: center; margin: 5px 0;">
                        © 2026 RAVEN OSINT. All rights reserved.
                    </p>
                </div>
            </body>
        </html>
        """
        
        message.attach(MIMEText(html_body, "html"))
        
        # Send email
        with smtplib.SMTP(SMTP_CONFIG["SMTP_SERVER"], SMTP_CONFIG["SMTP_PORT"]) as server:
            server.starttls()  # TLS encryption
            server.login(SMTP_CONFIG["SENDER_EMAIL"], SMTP_CONFIG["SENDER_PASSWORD"])
            server.send_message(message)
        
        logger.info(f"✅ OTP email sent successfully to {email}")
        return True
    
    except smtplib.SMTPAuthenticationError:
        logger.error(f"❌ SMTP Authentication failed - check email/password")
        return False
    
    except smtplib.SMTPException as e:
        logger.error(f"❌ SMTP error: {e}")
        return False
    
    except Exception as e:
        logger.error(f"❌ Failed to send email to {email}: {e}")
        return False


def create_access_token(user_id: str, username: str):
    """Create JWT token"""
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {
        "user_id": user_id,
        "username": username,
        "exp": expire,
        "iat": datetime.utcnow()
    }
    token = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
    return token


# ==================== EMAIL/OTP Routes ====================

@router.post("/signup", response_model=SignupResponse)
async def signup(
    request: SignupRequest,
    background_tasks: BackgroundTasks,
    db=Depends(get_db)
):
    """
    Sign up new user - sends OTP to email
    
    Example:
    {
      "username": "sushil",
      "email": "sushil@example.com",
      "password": "securepass123",
      "full_name": "Sushil Jadhav"
    }
    """
    
    logger.info(f"📝 Signup: {request.username} ({request.email})")
    
    # Validate
    if len(request.username) < 3:
        raise HTTPException(status_code=400, detail="Username must be 3+ characters")
    
    if len(request.password) < 6:
        raise HTTPException(status_code=400, detail="Password must be 6+ characters")
    
    # Check if exists
    existing_user = UserRepository.get_by_username(db, request.username)
    if existing_user:
        logger.warning(f"User {request.username} already exists")
        raise HTTPException(status_code=400, detail="Username already taken")
    
    existing_email = UserRepository.get_by_email(db, request.email)
    if existing_email:
        logger.warning(f"Email {request.email} already registered")
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Create user (inactive)
    user = UserRepository.create(
        db,
        username=request.username,
        email=request.email,
        password=request.password,
        full_name=request.full_name
    )
    
    if not user:
        raise HTTPException(status_code=400, detail="Failed to create user")
    
    # Generate OTP
    otp_code = generate_otp_code()
    otp_expires = datetime.utcnow() + timedelta(minutes=OTP_EXPIRY_MINUTES)
    
    otp = OTPCode(
        id=f"otp_{uuid.uuid4().hex[:12]}",
        user_id=user.id,
        code=otp_code,
        expires_at=otp_expires,
        is_used=False
    )
    db.add(otp)
    db.commit()
    
    # Send OTP email (async)
    background_tasks.add_task(send_otp_email, user.email, otp_code)
    
    logger.info(f"✅ User created: {user.id}, OTP sent to {user.email}")
    
    return SignupResponse(
        message=f"User created! OTP sent to {user.email}",
        email=user.email,
        otp_sent=True
    )


@router.post("/verify-otp", response_model=TokenResponse)
async def verify_otp(request: OTPVerifyRequest, db=Depends(get_db)):
    """
    Verify OTP and activate account
    
    Example:
    {
      "email": "sushil@example.com",
      "otp_code": "123456"
    }
    """
    
    logger.info(f"🔐 OTP Verification: {request.email}")
    
    # Find user
    user = UserRepository.get_by_email(db, request.email)
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    
    # Find valid OTP
    otp = db.query(OTPCode).filter(
        (OTPCode.user_id == user.id) &
        (OTPCode.code == request.otp_code) &
        (OTPCode.is_used == False) &
        (OTPCode.expires_at > datetime.utcnow())
    ).first()
    
    if not otp:
        raise HTTPException(status_code=401, detail="Invalid or expired OTP")
    
    # Mark OTP as used & activate user
    otp.is_used = True
    user.is_active = True
    db.commit()
    
    # Create token
    access_token = create_access_token(user.id, user.username)
    
    logger.info(f"✅ Email verified: {user.id}")
    
    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user={
            "user_id": user.id,
            "username": user.username,
            "email": user.email,
            "full_name": user.full_name
        }
    )


@router.post("/login", response_model=TokenResponse)
async def login(request: LoginRequest, db=Depends(get_db)):
    """
    Login after OTP verified (account active)
    
    Example:
    {
      "username": "sushil",
      "password": "securepass123"
    }
    """
    
    logger.info(f"🔑 Login: {request.username}")
    
    # Find user
    user = UserRepository.get_by_username(db, request.username)
    if not user:
        logger.warning(f"Login failed: user {request.username} not found")
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # Verify password
    if not UserRepository.verify_password(user, request.password):
        logger.warning(f"Login failed: invalid password for {request.username}")
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # Check if active
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account not verified - check your email for OTP")
    
    # Create token
    access_token = create_access_token(user.id, user.username)
    
    # Update last login
    UserRepository.update_last_login(db, user.id)
    
    logger.info(f"✅ Login successful: {user.username}")
    
    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user={
            "user_id": user.id,
            "username": user.username,
            "email": user.email,
            "full_name": user.full_name
        }
    )


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: dict = Depends(get_current_user),
    db=Depends(get_db)
):
    """Get current user information"""
    
    user = UserRepository.get_by_id(db, current_user["user_id"])
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    return UserResponse(
        user_id=user.id,
        username=user.username,
        email=user.email,
        full_name=user.full_name,
        created_at=user.created_at.isoformat()
    )


@router.post("/logout")
async def logout(current_user: dict = Depends(get_current_user)):
    """Logout (JWT is stateless)"""
    logger.info(f"👋 User logged out: {current_user['username']}")
    return {"message": "Logged out successfully"}


@router.post("/resend-otp")
async def resend_otp(
    email: EmailStr,
    background_tasks: BackgroundTasks,
    db=Depends(get_db)
):
    """Resend OTP if user didn't receive it"""
    
    logger.info(f"🔄 Resend OTP: {email}")
    
    user = UserRepository.get_by_email(db, email)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    if user.is_active:
        raise HTTPException(status_code=400, detail="Account already verified")
    
    # Generate new OTP
    otp_code = generate_otp_code()
    otp_expires = datetime.utcnow() + timedelta(minutes=OTP_EXPIRY_MINUTES)
    
    otp = OTPCode(
        id=f"otp_{uuid.uuid4().hex[:12]}",
        user_id=user.id,
        code=otp_code,
        expires_at=otp_expires,
        is_used=False
    )
    db.add(otp)
    db.commit()
    
    # Send OTP
    background_tasks.add_task(send_otp_email, user.email, otp_code)
    
    logger.info(f"✅ OTP resent to {email}")
    
    return {"message": "OTP resent to your email"}


# ==================== GITHUB OAUTH ====================

@router.get("/github/login")
async def github_login(redirect_url: str = Query(None)):
    """
    Step 1: Redirect user to GitHub OAuth
    
    GET /auth/github/login?redirect_url=http://localhost:5173/dashboard
    """
    
    logger.info(f"🔐 GitHub OAuth: Initiating login")
    
    github_oauth_url = "https://github.com/login/oauth/authorize"
    
    params = {
        "client_id": GITHUB_CONFIG["CLIENT_ID"],
        "redirect_uri": GITHUB_CONFIG["REDIRECT_URI"],
        "scope": "user:email",
        "state": redirect_url or "http://localhost:5173/dashboard",
        "allow_signup": "true"
    }
    
    oauth_url = f"{github_oauth_url}?{urlencode(params)}"
    return RedirectResponse(url=oauth_url)


@router.get("/github/callback")
async def github_callback(code: str = Query(None), state: str = Query(None)):
    """
    Step 2: GitHub redirects back with authorization code
    """
    
    logger.info(f"🔐 GitHub OAuth: Callback received")
    
    if not code:
        logger.error("❌ No authorization code received")
        return RedirectResponse(
            url="http://localhost:5173/login?error=No authorization code"
        )
    
    try:
        # Exchange code for token
        token_response = requests.post(
            "https://github.com/login/oauth/access_token",
            data={
                "client_id": GITHUB_CONFIG["CLIENT_ID"],
                "client_secret": GITHUB_CONFIG["CLIENT_SECRET"],
                "code": code,
                "redirect_uri": GITHUB_CONFIG["REDIRECT_URI"]
            },
            headers={"Accept": "application/json"},
            timeout=10
        )
        
        token_data = token_response.json()
        github_access_token = token_data.get("access_token")
        error = token_data.get("error")
        
        if error or not github_access_token:
            logger.error(f"❌ GitHub token exchange failed: {token_data}")
            return RedirectResponse(
                url=f"http://localhost:5173/login?error=GitHub auth failed"
            )
        
        logger.info("✅ GitHub access token received")
        
        # Get user info
        user_response = requests.get(
            "https://api.github.com/user",
            headers={
                "Authorization": f"token {github_access_token}",
                "Accept": "application/json"
            },
            timeout=10
        )
        
        github_user = user_response.json()
        github_id = str(github_user.get("id"))
        github_login = github_user.get("login")
        github_name = github_user.get("name", github_login)
        github_email = github_user.get("email") or f"{github_login}@github.local"
        
        logger.info(f"👤 GitHub user: {github_login}")
        
        db = SessionLocal()
        
        try:
            user = db.query(User).filter(User.github_id == github_id).first()
            
            if not user:
                logger.info(f"✨ Creating new GitHub user: {github_login}")
                user = User(
                    id=f"user_{uuid.uuid4().hex[:12]}",
                    username=github_login,
                    email=github_email,
                    password_hash="oauth_github",
                    full_name=github_name,
                    github_id=github_id,
                    is_active=True,
                    created_at=datetime.utcnow()
                )
                db.add(user)
                db.commit()
                db.refresh(user)
                logger.info(f"✅ New GitHub user created: {user.id}")
            else:
                logger.info(f"👤 Existing GitHub user login: {user.id}")
                user.last_login = datetime.utcnow()
                db.commit()
            
            # Create JWT token
            jwt_token = create_access_token(user.id, user.username)
            logger.info(f"✅ GitHub OAuth complete: {user.username}")
            
            # ✅ FIXED: Redirect to FRONTEND with token
            redirect_url = state or "http://localhost:5173/dashboard"
            final_url = f"http://localhost:5173/oauth-callback?token={jwt_token}&redirect={redirect_url}"
            
            return RedirectResponse(url=final_url)
        
        finally:
            db.close()
    
    except Exception as e:
        logger.error(f"❌ GitHub OAuth error: {e}", exc_info=True)
        return RedirectResponse(
            url="http://localhost:5173/login?error=Authentication failed"
        )


# ==================== GOOGLE OAUTH ====================

@router.get("/google/login")
async def google_login(redirect_url: str = Query(None)):
    """
    Step 1: Redirect user to Google OAuth
    """
    
    logger.info(f"🔐 Google OAuth: Initiating login")
    
    google_oauth_url = "https://accounts.google.com/o/oauth2/v2/auth"
    
    params = {
        "client_id": GOOGLE_CONFIG["CLIENT_ID"],
        "redirect_uri": GOOGLE_CONFIG["REDIRECT_URI"],
        "response_type": "code",
        "scope": "openid email profile",
        "access_type": "offline",
        "state": redirect_url or "http://localhost:5173/dashboard"
    }
    
    oauth_url = f"{google_oauth_url}?{urlencode(params)}"
    return RedirectResponse(url=oauth_url)


@router.get("/google/callback")
async def google_callback(code: str = Query(None), state: str = Query(None)):
    """
    Step 2: Google redirects back with authorization code
    """
    
    logger.info(f"🔐 Google OAuth: Callback received")
    
    if not code:
        logger.error("❌ No authorization code received")
        return RedirectResponse(
            url="http://localhost:5173/login?error=No authorization code"
        )
    
    try:
        # Exchange code for tokens
        token_response = requests.post(
            "https://oauth2.googleapis.com/token",
            data={
                "client_id": GOOGLE_CONFIG["CLIENT_ID"],
                "client_secret": GOOGLE_CONFIG["CLIENT_SECRET"],
                "code": code,
                "grant_type": "authorization_code",
                "redirect_uri": GOOGLE_CONFIG["REDIRECT_URI"]
            },
            timeout=10
        )
        
        token_data = token_response.json()
        google_access_token = token_data.get("access_token")
        error = token_data.get("error")
        
        if error or not google_access_token:
            logger.error(f"❌ Google token exchange failed: {token_data}")
            return RedirectResponse(
                url=f"http://localhost:5173/login?error=Google auth failed"
            )
        
        logger.info("✅ Google access token received")
        
        # Get user info
        user_response = requests.get(
            "https://www.googleapis.com/oauth2/v2/userinfo",
            headers={"Authorization": f"Bearer {google_access_token}"},
            timeout=10
        )
        
        google_user = user_response.json()
        google_id = str(google_user.get("id"))
        google_email = google_user.get("email")
        google_name = google_user.get("name", google_email.split("@")[0])
        
        logger.info(f"👤 Google user: {google_email}")
        
        db = SessionLocal()
        
        try:
            user = db.query(User).filter(User.google_id == google_id).first()
            
            if not user:
                user = db.query(User).filter(User.email == google_email).first()
                
                if user:
                    logger.info(f"🔗 Linking Google to existing user: {user.id}")
                    user.google_id = google_id
                    db.commit()
                else:
                    logger.info(f"✨ Creating new Google user: {google_email}")
                    
                    username = google_email.split("@")[0]
                    counter = 1
                    original_username = username
                    
                    while db.query(User).filter(User.username == username).first():
                        username = f"{original_username}{counter}"
                        counter += 1
                    
                    user = User(
                        id=f"user_{uuid.uuid4().hex[:12]}",
                        username=username,
                        email=google_email,
                        password_hash="oauth_google",
                        full_name=google_name,
                        google_id=google_id,
                        is_active=True,
                        created_at=datetime.utcnow()
                    )
                    db.add(user)
                    db.commit()
                    db.refresh(user)
                    logger.info(f"✅ New Google user created: {user.id}")
            else:
                logger.info(f"👤 Existing Google user login: {user.id}")
                user.last_login = datetime.utcnow()
                db.commit()
            
            # Create JWT token
            jwt_token = create_access_token(user.id, user.username)
            logger.info(f"✅ Google OAuth complete: {user.username}")
            
            # ✅ FIXED: Redirect to FRONTEND with token
            redirect_url = state or "http://localhost:5173/dashboard"
            final_url = f"http://localhost:5173/oauth-callback?token={jwt_token}&redirect={redirect_url}"
            
            return RedirectResponse(url=final_url)
        
        finally:
            db.close()
    
    except Exception as e:
        logger.error(f"❌ Google OAuth error: {e}", exc_info=True)
        return RedirectResponse(
            url="http://localhost:5173/login?error=Authentication failed"
        )