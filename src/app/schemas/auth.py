from pydantic import BaseModel, EmailStr, Field


class RegisterResponse(BaseModel):
    message: str
    email: EmailStr


class OTPVerifyRequest(BaseModel):
    email: EmailStr
    code: str = Field(..., min_length=4, max_length=8)


class MessageResponse(BaseModel):
    message: str

class ResendOTPRequest(BaseModel):
    email: EmailStr