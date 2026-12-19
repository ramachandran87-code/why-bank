
from botocore.exceptions import ClientError
from fastapi import APIRouter, Depends, HTTPException

from app.models.customer import TransactionPINCreate, TransactionPINReset
from app.database import customers_table
from app.services.auth_service import (
    hash_transaction_pin,
    verify_password
)
from app.services.security import get_current_customer

router = APIRouter(
    prefix="/pin",
    tags=["Transaction PIN"]
)


@router.post("/set")
def set_transaction_pin(
    pin_data: TransactionPINCreate,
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

        if customer.get("transaction_pin"):
            raise HTTPException(
                status_code=409,
                detail="Transaction PIN already set"
            )

        customers_table.update_item(
            Key={"customer_id": customer_id},
            UpdateExpression="SET transaction_pin = :pin",
            ConditionExpression="attribute_not_exists(transaction_pin)",
            ExpressionAttributeValues={
                ":pin": hash_transaction_pin(pin_data.pin)
            }
        )

        return {
            "message": "Transaction PIN set successfully"
        }

    except HTTPException:
        raise
    except ClientError as error:
        if error.response.get("Error", {}).get("Code") == "ConditionalCheckFailedException":
            raise HTTPException(
                status_code=409,
                detail="Transaction PIN already set"
            )

        raise HTTPException(
            status_code=500,
            detail="Unable to set transaction PIN"
        )


@router.post("/reset")
def reset_transaction_pin(
    reset_data: TransactionPINReset,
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

        if not verify_password(
            reset_data.password,
            customer["password"]
        ):
            raise HTTPException(
                status_code=401,
                detail="Incorrect login password"
            )

        customers_table.update_item(
            Key={"customer_id": customer_id},
            UpdateExpression="SET transaction_pin = :pin",
            ExpressionAttributeValues={
                ":pin": hash_transaction_pin(reset_data.new_pin)
            }
        )

        return {
            "message": "Transaction PIN reset successfully"
        }

    except HTTPException:
        raise
    except ClientError:
        raise HTTPException(
            status_code=500,
            detail="Unable to reset transaction PIN"
        )

