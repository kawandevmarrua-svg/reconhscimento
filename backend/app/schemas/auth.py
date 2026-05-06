from pydantic import BaseModel, EmailStr


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class TokenData(BaseModel):
    sub: str          # user id
    company_id: str
    role: str


class UserCreate(BaseModel):
    name: str
    email: EmailStr
    password: str
    role: str = "viewer"
    company_id: str


class UserResponse(BaseModel):
    id: str
    name: str
    email: str
    role: str
    company_id: str
    is_active: bool

    model_config = {"from_attributes": True}
