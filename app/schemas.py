from typing import Optional
from pydantic import BaseModel, EmailStr
from datetime import datetime


class UserCreate(BaseModel):
    email: EmailStr
    first_name: str
    last_name: str
    user_tag: str
    phone: str
    password: str


class UserResponse(BaseModel):
    id: int
    email: EmailStr
    first_name: str
    last_name: str
    user_tag: str
    phone: str
    profile_pic: str | None = None

    class config:
        from_attributes = True


class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    user_tag: Optional[str] = None
    phone: Optional[str] = None
    password: Optional[str] = None

    class Config:
        from_atrributes = True


class FriendRequestCreate(BaseModel):
    reciever_id: int

    class Config:
        from_atrributes = True


class FriendRequestResponse(BaseModel):
    id: int
    sender_id: int
    receiver_id: int
    status: str


class MessageSchema(BaseModel):
    sender_id: int
    receiver_id: int
    content: str
    timestamp: datetime

    class Config:
        from_attributes = True
