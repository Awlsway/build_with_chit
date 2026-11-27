"""User administration API models and endpoints.

Phase 3: Wraps existing Accounts class with REST API.
"""
from typing import List, Optional
from pydantic import BaseModel, Field


class UserCreate(BaseModel):
    """Request model for creating a user."""
    username: str = Field(..., min_length=1, max_length=100)
    password: str = Field(..., min_length=8)
    role: str = Field(..., pattern='^(admin|officer|guest)$')


class UserUpdate(BaseModel):
    """Request model for updating a user."""
    role: Optional[str] = Field(None, pattern='^(admin|officer|guest)$')


class PasswordChange(BaseModel):
    """Request model for changing password."""
    new_password: str = Field(..., min_length=8)
    current_password: Optional[str] = None  # Required for self-service


class UserResponse(BaseModel):
    """Response model for user data."""
    username: str
    role: str
    active: bool

    model_config = {'from_attributes': True}


class UserListResponse(BaseModel):
    """Response model for user list."""
    users: List[UserResponse]
    count: int
