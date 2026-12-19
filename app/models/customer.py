
from pydantic import BaseModel, EmailStr, Field


class CustomerRegister(BaseModel):
    full_name: str = Field(min_length=3, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class CustomerLogin(BaseModel):
    email: EmailStr
    password: str


class CustomerResponse(BaseModel):
    customer_id: str
    full_name: str
    email: EmailStr

class TransactionPINCreate(BaseModel):
    pin: str = Field(
        min_length=4,
        max_length=4,
        pattern=r"^\d{4}$"
    )


class TransactionPINVerify(BaseModel):
    pin: str = Field(
        min_length=4,
        max_length=4,
        pattern=r"^\d{4}$"
    )

class TransactionPINReset(BaseModel):
    password: str = Field(min_length=8, max_length=128)
    new_pin: str = Field(
        min_length=4,
        max_length=4,
        pattern=r"^\d{4}$"
    )
