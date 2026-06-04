"""
User Schemas

Pydantic schemas for user-related operations.
"""
from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, EmailStr, Field, field_validator


class UserBase(BaseModel):
    """Base user schema."""
    email: EmailStr
    full_name: Optional[str] = None


class UserCreate(UserBase):
    """Schema for creating a user."""
    password: str = Field(..., min_length=8, max_length=100)
    
    @field_validator("password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        if not any(c.isupper() for c in v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not any(c.islower() for c in v):
            raise ValueError("Password must contain at least one lowercase letter")
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one digit")
        return v


class UserUpdate(BaseModel):
    """Schema for updating a user."""
    full_name: Optional[str] = None
    avatar_url: Optional[str] = None
    gender: Optional[str] = None
    date_of_birth: Optional[datetime] = None
    phone: Optional[str] = None
    height_cm: Optional[float] = Field(None, ge=50, le=300)
    weight_kg: Optional[float] = Field(None, ge=20, le=500)
    body_type: Optional[str] = None


class UserResponse(UserBase):
    """Schema for user response."""
    id: int
    role: str
    is_active: bool
    is_verified: bool
    avatar_url: Optional[str] = None
    gender: Optional[str] = None
    height_cm: Optional[float] = None
    weight_kg: Optional[float] = None
    body_type: Optional[str] = None
    created_at: datetime
    last_login_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class UserLogin(BaseModel):
    """Schema for user login."""
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    """Schema for token response."""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class TokenPayload(BaseModel):
    """Schema for decoded token payload."""
    sub: str
    exp: datetime
    iat: datetime
    type: str
    role: Optional[str] = None


class PasswordChange(BaseModel):
    """Schema for password change."""
    current_password: str
    new_password: str = Field(..., min_length=8, max_length=100)
    
    @field_validator("new_password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        if not any(c.isupper() for c in v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not any(c.islower() for c in v):
            raise ValueError("Password must contain at least one lowercase letter")
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one digit")
        return v


# User Preferences Schemas
class UserPreferenceBase(BaseModel):
    """Base user preference schema."""
    preferred_styles: Optional[List[str]] = Field(default_factory=list)
    preferred_colors: Optional[List[str]] = Field(default_factory=list)
    preferred_brands: Optional[List[str]] = Field(default_factory=list)
    top_size: Optional[str] = None
    bottom_size: Optional[str] = None
    shoe_size: Optional[str] = None
    dress_size: Optional[str] = None
    budget_range_min: Optional[float] = Field(None, ge=0)
    budget_range_max: Optional[float] = Field(None, ge=0)
    prefer_sustainable: bool = False
    prefer_local_brands: bool = False


class UserPreferenceCreate(UserPreferenceBase):
    """Schema for creating user preferences."""
    pass


class UserPreferenceUpdate(UserPreferenceBase):
    """Schema for updating user preferences."""
    excluded_categories: Optional[List[str]] = None
    assistant_personality: Optional[str] = None
    email_notifications: Optional[bool] = None
    recommendation_frequency: Optional[str] = None


class UserPreferenceResponse(UserPreferenceBase):
    """Schema for user preference response."""
    id: int
    user_id: int
    excluded_categories: List[str] = Field(default_factory=list)
    assistant_personality: str = "friendly"
    email_notifications: bool = True
    recommendation_frequency: str = "weekly"
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True
