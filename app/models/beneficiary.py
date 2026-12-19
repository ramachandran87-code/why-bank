
from pydantic import BaseModel, Field


class BeneficiaryCreate(BaseModel):
    account_number: str = Field(
        min_length=12,
        max_length=12,
        pattern=r"^\d{12}$"
    )
    nickname: str = Field(min_length=2, max_length=50)
