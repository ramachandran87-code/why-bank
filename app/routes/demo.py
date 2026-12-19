
from decimal import Decimal
from datetime import datetime, timezone

from botocore.exceptions import ClientError
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.database import accounts_table
from app.services.security import get_current_customer

router = APIRouter(prefix="/demo", tags=["Demo Testing"])


class DemoDeposit(BaseModel):
    account_number: str = Field(pattern=r"^\d{12}$")
    amount: Decimal = Field(gt=0, le=100000)


@router.post("/fund-account")
def fund_demo_account(
    deposit: DemoDeposit,
    customer_id: str = Depends(get_current_customer)
):
    try:
        account = accounts_table.get_item(
            Key={"account_number": deposit.account_number}
        ).get("Item")

        if not account or account["customer_id"] != customer_id:
            raise HTTPException(
                status_code=404,
                detail="Account not found"
            )

        amount = deposit.amount.quantize(Decimal("0.01"))

        response = accounts_table.update_item(
            Key={"account_number": deposit.account_number},
            UpdateExpression="SET balance = balance + :amount",
            ConditionExpression="customer_id = :customer_id AND #status = :active",
            ExpressionAttributeNames={
                "#status": "status"
            },
            ExpressionAttributeValues={
                ":amount": amount,
                ":customer_id": customer_id,
                ":active": "ACTIVE"
            },
            ReturnValues="UPDATED_NEW"
        )

        new_balance = response["Attributes"]["balance"]

        return {
            "message": "Demo funds added successfully",
            "account_number": deposit.account_number,
            "demo_deposit": str(amount),
            "available_balance": str(new_balance),
            "created_at": datetime.now(timezone.utc).isoformat(),
            "notice": "Simulated money only. Not a real bank deposit."
        }

    except HTTPException:
        raise
    except ClientError:
        raise HTTPException(
            status_code=500,
            detail="Unable to add demo funds"
        )
