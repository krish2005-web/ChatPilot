from pydantic import BaseModel,EmailStr,ConfigDict,Field

class UserRegister(BaseModel):
    name:str
    email:EmailStr
    password:str = Field (min_length=8)
    phone_number:str
    

class UserLogin(BaseModel):
    email:EmailStr
    password:str

class TokenResponse(BaseModel):
    access_token:str
    token_type:str
    refresh_token:str

class UserResponse(BaseModel):
    model_config=ConfigDict(from_attributes=True)

    id:int
    name:str
    email:EmailStr
    phone_number:str | None
    role:str
    is_active:bool

class RefreshRequest(BaseModel):
    refresh_token:str

class ForgotPasswordRequest(BaseModel):
    email:EmailStr

class ResetPasswordRequest(BaseModel):
    email:str
    otp:str=Field(pattern=r"^\d{6}$")
    new_password:str=Field(min_length=8)
