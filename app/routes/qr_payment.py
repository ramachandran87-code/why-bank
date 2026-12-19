
from decimal import Decimal
from datetime import datetime, timezone
from uuid import uuid4
from io import BytesIO

import qrcode

from boto3.dynamodb.conditions import Key
from boto3.dynamodb.types import TypeSerializer
from botocore.exceptions import ClientError

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from app.models.qr_payment import QRPaymentRequest, QRPaymentProcess
from app.database import (
    accounts_table,
    customers_table,
    transactions_table
)
from app.services.auth_service import verify_transaction_pin
from app.services.security import get_current_customer


router = APIRouter(
    prefix="/qr-payment",
    tags=["QR Payments"]
)


@router.post("/generate")
def generate_qr(
    request: QRPaymentRequest,
    customer_id: str = Depends(get_current_customer)
):
    try:
        account = accounts_table.get_item(
            Key={"account_number": request.account_number}
        ).get("Item")

        if not account or account["customer_id"] != customer_id:
            raise HTTPException(
                status_code=404,
                detail="Account not found"
            )

        if account["status"] != "ACTIVE":
            raise HTTPException(
                status_code=400,
                detail="Account is not active"
            )

        payment_data = f"WHYBANK|ACCOUNT:{request.account_number}"

        qr = qrcode.make(payment_data)
        image_buffer = BytesIO()
        qr.save(image_buffer, format="PNG")
        image_buffer.seek(0)

        return StreamingResponse(
            image_buffer,
            media_type="image/png",
            headers={
                "Content-Disposition": "attachment; filename=whybank_qr.png"
            }
        )

    except HTTPException:
        raise
    except ClientError:
        raise HTTPException(
            status_code=500,
            detail="Unable to generate QR code"
        )


@router.post("/pay")
def pay_using_qr(
    payment: QRPaymentProcess,
    customer_id: str = Depends(get_current_customer)
):
    try:
        # Validate customer and transaction PIN
        customer = customers_table.get_item(
            Key={"customer_id": customer_id}
        ).get("Item")

        if not customer:
            raise HTTPException(
                status_code=404,
                detail="Customer not found"
            )

        stored_pin = customer.get("transaction_pin")

        if not stored_pin:
            raise HTTPException(
                status_code=403,
                detail="Please set your transaction PIN first"
            )

        if not verify_transaction_pin(payment.pin, stored_pin):
            raise HTTPException(
                status_code=401,
                detail="Incorrect transaction PIN"
            )

        # Validate QR data
        prefix = "WHYBANK|ACCOUNT:"

        if not payment.qr_data.startswith(prefix):
            raise HTTPException(
                status_code=400,
                detail="Invalid WHY BANK QR code"
            )

        receiver_account_number = payment.qr_data[len(prefix):]

        if (
            len(receiver_account_number) != 12
            or not receiver_account_number.isdigit()
        ):
            raise HTTPException(
                status_code=400,
                detail="Invalid receiver account number"
            )

        if payment.sender_account_number == receiver_account_number:
            raise HTTPException(
                status_code=400,
                detail="Cannot pay your own account"
            )

        # Fetch sender and receiver
        sender = accounts_table.get_item(
            Key={"account_number": payment.sender_account_number}
        ).get("Item")

        receiver = accounts_table.get_item(
            Key={"account_number": receiver_account_number}
        ).get("Item")

        if not sender or sender["customer_id"] != customer_id:
            raise HTTPException(
                status_code=404,
                detail="Sender account not found"
            )

        if sender["status"] != "ACTIVE":
            raise HTTPException(
                status_code=400,
                detail="Sender account is not active"
            )

        if not receiver or receiver["status"] != "ACTIVE":
            raise HTTPException(
                status_code=404,
                detail="Receiver account not found or inactive"
            )

        # Validate amount
        amount = Decimal(str(payment.amount)).quantize(
            Decimal("0.01")
        )

        sender_balance = Decimal(str(sender["balance"]))

        if sender_balance < amount:
            raise HTTPException(
                status_code=400,
                detail="Insufficient balance"
            )

        # Create transaction record
        transaction_id = "QR" + uuid4().hex[:12].upper()
        created_at = datetime.now(timezone.utc).isoformat()

        transaction = {
            "transaction_id": transaction_id,
            "customer_id": customer_id,
            "sender_customer_id": customer_id,
            "receiver_customer_id": receiver["customer_id"],
            "sender_account": payment.sender_account_number,
            "receiver_account": receiver_account_number,
            "amount": str(amount),
            "currency": "INR",
            "description": "WHY BANK QR Payment",
            "status": "SUCCESS",
            "created_at": created_at
        }

        serializer = TypeSerializer()

        serialized_transaction = {
            key: serializer.serialize(value)
            for key, value in transaction.items()
        }

        # Atomically debit sender, credit receiver and save transaction
        transactions_table.meta.client.transact_write_items(
            TransactItems=[
                {
                    "Update": {
                        "TableName": accounts_table.name,
                        "Key": {
                            "account_number": serializer.serialize(
                                payment.sender_account_number
                            )
                        },
                        "UpdateExpression": "SET balance = balance - :amount",
                        "ConditionExpression": (
                            "customer_id = :customer_id "
                            "AND #status = :active "
                            "AND balance >= :amount"
                        ),
                        "ExpressionAttributeNames": {
                            "#status": "status"
                        },
                        "ExpressionAttributeValues": {
                            ":amount": serializer.serialize(amount),
                            ":customer_id": serializer.serialize(customer_id),
                            ":active": serializer.serialize("ACTIVE")
                        }
                    }
                },
                {
                    "Update": {
                        "TableName": accounts_table.name,
                        "Key": {
                            "account_number": serializer.serialize(
                                receiver_account_number
                            )
                        },
                        "UpdateExpression": "SET balance = balance + :amount",
                        "ConditionExpression": (
                            "#status = :active "
                            "AND customer_id = :receiver_id"
                        ),
                        "ExpressionAttributeNames": {
                            "#status": "status"
                        },
                        "ExpressionAttributeValues": {
                            ":amount": serializer.serialize(amount),
                            ":active": serializer.serialize("ACTIVE"),
                            ":receiver_id": serializer.serialize(
                                receiver["customer_id"]
                            )
                        }
                    }
                },
                {
                    "Put": {
                        "TableName": transactions_table.name,
                        "Item": serialized_transaction,
                        "ConditionExpression": (
                            "attribute_not_exists(transaction_id)"
                        )
                    }
                }
            ]
        )

        return {
            "message": "QR payment successful",
            "transaction": transaction
        }

    except HTTPException:
        raise
    except ClientError as error:
        error_code = error.response.get("Error", {}).get("Code")

        if error_code == "TransactionCanceledException":
            raise HTTPException(
                status_code=400,
                detail="QR payment failed. Check account balance and status."
            )

        raise HTTPException(
            status_code=500,
            detail="Unable to process QR payment"
        )
