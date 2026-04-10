"""
Auth Schemas
"""
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field
from typing import Optional

class Token(BaseModel):
    access_token: str
    token_type: str
    refresh_token: Optional[str] = None

class TokenData(BaseModel):
    # This is what we extract from the JWT
    payload: Optional[str] = None

class AIKeyRequest(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    provider: str
    api_key: str
    model_name: Optional[str] = None


class AIToken(BaseModel):
    ai_token: str
    token_type: str


class UserRegisterRequest(BaseModel):
    email: str
    full_name: str = Field(..., min_length=2, max_length=255)
    password: str = Field(..., min_length=6, max_length=128)
    theme_preference: str = Field(default="light", pattern="^(light|dark)$")


class UserLoginRequest(BaseModel):
    email: str
    password: str = Field(..., min_length=6, max_length=128)


class UserProfileUpdateRequest(BaseModel):
    email: Optional[str] = None
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=255)
    password: Optional[str] = Field(default=None, min_length=6, max_length=128)
    theme_preference: Optional[str] = Field(default=None, pattern="^(light|dark)$")


class UserProfileResponse(BaseModel):
    id: str
    email: str
    full_name: str
    theme_preference: str
    created_at: datetime
    updated_at: datetime


class UserAuthResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str
    user: UserProfileResponse


class UserChatHistoryCreateRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=4000)
    generated_sql: Optional[str] = None
    response_summary: Optional[str] = None
    database_type: Optional[str] = None
    status: str = Field(default="success", pattern="^(success|error|warning|info)$")


class UserChatHistoryResponse(BaseModel):
    id: str
    question: str
    generated_sql: Optional[str] = None
    response_summary: Optional[str] = None
    database_type: Optional[str] = None
    status: str
    created_at: datetime


class UserSavedConnectionCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    database_type: str = Field(..., min_length=1, max_length=50)
    host: str = Field(..., min_length=1, max_length=255)
    port: int = Field(..., ge=0, le=65535)
    username: str = Field(default="", max_length=255)
    password: str = Field(default="", max_length=4000)
    database: Optional[str] = Field(default=None, max_length=255)
    ssl: bool = False
    certificate_path: Optional[str] = None


class UserSavedConnectionResponse(BaseModel):
    id: str
    name: str
    database_type: str
    host: str
    port: int
    username: str
    database: Optional[str] = None
    ssl: bool
    certificate_path: Optional[str] = None
    last_used_at: datetime
    created_at: datetime
    updated_at: datetime


class UserSavedConnectionDetailResponse(UserSavedConnectionResponse):
    password: str


class UserRegistrationOtpRequest(BaseModel):
    email: str
    full_name: str = Field(..., min_length=2, max_length=255)
    password: str = Field(..., min_length=6, max_length=128)
    theme_preference: str = Field(default="light", pattern="^(light|dark)$")


class UserPasswordResetOtpRequest(BaseModel):
    email: str


class UserOtpDeliveryResponse(BaseModel):
    email: str
    purpose: str
    expires_at: datetime
    otp: Optional[str] = None
    verify_token: Optional[str] = None
    send_email: bool = True


class UserOtpVerificationRequest(BaseModel):
    email: Optional[str] = None
    otp: Optional[str] = Field(default=None, min_length=4, max_length=12)
    verify_token: Optional[str] = None


class UserPasswordResetVerificationResponse(BaseModel):
    reset_token: str
    email: str
