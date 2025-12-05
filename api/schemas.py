from pydantic import BaseModel, field_validator
from typing import Optional, List, Any
from datetime import datetime
from enum import Enum

# Enums
class LanguageEnum(str, Enum):
    ARABIC = "ar"
    ENGLISH = "en"

class TransactionType(str, Enum):
    deposit = "deposit"
    withdraw = "withdraw"

class TransactionStatus(str, Enum):
    pending = "pending"
    approved = "approved"
    declined = "declined"
    failed = "failed"

# User Schemas
class UserBase(BaseModel):
    username: Optional[str] = None
    name: Optional[str] = None
    lang: Optional[LanguageEnum] = LanguageEnum.ARABIC

class UserCreate(UserBase):
    user_id: int

class UserResponse(UserBase):
    user_id: int
    is_banned: bool
    is_admin: bool

    @field_validator('lang', mode='before')
    @classmethod
    def convert_lang(cls, v: Any) -> Any:
        if hasattr(v, 'value'):
            val = str(v.value)
            if "English" in val:
                return LanguageEnum.ENGLISH
            if "العربية" in val:
                return LanguageEnum.ARABIC
        return v

    class Config:
        orm_mode = True

# Platform Schemas
class PlatformBase(BaseModel):
    name: str
    is_sponsor: bool = False
    posts_percentage: float = 0.0
    posts_quota: int = 0
    daily_quota: int = 0
    logo_path: Optional[str] = None
    create_account_policy: Optional[str] = None # Simplified for now

class PlatformCreate(PlatformBase):
    pass

class PlatformResponse(PlatformBase):
    id: int
    join_date: Optional[datetime]

    class Config:
        orm_mode = True

# Payment Method Schemas
class PaymentMethodBase(BaseModel):
    name: str
    details: Optional[str] = None
    country: Optional[str] = None
    type: Optional[str] = "both"
    mode: Optional[str] = "manual"
    is_active: bool = True

class PaymentMethodCreate(PaymentMethodBase):
    pass

class PaymentMethodResponse(PaymentMethodBase):
    id: int

    class Config:
        orm_mode = True

# Transaction Schemas
class TransactionBase(BaseModel):
    amount: float
    currency: str
    payment_method_id: int
    account_number: str
    type: TransactionType

class TransactionCreate(TransactionBase):
    user_id: int
    receipt_id: Optional[str] = None # For deposits
    payment_info: Optional[str] = None # For withdrawals

class TransactionResponse(TransactionBase):
    id: int
    user_id: int
    status: str
    created_at: datetime
    completed_at: Optional[datetime]
    decline_reason: Optional[str]
    fail_reason: Optional[str]

    class Config:
        orm_mode = True
