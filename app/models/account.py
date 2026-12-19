
from pydantic import BaseModel
from typing import Literal


class AccountCreate(BaseModel):
    account_type: Literal["SAVINGS", "CURRENT"] = "SAVINGS"
