
import jwt
from datetime import datetime, timezone, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.core.config import settings
from app.db.database import get_db
from app.models.users import User
from app.models.refresh_tokens import RefreshTokens
from app.models.password_reset_token import PasswordResetToken

from app.schemas.auth import (
    UserRegister,
    UserResponse,
    UserLogin,
    TokenResponse,
    RefreshRequest,
    ForgotPasswordRequest,
    ResetPasswordRequest
)

from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    get_current_user,
    require_role,
    create_refresh_token,
    generate_reset_otp,
    hash_reset_otp,
    verify_reset_otp
)

from app.services.email_services import send_email
from app.services.rate_limit_service import enforce_ip_rate_limit


router = APIRouter(
    prefix="/authentication",
    tags=["Authentication"]
)


          
@router.post("/register", response_model=UserResponse, status_code=201)
def register(
    request: Request,
    user_data: UserRegister,
    db: Session = Depends(get_db)
):
    enforce_ip_rate_limit(
        request=request,
        action="register",
        limit=5,
        window_seconds=600
    )

    existing_email = db.query(User).filter(
        User.email == user_data.email
    ).first()

    if existing_email:
        raise HTTPException(status_code=409, detail="Email Already Registered!")

    existing_phone = db.query(User).filter(
        User.phone_number == user_data.phone_number
    ).first()

    if existing_phone:
        raise HTTPException(status_code=409, detail="Phone Already Registered!")

    new_user = User(
        name=user_data.name,
        email=user_data.email,
        password_hash=hash_password(user_data.password),
        phone_number=user_data.phone_number,
        role="user"
    )

    db.add(new_user)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Email Already Registered!")

    db.refresh(new_user)

    return new_user


       
@router.post("/login", response_model=TokenResponse)
def login(
    request: Request,
    login_data: UserLogin,
    db: Session = Depends(get_db)
):
    enforce_ip_rate_limit(
        request=request,
        action="login",
        limit=10,
        window_seconds=300
    )

    user = db.query(User).filter(
        User.email == login_data.email
    ).first()

    if not user:
        raise HTTPException(status_code=401, detail="Invalid Email or Password")

    if not verify_password(login_data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid Email or Password")

    if not user.is_active:
        raise HTTPException(status_code=401, detail="Invalid Email or Password")

    access_token = create_access_token(user.id)

    refresh_token, jti, expires_at = create_refresh_token(user.id)

    new_refresh_token = RefreshTokens(
        user_id=user.id,
        jti=jti,
        expires_at=expires_at
    )

    db.add(new_refresh_token)
    db.commit()
    db.refresh(new_refresh_token)

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer"
    }


              
@router.get("/me", response_model=UserResponse)
def get_me(
    current_user: User = Depends(get_current_user)
):
    return current_user


                 
@router.get("/admin/dashboard")
def admin_dashboard(
    current_user: User = Depends(require_role("admin"))
):
    return {
        "message": "Welcome to ChatPilot Admin Dashboard",
        "user_id": current_user.id,
        "role": current_user.role
    }


               
@router.post("/refresh", response_model=TokenResponse)
def refresh_access_token(
    refresh_data: RefreshRequest,
    db: Session = Depends(get_db)
):
    try:
        payload = jwt.decode(
            refresh_data.refresh_token,
            settings.secret_key,
            algorithms=[settings.algorithm]
        )

    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Refresh token expired")

    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid refresh token")

    if payload.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Invalid token type")

    user_id = payload.get("sub")
    jti = payload.get("jti")

    if not user_id or not jti:
        raise HTTPException(status_code=401, detail="Invalid refresh token")

    try:
        user_id = int(user_id)
    except (ValueError, TypeError):
        raise HTTPException(status_code=401, detail="Invalid refresh token")

    stored_token = (
        db.query(RefreshTokens)
        .filter(RefreshTokens.jti == jti)
        .with_for_update()
        .first()
    )

    if stored_token is None or stored_token.is_revoked:
        db.rollback()
        raise HTTPException(status_code=401, detail="Refresh token revoked or not found")

    now = datetime.now(timezone.utc)

    if stored_token.user_id != user_id or stored_token.expires_at <= now:
        db.rollback()
        raise HTTPException(status_code=401, detail="Invalid refresh token")

    user = db.query(User).filter(User.id == user_id).first()

    if user is None or not user.is_active:
        db.rollback()
        raise HTTPException(status_code=401, detail="User not found or inactive")

    access_token = create_access_token(user.id)

    new_refresh_token, new_jti, new_expires_at = create_refresh_token(user.id)

    stored_token.is_revoked = True

    new_token_record = RefreshTokens(
        user_id=user.id,
        jti=new_jti,
        expires_at=new_expires_at
    )

    db.add(new_token_record)

    try:
        db.commit()
    except Exception:
        db.rollback()
        raise

    return {
        "access_token": access_token,
        "refresh_token": new_refresh_token,
        "token_type": "bearer"
    }


        
@router.post("/logout")
def logout(
    refresh_data: RefreshRequest,
    db: Session = Depends(get_db)
):
    try:
        payload = jwt.decode(
            refresh_data.refresh_token,
            settings.secret_key,
            algorithms=[settings.algorithm]
        )

    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Refresh token expired")

    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid refresh token")

    if payload.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Invalid token type")

    user_id = payload.get("sub")
    jti = payload.get("jti")

    if not user_id or not jti:
        raise HTTPException(status_code=401, detail="Invalid refresh token")

    try:
        user_id = int(user_id)
    except (ValueError, TypeError):
        raise HTTPException(status_code=401, detail="Invalid refresh token")

    stored_token = (
        db.query(RefreshTokens)
        .filter(RefreshTokens.jti == jti)
        .with_for_update()
        .first()
    )

    if stored_token is None or stored_token.user_id != user_id:
        db.rollback()
        raise HTTPException(status_code=401, detail="Invalid refresh token")

    if stored_token.is_revoked:
        db.rollback()
        raise HTTPException(status_code=401, detail="Token already revoked")

    stored_token.is_revoked = True

    try:
        db.commit()
    except Exception:
        db.rollback()
        raise

    return {"message": "Logged out successfully"}


                 
@router.post("/forgot-password")
def forget_password(
    request: Request,
    request_data: ForgotPasswordRequest,
    db: Session = Depends(get_db)
):
    enforce_ip_rate_limit(
        request=request,
        action="forgot_password",
        limit=3,
        window_seconds=600
    )

    user = db.query(User).filter(
        User.email == request_data.email
    ).first()

    message = "If the email is registered, an OTP has been sent."

    if not user:
        return {"message": message}

    otp = generate_reset_otp()

    expires_at = datetime.now(timezone.utc) + timedelta(minutes=10)

    db.query(PasswordResetToken).filter(
        PasswordResetToken.user_id == user.id,
        PasswordResetToken.used_at.is_(None)
    ).delete(synchronize_session=False)

    reset_token = PasswordResetToken(
        user_id=user.id,
        token_hash=hash_reset_otp(otp),
        expires_at=expires_at,
        attempts=0
    )

    db.add(reset_token)

    try:
        db.flush()

        send_email(
            user.email,
            "ChatPilot Password Reset OTP",
            f"""
            <h2>ChatPilot Password Reset</h2>
            <h1>{otp}</h1>
            <p>This OTP expires in 10 minutes.</p>
            <p>Do not share this OTP with anyone.</p>
            """
        )

        db.commit()

    except Exception as e:
        db.rollback()
        print("FORGOT PASSWORD ERROR:", repr(e))

        raise HTTPException(
            status_code=503,
            detail="Unable to send OTP. Please try again."
        )

    return {"message": message}


                
@router.post("/reset-password")
def reset_password(
    request: Request,
    data: ResetPasswordRequest,
    db: Session = Depends(get_db)
):
    enforce_ip_rate_limit(
        request=request,
        action="reset_password",
        limit=5,
        window_seconds=600
    )

    user = db.query(User).filter(
        User.email == data.email
    ).first()

    if not user:
        raise HTTPException(status_code=400, detail="Invalid OTP")

    reset_record = db.query(PasswordResetToken).filter(
        PasswordResetToken.user_id == user.id,
        PasswordResetToken.used_at.is_(None)
    ).first()

    if not reset_record:
        raise HTTPException(status_code=400, detail="Invalid OTP")

    now = datetime.now(timezone.utc)

    if reset_record.expires_at <= now:
        raise HTTPException(status_code=400, detail="OTP expired")

    if reset_record.attempts >= 5:
        raise HTTPException(status_code=400, detail="Too many attempts")

    if not verify_reset_otp(data.otp, reset_record.token_hash):
        reset_record.attempts += 1

        if reset_record.attempts >= 5:
            reset_record.used_at = now

        db.commit()

        raise HTTPException(status_code=400, detail="Wrong OTP")

    user.password_hash = hash_password(data.new_password)

    reset_record.used_at = now

    tokens = db.query(RefreshTokens).filter(
        RefreshTokens.user_id == user.id,
        RefreshTokens.is_revoked.is_(False)
    ).all()

    for token in tokens:
        token.is_revoked = True

    db.commit()

    return {"message": "Password reset successfully"}
