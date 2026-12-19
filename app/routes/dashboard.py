
from decimal import Decimal

from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError
from fastapi import APIRouter, Depends, HTTPException

from app.database import (
    customers_table,
    accounts_table,
    transactions_table,
    beneficiaries_table
)
from app.services.security import get_current_customer


router = APIRouter(
    prefix="/dashboard",
    tags=["Customer Dashboard"]
)


@router.get("/")
def customer_dashboard(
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

        account_response = accounts_table.query(
            IndexName="CustomerAccountsIndex",
            KeyConditionExpression=Key("customer_id").eq(customer_id)
        )

        customer_accounts = account_response.get("Items", [])

        total_balance = sum(
            (Decimal(str(account["balance"])) for account in customer_accounts),
            Decimal("0.00")
        )

        beneficiary_response = beneficiaries_table.query(
            IndexName="CustomerBeneficiariesIndex",
            KeyConditionExpression=Key("customer_id").eq(customer_id)
        )

        customer_beneficiaries = beneficiary_response.get("Items", [])

        transaction_response = transactions_table.query(
            IndexName="CustomerTransactionsIndex",
            KeyConditionExpression=Key("customer_id").eq(customer_id)
        )

        recent_transactions = transaction_response.get("Items", [])

        recent_transactions.sort(
            key=lambda txn: txn.get("created_at", ""),
            reverse=True
        )

        return {
            "customer_name": customer["full_name"],
            "customer_id": customer_id,
            "total_accounts": len(customer_accounts),
            "total_balance": str(total_balance),
            "accounts": customer_accounts,
            "total_beneficiaries": len(customer_beneficiaries),
            "recent_transactions": recent_transactions[:5]
        }

    except HTTPException:
        raise
    except ClientError:
        raise HTTPException(
            status_code=500,
            detail="Unable to load customer dashboard"
        )
