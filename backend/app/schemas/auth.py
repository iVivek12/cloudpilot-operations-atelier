from datetime import datetime
from pydantic import BaseModel, EmailStr, Field, ConfigDict
class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)
    full_name: str = Field(min_length=2, max_length=160)
class LoginRequest(BaseModel):
    email: EmailStr
    password: str
class UserRead(BaseModel):
    id: int
    email: EmailStr
    full_name: str
    is_active: bool
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)
class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserRead
class ProfileUpdate(BaseModel):
    full_name: str = Field(min_length=2, max_length=160)
