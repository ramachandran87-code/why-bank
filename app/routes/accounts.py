
from datetime import datetime, timezone
from decimal import Decimal

from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError
from fastapi import APIRouter, Depends, HTTPException

from app.models.account import AccountCreate
from app.database import accounts_table, customers_table
from app.services.security import get_current_customer
from app.services.account_service import generate_account_number

router = APIRouter(prefix="/accounts", tags=["Bank Accounts"])


@router.post("/create")
def create_account(
    account: AccountCreate,
    customer_id: str = Depends(get_current_customer)
):
    try:
        customer = customers_table.get_item(
            Key={"customer_id": customer_id}
        ).get("Item")

        if not customer:
            raise HTTPException(
                status_code=404,
                detail="Customer not found"
            )

        account_number = generate_account_number({})

        account_data = {
            "account_number": account_number,
            "customer_id": customer_id,
            "account_type": account.account_type,
            "balance": Decimal("0.00"),
            "currency": "INR",
            "status": "ACTIVE",
            "created_at": datetime.now(timezone.utc).isoformat()
        }

        accounts_table.put_item(
            Item=account_data,
            ConditionExpression="attribute_not_exists(account_number)"
        )

        account_data["balance"] = "0.00"

        return {
            "message": "Bank account created successfully",
            "account": account_data
        }

    except HTTPException:
        raise
    except ClientError:
        raise HTTPException(
            status_code=500,
            detail="Unable to create bank account"
        )


@router.get("/my-accounts")
def get_my_accounts(
    customer_id: str = Depends(get_current_customer)
):
    try:
        response = accounts_table.query(
            IndexName="CustomerAccountsIndex",
            KeyConditionExpression=Key("customer_id").eq(customer_id)
        )

        customer_accounts = response.get("Items", [])

        return {
            "customer_id": customer_id,
            "total_accounts": len(customer_accounts),
            "accounts": customer_accounts
        }

    except ClientError:
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve accounts"
        )


@router.get("/{account_number}/balance")
def get_balance(
    account_number: str,
    customer_id: str = Depends(get_current_customer)
):
    try:
        account = accounts_table.get_item(
            Key={"account_number": account_number}
        ).get("Item")

        if not account or account["customer_id"] != customer_id:
            raise HTTPException(
                status_code=404,
                detail="Account not found"
            )

        return {
            "account_number": account_number,
            "available_balance": str(account["balance"]),
            "currency": account["currency"]
        }

    except HTTPException:
        raise
    except ClientError:
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve account balance"
        )
