
from pydantic import BaseModel, Field


class TransferRequest(BaseModel):
    receiver_account: str = Field(pattern=r"^\d{12}$")
    amount: float = Field(gt=0, le=1000000)
    description: str = Field(default="Bank transfer", max_length=100)
    pin: str = Field(
        min_length=4,
        max_length=4,
        pattern=r"^\d{4}$"
    )
