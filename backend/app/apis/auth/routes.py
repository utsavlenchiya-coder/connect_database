"""
Auth Routes
"""
from datetime import datetime, timedelta, timezone
import hashlib
import json
import secrets
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Path, Request, status
from jose import JWTError, jwt
from passlib.context import CryptContext
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.apis.auth.models import AuthUser
from app.apis.auth.schemas import (
    AIKeyRequest,
    AIToken,
    Token,
    UserAuthResponse,
    UserLoginRequest,
    UserProfileResponse,
    UserProfileUpdateRequest,
    UserRegisterRequest,
    UserChatHistoryCreateRequest,
    UserChatHistoryResponse,
    UserSavedConnectionCreateRequest,
    UserSavedConnectionDetailResponse,
    UserSavedConnectionResponse,
    UserRegistrationOtpRequest,
    UserPasswordResetOtpRequest,
    UserOtpDeliveryResponse,
    UserOtpVerificationRequest,
    UserPasswordResetVerificationResponse,
)
from app.apis.auth.models import UserChatHistory, UserEmailOTP, UserSavedConnection
from app.apis.connection.schemas import DatabaseConnectionRequest
from app.auth_database import get_auth_db
from app.auth_database import auth_engine
from app.core import security
from app.core.logger import get_logger
from app.core.rsa_encryption import get_rsa_encryption
from app.core.settings import settings

# Rate Limiting
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)
logger = get_logger(__name__)
pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")

router = APIRouter()


def _ensure_chat_history_table() -> None:
    UserChatHistory.__table__.create(bind=auth_engine, checkfirst=True)


def _ensure_saved_connections_table() -> None:
    UserSavedConnection.__table__.create(bind=auth_engine, checkfirst=True)


def _ensure_email_otp_table() -> None:
    UserEmailOTP.__table__.create(bind=auth_engine, checkfirst=True)


def _hash_password(password: str) -> str:
    return pwd_context.hash(password)


def _verify_password(plain_password: str, password_hash: str) -> bool:
    return pwd_context.verify(plain_password, password_hash)


def _hash_otp_value(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _create_numeric_otp() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def _create_magic_token() -> str:
    return secrets.token_urlsafe(32)


def _get_utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _normalize_datetime(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


def _create_reset_token(email: str, otp_id: str) -> str:
    return security.create_access_token(
        data={"sub": email, "otp_id": otp_id, "purpose": "password_reset"},
        expires_delta=timedelta(minutes=15),
        token_type="password_reset",
        audience="password-reset",
    )


def _serialize_user(user: AuthUser) -> UserProfileResponse:
    return UserProfileResponse(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        theme_preference=user.theme_preference,
        created_at=user.created_at,
        updated_at=user.updated_at,
    )


def _create_user_tokens(user: AuthUser) -> dict[str, str]:
    payload = {
        "sub": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "theme_preference": user.theme_preference,
    }
    access_token = security.create_access_token(
        data=payload,
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
        token_type="user_access",
        audience="user-auth",
    )
    refresh_token = security.create_refresh_token(
        data=payload,
        audience="user-auth",
    )
    return {"access_token": access_token, "refresh_token": refresh_token}


def _serialize_chat_history(entry: UserChatHistory) -> UserChatHistoryResponse:
    return UserChatHistoryResponse(
        id=entry.id,
        question=entry.question,
        generated_sql=entry.generated_sql,
        response_summary=entry.response_summary,
        database_type=entry.database_type,
        status=entry.status,
        created_at=entry.created_at,
    )


def _serialize_saved_connection(entry: UserSavedConnection) -> UserSavedConnectionResponse:
    return UserSavedConnectionResponse(
        id=entry.id,
        name=entry.name,
        database_type=entry.database_type,
        host=entry.host,
        port=entry.port,
        username=entry.username,
        database=entry.database,
        ssl=entry.ssl,
        certificate_path=entry.certificate_path,
        last_used_at=entry.last_used_at,
        created_at=entry.created_at,
        updated_at=entry.updated_at,
    )


def _serialize_saved_connection_detail(entry: UserSavedConnection) -> UserSavedConnectionDetailResponse:
    return UserSavedConnectionDetailResponse(
        **_serialize_saved_connection(entry).model_dump(),
        password=security.decrypt_data(entry.password) if entry.password else "",
    )


def _invalidate_existing_otps(
    db: Session,
    email: str,
    purpose: str,
) -> None:
    existing_entries = (
        db.query(UserEmailOTP)
        .filter(
            UserEmailOTP.email == email,
            UserEmailOTP.purpose == purpose,
            UserEmailOTP.is_used.is_(False),
        )
        .all()
    )
    for entry in existing_entries:
        entry.is_used = True
        db.add(entry)


def _issue_email_otp(
    db: Session,
    *,
    email: str,
    purpose: str,
    user_id: Optional[str] = None,
    pending_payload: Optional[dict] = None,
    ttl_minutes: int = 10,
) -> tuple[UserEmailOTP, str, str]:
    _invalidate_existing_otps(db, email=email, purpose=purpose)
    otp = _create_numeric_otp()
    verify_token = _create_magic_token()
    otp_entry = UserEmailOTP(
        user_id=user_id,
        email=email,
        purpose=purpose,
        otp_hash=_hash_otp_value(otp),
        verify_token_hash=_hash_otp_value(verify_token),
        pending_payload_encrypted=security.encrypt_data(json.dumps(pending_payload)) if pending_payload else None,
        expires_at=_get_utc_now() + timedelta(minutes=ttl_minutes),
    )
    db.add(otp_entry)
    db.commit()
    db.refresh(otp_entry)
    return otp_entry, otp, verify_token


def _resolve_valid_otp(
    db: Session,
    *,
    purpose: str,
    email: Optional[str] = None,
    otp: Optional[str] = None,
    verify_token: Optional[str] = None,
    mark_verified: bool = False,
) -> UserEmailOTP:
    if not otp and not verify_token:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="OTP or verification token is required")

    query = db.query(UserEmailOTP).filter(
        UserEmailOTP.purpose == purpose,
        UserEmailOTP.is_used.is_(False),
    )

    if verify_token:
        query = query.filter(UserEmailOTP.verify_token_hash == _hash_otp_value(verify_token))
    else:
        query = query.filter(
            UserEmailOTP.email == (email or "").lower(),
            UserEmailOTP.otp_hash == _hash_otp_value(otp or ""),
        )

    otp_entry = query.order_by(UserEmailOTP.created_at.desc()).first()
    if not otp_entry:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired verification request")

    if _normalize_datetime(otp_entry.expires_at) < _get_utc_now():
        otp_entry.is_used = True
        db.add(otp_entry)
        db.commit()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Verification code has expired")

    if mark_verified:
        otp_entry.verified_at = _get_utc_now()
        db.add(otp_entry)
        db.commit()
        db.refresh(otp_entry)

    return otp_entry


def get_current_auth_user(
    request: Request,
    db: Session = Depends(get_auth_db),
) -> AuthUser:
    auth_header = request.headers.get("Authorization", "")
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate user session",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if not auth_header.startswith("Bearer "):
        raise credentials_exception

    token = auth_header.replace("Bearer ", "", 1).strip()

    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
            audience="user-auth",
            options={"verify_aud": True},
        )
    except JWTError as exc:
        logger.warning(f"Invalid user token: {exc}")
        raise credentials_exception

    if payload.get("token_type") != "user_access":
        raise credentials_exception

    user_id = payload.get("sub")
    if not user_id:
        raise credentials_exception

    user = db.query(AuthUser).filter(AuthUser.id == user_id, AuthUser.is_active.is_(True)).first()
    if not user:
        raise credentials_exception

    return user


@router.post("/register", response_model=UserAuthResponse)
@limiter.limit("10/minute")
async def register_user(
    request: Request,
    payload: UserRegisterRequest,
    db: Session = Depends(get_auth_db),
):
    existing_user = db.query(AuthUser).filter(AuthUser.email == payload.email.lower()).first()
    if existing_user:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email is already registered")

    user = AuthUser(
        email=payload.email.lower(),
        full_name=payload.full_name.strip(),
        password_hash=_hash_password(payload.password),
        theme_preference=payload.theme_preference,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    tokens = _create_user_tokens(user)
    return {
        **tokens,
        "token_type": "bearer",
        "user": _serialize_user(user),
    }


@router.post("/register/request-otp", response_model=UserOtpDeliveryResponse)
@limiter.limit("5/minute")
async def request_registration_otp(
    request: Request,
    payload: UserRegistrationOtpRequest,
    db: Session = Depends(get_auth_db),
):
    _ensure_email_otp_table()
    existing_user = db.query(AuthUser).filter(AuthUser.email == payload.email.lower()).first()
    if existing_user:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email is already registered")

    otp_entry, otp, verify_token = _issue_email_otp(
        db,
        email=payload.email.lower(),
        purpose="register",
        pending_payload=payload.model_dump(),
    )
    return UserOtpDeliveryResponse(
        email=payload.email.lower(),
        purpose="register",
        expires_at=_normalize_datetime(otp_entry.expires_at),
        otp=otp,
        verify_token=verify_token,
        send_email=True,
    )


@router.post("/register/verify", response_model=UserAuthResponse)
@limiter.limit("10/minute")
async def verify_registration_otp(
    request: Request,
    payload: UserOtpVerificationRequest,
    db: Session = Depends(get_auth_db),
):
    _ensure_email_otp_table()
    otp_entry = _resolve_valid_otp(
        db,
        purpose="register",
        email=payload.email.lower() if payload.email else None,
        otp=payload.otp,
        verify_token=payload.verify_token,
        mark_verified=True,
    )

    if not otp_entry.pending_payload_encrypted:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Missing registration payload")

    registration_payload = UserRegistrationOtpRequest.model_validate_json(
        security.decrypt_data(otp_entry.pending_payload_encrypted)
    )

    existing_user = db.query(AuthUser).filter(AuthUser.email == registration_payload.email.lower()).first()
    if existing_user:
        otp_entry.is_used = True
        db.add(otp_entry)
        db.commit()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email is already registered")

    user = AuthUser(
        email=registration_payload.email.lower(),
        full_name=registration_payload.full_name.strip(),
        password_hash=_hash_password(registration_payload.password),
        theme_preference=registration_payload.theme_preference,
    )
    db.add(user)
    db.flush()
    otp_entry.is_used = True
    otp_entry.user_id = user.id
    db.add(otp_entry)
    db.commit()
    db.refresh(user)

    tokens = _create_user_tokens(user)
    return {
        **tokens,
        "token_type": "bearer",
        "user": _serialize_user(user),
    }


@router.post("/login", response_model=UserAuthResponse)
@limiter.limit("15/minute")
async def login_user(
    request: Request,
    payload: UserLoginRequest,
    db: Session = Depends(get_auth_db),
):
    user = db.query(AuthUser).filter(AuthUser.email == payload.email.lower(), AuthUser.is_active.is_(True)).first()
    if not user or not _verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    tokens = _create_user_tokens(user)
    return {
        **tokens,
        "token_type": "bearer",
        "user": _serialize_user(user),
    }


@router.post("/password-reset/request-otp", response_model=UserOtpDeliveryResponse)
@limiter.limit("5/minute")
async def request_password_reset_otp(
    request: Request,
    payload: UserPasswordResetOtpRequest,
    db: Session = Depends(get_auth_db),
):
    _ensure_email_otp_table()
    user = db.query(AuthUser).filter(AuthUser.email == payload.email.lower(), AuthUser.is_active.is_(True)).first()
    if not user:
        return UserOtpDeliveryResponse(
            email=payload.email.lower(),
            purpose="password_reset",
            expires_at=_get_utc_now() + timedelta(minutes=10),
            verify_token=None,
            send_email=False,
        )

    otp_entry, otp, verify_token = _issue_email_otp(
        db,
        email=user.email,
        purpose="password_reset",
        user_id=user.id,
    )
    return UserOtpDeliveryResponse(
        email=user.email,
        purpose="password_reset",
        expires_at=_normalize_datetime(otp_entry.expires_at),
        otp=otp,
        verify_token=verify_token,
        send_email=True,
    )


@router.post("/password-reset/verify", response_model=UserPasswordResetVerificationResponse)
@limiter.limit("10/minute")
async def verify_password_reset_otp(
    request: Request,
    payload: UserOtpVerificationRequest,
    db: Session = Depends(get_auth_db),
):
    _ensure_email_otp_table()
    otp_entry = _resolve_valid_otp(
        db,
        purpose="password_reset",
        email=payload.email.lower() if payload.email else None,
        otp=payload.otp,
        verify_token=payload.verify_token,
        mark_verified=True,
    )
    reset_token = _create_reset_token(otp_entry.email, otp_entry.id)
    return UserPasswordResetVerificationResponse(
        reset_token=reset_token,
        email=otp_entry.email,
    )


class UserPasswordResetConfirmRequest(BaseModel):
    reset_token: str
    password: str = Field(..., min_length=6, max_length=128)


@router.post("/password-reset/confirm")
@limiter.limit("10/minute")
async def confirm_password_reset(
    request: Request,
    payload: UserPasswordResetConfirmRequest,
    db: Session = Depends(get_auth_db),
):
    _ensure_email_otp_table()
    try:
        token_payload = jwt.decode(
            payload.reset_token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
            audience="password-reset",
            options={"verify_aud": True},
        )
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired reset token")

    if token_payload.get("token_type") != "password_reset":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid password reset token")

    otp_id = token_payload.get("otp_id")
    email = token_payload.get("sub")
    if not otp_id or not email:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid password reset token")

    otp_entry = (
        db.query(UserEmailOTP)
        .filter(
            UserEmailOTP.id == otp_id,
            UserEmailOTP.email == email.lower(),
            UserEmailOTP.purpose == "password_reset",
            UserEmailOTP.is_used.is_(False),
        )
        .first()
    )
    if not otp_entry or not otp_entry.verified_at:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Password reset verification is not complete")

    if _normalize_datetime(otp_entry.expires_at) < _get_utc_now():
        otp_entry.is_used = True
        db.add(otp_entry)
        db.commit()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Password reset request has expired")

    user = db.query(AuthUser).filter(AuthUser.email == email.lower(), AuthUser.is_active.is_(True)).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User account not found")

    user.password_hash = _hash_password(payload.password)
    otp_entry.is_used = True
    db.add(user)
    db.add(otp_entry)
    db.commit()

    return {"message": "Password reset successfully"}


@router.get("/me", response_model=UserProfileResponse)
@limiter.limit("60/minute")
async def get_current_user_profile(
    request: Request,
    current_user: AuthUser = Depends(get_current_auth_user),
):
    return _serialize_user(current_user)


@router.put("/profile", response_model=UserProfileResponse)
@limiter.limit("20/minute")
async def update_user_profile(
    request: Request,
    payload: UserProfileUpdateRequest,
    current_user: AuthUser = Depends(get_current_auth_user),
    db: Session = Depends(get_auth_db),
):
    if payload.email and payload.email.lower() != current_user.email:
        existing_user = db.query(AuthUser).filter(AuthUser.email == payload.email.lower()).first()
        if existing_user:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email is already registered")
        current_user.email = payload.email.lower()

    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()

    if payload.password:
        current_user.password_hash = _hash_password(payload.password)

    if payload.theme_preference:
        current_user.theme_preference = payload.theme_preference

    db.add(current_user)
    db.commit()
    db.refresh(current_user)
    return _serialize_user(current_user)


@router.get("/chat-history", response_model=list[UserChatHistoryResponse])
@limiter.limit("60/minute")
async def get_user_chat_history(
    request: Request,
    current_user: AuthUser = Depends(get_current_auth_user),
    db: Session = Depends(get_auth_db),
):
    _ensure_chat_history_table()
    entries = (
        db.query(UserChatHistory)
        .filter(UserChatHistory.user_id == current_user.id)
        .order_by(UserChatHistory.created_at.desc())
        .limit(50)
        .all()
    )
    return [_serialize_chat_history(entry) for entry in entries]


@router.post("/chat-history", response_model=UserChatHistoryResponse)
@limiter.limit("120/minute")
async def create_user_chat_history(
    request: Request,
    payload: UserChatHistoryCreateRequest,
    current_user: AuthUser = Depends(get_current_auth_user),
    db: Session = Depends(get_auth_db),
):
    _ensure_chat_history_table()
    entry = UserChatHistory(
        user_id=current_user.id,
        question=payload.question.strip(),
        generated_sql=payload.generated_sql,
        response_summary=payload.response_summary,
        database_type=payload.database_type,
        status=payload.status,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return _serialize_chat_history(entry)


@router.delete("/chat-history")
@limiter.limit("20/minute")
async def clear_user_chat_history(
    request: Request,
    current_user: AuthUser = Depends(get_current_auth_user),
    db: Session = Depends(get_auth_db),
):
    _ensure_chat_history_table()
    db.query(UserChatHistory).filter(UserChatHistory.user_id == current_user.id).delete()
    db.commit()
    return {"message": "Chat history cleared"}


@router.delete("/chat-history/{entry_id}")
@limiter.limit("60/minute")
async def delete_user_chat_history_entry(
    request: Request,
    entry_id: str = Path(..., min_length=1),
    current_user: AuthUser = Depends(get_current_auth_user),
    db: Session = Depends(get_auth_db),
):
    _ensure_chat_history_table()
    entry = (
        db.query(UserChatHistory)
        .filter(UserChatHistory.id == entry_id, UserChatHistory.user_id == current_user.id)
        .first()
    )
    if not entry:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat history entry not found")

    db.delete(entry)
    db.commit()
    return {"message": "Chat history entry deleted"}


@router.get("/saved-connections", response_model=list[UserSavedConnectionResponse])
@limiter.limit("60/minute")
async def get_user_saved_connections(
    request: Request,
    current_user: AuthUser = Depends(get_current_auth_user),
    db: Session = Depends(get_auth_db),
):
    _ensure_saved_connections_table()
    entries = (
        db.query(UserSavedConnection)
        .filter(UserSavedConnection.user_id == current_user.id)
        .order_by(UserSavedConnection.last_used_at.desc(), UserSavedConnection.updated_at.desc())
        .all()
    )
    return [_serialize_saved_connection(entry) for entry in entries]


@router.get("/saved-connections/{connection_id}", response_model=UserSavedConnectionDetailResponse)
@limiter.limit("60/minute")
async def get_user_saved_connection(
    request: Request,
    connection_id: str = Path(..., min_length=1),
    current_user: AuthUser = Depends(get_current_auth_user),
    db: Session = Depends(get_auth_db),
):
    _ensure_saved_connections_table()
    entry = (
        db.query(UserSavedConnection)
        .filter(UserSavedConnection.id == connection_id, UserSavedConnection.user_id == current_user.id)
        .first()
    )
    if not entry:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Saved connection not found")
    return _serialize_saved_connection_detail(entry)


@router.post("/saved-connections", response_model=UserSavedConnectionResponse)
@limiter.limit("60/minute")
async def save_user_connection(
    request: Request,
    payload: UserSavedConnectionCreateRequest,
    current_user: AuthUser = Depends(get_current_auth_user),
    db: Session = Depends(get_auth_db),
):
    _ensure_saved_connections_table()
    normalized_database = payload.database.strip() if payload.database else None
    existing_entry = (
        db.query(UserSavedConnection)
        .filter(
            UserSavedConnection.user_id == current_user.id,
            UserSavedConnection.database_type == payload.database_type,
            UserSavedConnection.host == payload.host.strip(),
            UserSavedConnection.port == payload.port,
            UserSavedConnection.username == payload.username.strip(),
            UserSavedConnection.database == normalized_database,
        )
        .first()
    )

    if existing_entry:
        existing_entry.name = payload.name.strip()
        existing_entry.password = security.encrypt_data(payload.password) if payload.password else ""
        existing_entry.ssl = payload.ssl
        existing_entry.certificate_path = payload.certificate_path.strip() if payload.certificate_path else None
        existing_entry.last_used_at = datetime.utcnow()
        db.add(existing_entry)
        db.commit()
        db.refresh(existing_entry)
        return _serialize_saved_connection(existing_entry)

    entry = UserSavedConnection(
        user_id=current_user.id,
        name=payload.name.strip(),
        database_type=payload.database_type.strip(),
        host=payload.host.strip(),
        port=payload.port,
        username=payload.username.strip(),
        password=security.encrypt_data(payload.password) if payload.password else "",
        database=normalized_database,
        ssl=payload.ssl,
        certificate_path=payload.certificate_path.strip() if payload.certificate_path else None,
        last_used_at=datetime.utcnow(),
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return _serialize_saved_connection(entry)


@router.post("/saved-connections/{connection_id}/touch", response_model=UserSavedConnectionResponse)
@limiter.limit("120/minute")
async def touch_user_saved_connection(
    request: Request,
    connection_id: str = Path(..., min_length=1),
    current_user: AuthUser = Depends(get_current_auth_user),
    db: Session = Depends(get_auth_db),
):
    _ensure_saved_connections_table()
    entry = (
        db.query(UserSavedConnection)
        .filter(UserSavedConnection.id == connection_id, UserSavedConnection.user_id == current_user.id)
        .first()
    )
    if not entry:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Saved connection not found")

    entry.last_used_at = datetime.utcnow()
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return _serialize_saved_connection(entry)


@router.delete("/saved-connections/{connection_id}")
@limiter.limit("60/minute")
async def delete_user_saved_connection(
    request: Request,
    connection_id: str = Path(..., min_length=1),
    current_user: AuthUser = Depends(get_current_auth_user),
    db: Session = Depends(get_auth_db),
):
    _ensure_saved_connections_table()
    entry = (
        db.query(UserSavedConnection)
        .filter(UserSavedConnection.id == connection_id, UserSavedConnection.user_id == current_user.id)
        .first()
    )
    if not entry:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Saved connection not found")

    db.delete(entry)
    db.commit()
    return {"message": "Saved connection deleted"}


@router.get("/public-key")
@limiter.limit("30/minute")  # Allow frequent key fetches
async def get_public_key(request: Request):
    """
    Get RSA public key for client-side credential encryption.
    
    Returns the server's RSA public key that clients can use to encrypt
    database credentials before transmission. This provides an additional
    layer of security beyond HTTPS.
    
    Returns:
        dict: Public key information including:
            - public_key: PEM-encoded RSA public key
            - key_id: Unique identifier for this key
            - algorithm: Encryption algorithm (RSA-OAEP-SHA256)
            - key_size: Key size in bits
            - fingerprint: SHA-256 fingerprint of the public key
    
    Example:
        ```javascript
        const response = await fetch('/api/v1/auth/public-key');
        const { public_key, key_id } = await response.json();
        // Use public_key to encrypt credentials client-side
        ```
    """
    rsa = get_rsa_encryption()
    key_info = rsa.get_key_info()
    
    return {
        "public_key": rsa.get_public_key_pem(),
        "key_id": key_info["key_id"],
        "algorithm": key_info["algorithm"],
        "key_size": key_info["key_size"],
        "fingerprint": key_info["fingerprint"]
    }


class EncryptedCredentialsRequest(BaseModel):
    """Request model for RSA-encrypted credentials."""
    encrypted_credentials: str = Field(
        ...,
        description="Base64-encoded RSA-encrypted JSON credentials"
    )
    key_id: Optional[str] = Field(
        None,
        description="ID of the public key used for encryption (for key rotation support)"
    )

@router.post("/token", response_model=Token)
@limiter.limit("10/minute")  # Prevent brute force attacks
async def login_for_access_token(
    request: Request
):
    """
    Handshake Endpoint (with RSA encryption support).
    
    Accepts credentials in two formats for backward compatibility:
    
    1. **RSA-Encrypted** (Recommended for additional security):
       Client encrypts credentials with server's public key before sending.
       - Fetch public key from GET /auth/public-key
       - Encrypt credentials client-side with RSA-OAEP
       - Send encrypted blob in `encrypted_credentials` field
    
    2. **Plaintext over HTTPS** (Legacy support):
       Direct DatabaseConnectionRequest (relies on HTTPS for security).
    
    Server flow:
      1. Decrypt RSA payload (if encrypted) or use plaintext
      2. Validate as DatabaseConnectionRequest
      3. Re-encrypt with Fernet for JWT storage
      4. Create JWT with enhanced security claims
    
    Returns:
        Token: Access token and refresh token
    
    Raises:
        HTTPException: If neither format provided or decryption fails
    
    Example (RSA-encrypted):
        ```json
        {
            "encrypted_credentials": "base64_rsa_encrypted_json...",
            "key_id": "uuid-of-public-key"
        }
        ```
    
    Example (Legacy plaintext):
        ```json
        {
            "database_type": "postgresql",
            "host": "localhost",
            ...
        }
        ```
    """
    
    # Read raw request body
    try:
        body = await request.json()
    except Exception as e:
        logger.error(f"Failed to parse request body: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid JSON in request body"
        )
    
    connection_request = None
    
    # Determine which format was used by checking for encrypted_credentials field
    if "encrypted_credentials" in body:
        # RSA-encrypted credentials (recommended path)
        logger.info("Processing RSA-encrypted credentials")
        
        try:
            rsa = get_rsa_encryption()
            
            encrypted_credentials = body.get("encrypted_credentials")
            key_id = body.get("key_id")
            
            if not encrypted_credentials:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="encrypted_credentials field is required"
                )
            
            # Verify key_id matches (for key rotation support)
            if key_id and key_id != rsa.key_id:
                logger.warning(
                    f"Key ID mismatch: client used {key_id[:8]}..., "
                    f"current key is {rsa.key_id[:8]}..."
                )
                # Continue anyway - key might have rotated recently
            
            # Decrypt RSA payload
            decrypted_json = rsa.decrypt(encrypted_credentials)
            
            # Parse as DatabaseConnectionRequest
            connection_request = DatabaseConnectionRequest.model_validate_json(decrypted_json)
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Failed to decrypt RSA credentials: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Failed to decrypt credentials: {str(e)}"
            )
    
    elif "database_type" in body:
        # Plaintext credentials over HTTPS (legacy path)
        logger.info("Processing plaintext credentials (legacy mode)")
        
        try:
            connection_request = DatabaseConnectionRequest.model_validate(body)
        except Exception as e:
            logger.error(f"Failed to validate connection request: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid connection request: {str(e)}"
            )
    
    else:
        # Neither format detected
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Must provide either encrypted credentials (with 'encrypted_credentials' field) or plaintext credentials (with 'database_type' field)"
        )
    
    # At this point, connection_request is populated (either from RSA or plaintext)
    # Continue with existing Fernet encryption + JWT flow
    
    # 1. Serialize
    creds_json = connection_request.model_dump_json()
    
    # 2. Encrypt with Fernet (for JWT storage)
    encrypted_creds = security.encrypt_data(creds_json)
    
    # 3. Create Access Token (short-lived)
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = security.create_access_token(
        data={"sub": "db_user", "creds": encrypted_creds},
        expires_delta=access_token_expires,
        token_type="access",
        audience="database-api"
    )
    
    # 4. Create Refresh Token (long-lived)
    refresh_token = security.create_refresh_token(
        data={"sub": "db_user", "creds": encrypted_creds}
    )
    
    return {
        "access_token": access_token, 
        "token_type": "bearer",
        "refresh_token": refresh_token
    }


class RefreshRequest(BaseModel):
    refresh_token: str

@router.post("/refresh", response_model=Token)
@limiter.limit("20/minute")  # Allow more frequent refresh token usage
async def refresh_access_token(request: Request, refresh_request: RefreshRequest):
    """
    Refresh access token using a valid refresh token.
    """
    try:
        # 1. Verify Refresh Token
        payload = security.verify_refresh_token(refresh_request.refresh_token)
        
        # 2. Extract Data
        encrypted_creds = payload.get("creds")
        if not encrypted_creds:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token payload")
            
        # 3. Issue New Access Token
        access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        new_access_token = security.create_access_token(
            data={"sub": "db_user", "creds": encrypted_creds},
            expires_delta=access_token_expires,
            token_type="access",
            audience="database-api"
        )
        
        # 4. Issue New Refresh Token (Rotation) - Optional, but good security practice
        # For now, we reuse the existing one if it's still valid, or we could issue a new one.
        # Let's issue a new one to extend the session (sliding expiration).
        new_refresh_token = security.create_refresh_token(
            data={"sub": "db_user", "creds": encrypted_creds}
        )
        
        return {
            "access_token": new_access_token,
            "token_type": "bearer",
            "refresh_token": new_refresh_token
        }
        
    except Exception as e:
        logger.warning(f"Refresh failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
            headers={"WWW-Authenticate": "Bearer"},
        )


class LogoutRequest(BaseModel):
    access_token: str
    refresh_token: Optional[str] = None

@router.post("/logout")
@limiter.limit("30/minute")  # Allow frequent logout requests
async def logout(request: Request, logout_request: LogoutRequest):
    """
    Logout user by revoking tokens.
    """
    revoked_count = 0
    
    # 1. Revoke Access Token
    try:
        # Decode without verification to get JTI and EXP (even if expired, we want to blacklist it)
        payload = jwt.decode(
            logout_request.access_token, 
            settings.SECRET_KEY, 
            algorithms=[settings.ALGORITHM], 
            options={"verify_signature": False, "verify_aud": False}
        )
        jti = payload.get("jti")
        exp = payload.get("exp")
        if jti and exp:
            if security.revoke_token(jti, exp):
                revoked_count += 1
    except Exception as e:
        logger.warning(f"Error revoking access token during logout: {str(e)}")
        
    # 2. Revoke Refresh Token (if provided)
    if logout_request.refresh_token:
        try:
            payload = jwt.decode(
                logout_request.refresh_token, 
                settings.SECRET_KEY, 
                algorithms=[settings.ALGORITHM], 
                options={"verify_signature": False, "verify_aud": False}
            )
            jti = payload.get("jti")
            exp = payload.get("exp")
            if jti and exp:
                if security.revoke_token(jti, exp):
                    revoked_count += 1
        except Exception as e:
            logger.warning(f"Error revoking refresh token during logout: {str(e)}")
            
    return {"message": "Logged out successfully", "revoked_tokens": revoked_count}



@router.post("/tokenize-ai", response_model=AIToken)
@limiter.limit("5/minute")  # Prevent AI token generation abuse
async def tokenize_ai_key(
    request: Request
):
    """
    Encrypts the AI credentials and returns them as a token (with RSA support).
    
    Accepts AI credentials in two formats:
    1. RSA-encrypted (recommended)
    2. Plaintext over HTTPS (legacy)
    
    Server:
      1. Decrypt RSA payload (if encrypted) or use plaintext
      2. Validates the structure.
      3. Encrypts with Fernet.
      4. Wraps it in a JWT with enhanced security claims.
    
    This token is stored in the frontend localStorage instead of the raw key.
    
    Security Update: Reduced expiration from 7 days for better security.
    """
    
    # Read raw request body
    try:
        body = await request.json()
    except Exception as e:
        logger.error(f"Failed to parse request body: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid JSON in request body"
        )
        
    ai_request = None
    
    # Handle RSA-encrypted credentials
    if "encrypted_credentials" in body:
        logger.info("Processing RSA-encrypted AI credentials")
        
        try:
            rsa = get_rsa_encryption()
            
            encrypted_credentials = body.get("encrypted_credentials")
            if not encrypted_credentials:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="encrypted_credentials field is required"
                )
                
            decrypted_json = rsa.decrypt(encrypted_credentials)
            ai_request = AIKeyRequest.model_validate_json(decrypted_json)
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Failed to decrypt RSA AI credentials: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Failed to decrypt AI credentials: {str(e)}"
            )
    
    elif "api_key" in body or "provider" in body:
         # Plaintext (legacy)
         try:
            ai_request = AIKeyRequest.model_validate(body)
         except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid AI request: {str(e)}"
            )
            
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Must provide either 'ai_request' fields or 'encrypted_credentials'"
        )
    
    # 1. Serialize
    creds_json = ai_request.model_dump_json()
    
    # 2. Encrypt
    encrypted_creds = security.encrypt_data(creds_json)
    
    # 3. Create JWT with enhanced security claims
    # AI tokens have 7-day expiration (reduced from 30 days for security)
    ai_token_expires = timedelta(days=settings.AI_TOKEN_EXPIRE_DAYS)
    ai_token = security.create_access_token(
        data={"sub": "ai_user", "ai_creds": encrypted_creds},
        expires_delta=ai_token_expires,
        token_type="ai",
        audience="ai-api"
    )
    
    return {"ai_token": ai_token, "token_type": "bearer"}
