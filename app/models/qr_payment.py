from pydantic import BaseModel, Field


class QRPaymentRequest(BaseModel):
    account_number: str = Field(
        min_length=12,
        max_length=12,
        pattern=r"^\d{12}$"
    )


class QRPaymentProcess(BaseModel):
    sender_account_number: str = Field(
        min_length=12,
        max_length=12,
        pattern=r"^\d{12}$"
    )

    qr_data: str

    amount: float = Field(
        gt=0,
        le=1000000
    )

    pin: str = Field(
        min_length=4,
        max_length=4,
        pattern=r"^\d{4}$"
    )