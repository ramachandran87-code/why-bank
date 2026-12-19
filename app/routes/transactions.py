
from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError
from fastapi import APIRouter, Depends, HTTPException

from app.models.transaction import TransferRequest
from app.database import accounts_table, customers_table, transactions_table
from app.services.auth_service import verify_transaction_pin
from app.services.security import get_current_customer

router = APIRouter(prefix="/transactions", tags=["Transactions"])


@router.post("/transfer")
def transfer_money(
    transfer: TransferRequest,
    customer_id: str = Depends(get_current_customer)
):
    try:
        # Verify customer and transaction PIN
        customer = customers_table.get_item(
            Key={"customer_id": customer_id}
        ).get("Item")

        if not customer:
            raise HTTPException(status_code=404, detail="Customer not found")

        stored_pin = customer.get("transaction_pin")

        if not stored_pin:
            raise HTTPException(
                status_code=403,
                detail="Please set your transaction PIN first"
            )

        if not verify_transaction_pin(transfer.pin, stored_pin):
            raise HTTPException(
                status_code=401,
                detail="Incorrect transaction PIN"
            )

        # Find sender account
        sender_result = accounts_table.query(
            IndexName="CustomerAccountsIndex",
            KeyConditionExpression=Key("customer_id").eq(customer_id),
            Limit=1
        )

        sender_accounts = sender_result.get("Items", [])

        if not sender_accounts:
            raise HTTPException(
                status_code=404,
                detail="Sender account not found"
            )

        sender = sender_accounts[0]

        # Find receiver account
        receiver = accounts_table.get_item(
            Key={"account_number": transfer.receiver_account}
        ).get("Item")

        if not receiver or receiver.get("status") != "ACTIVE":
            raise HTTPException(
                status_code=404,
                detail="Receiver account not found"
            )

        if sender["account_number"] == receiver["account_number"]:
            raise HTTPException(
                status_code=400,
                detail="Cannot transfer to the same account"
            )

        amount = Decimal(str(transfer.amount)).quantize(Decimal("0.01"))
        sender_balance = Decimal(str(sender["balance"]))
        receiver_balance = Decimal(str(receiver["balance"]))

        if amount <= 0:
            raise HTTPException(
                status_code=400,
                detail="Invalid transfer amount"
            )

        if sender_balance < amount:
            raise HTTPException(
                status_code=400,
                detail="Insufficient balance"
            )

        transaction_id = "TXN" + uuid4().hex[:12].upper()
        created_at = datetime.now(timezone.utc).isoformat()

        transaction = {
            "transaction_id": transaction_id,
            "customer_id": customer_id,
            "sender_customer_id": customer_id,
            "receiver_customer_id": receiver["customer_id"],
            "sender_account": sender["account_number"],
            "receiver_account": receiver["account_number"],
            "amount": str(amount),
            "currency": "INR",
            "description": transfer.description,
            "status": "SUCCESS",
            "created_at": created_at
        }

        # Update both balances and save transaction atomically
        from boto3.dynamodb.types import TypeSerializer

        serializer = TypeSerializer()

        def serialize_item(item):
            return {
                key: serializer.serialize(value)
                for key, value in item.items()
            }

        transactions_table.meta.client.transact_write_items(
            TransactItems=[
                {
                    "Update": {
                        "TableName": accounts_table.name,
                        "Key": serialize_item({
                            "account_number": sender["account_number"]
                        }),
                        "UpdateExpression": "SET balance = :new_balance",
                        "ConditionExpression": "balance = :old_balance",
                        "ExpressionAttributeValues": {
                            ":new_balance": serializer.serialize(sender_balance - amount),
                            ":old_balance": serializer.serialize(sender_balance)
                        }
                    }
                },
                {
                    "Update": {
                        "TableName": accounts_table.name,
                        "Key": serialize_item({
                            "account_number": receiver["account_number"]
                        }),
                        "UpdateExpression": "SET balance = :new_balance",
                        "ConditionExpression": "balance = :old_balance AND #status = :active",
                        "ExpressionAttributeNames": {
                            "#status": "status"
                        },
                        "ExpressionAttributeValues": {
                            ":new_balance": serializer.serialize(receiver_balance + amount),
                            ":old_balance": serializer.serialize(receiver_balance),
                            ":active": serializer.serialize("ACTIVE")
                        }
                    }
                },
                {
                    "Put": {
                        "TableName": transactions_table.name,
                        "Item": serialize_item(transaction),
                        "ConditionExpression": "attribute_not_exists(transaction_id)"
                    }
                }
            ]
        )

        return {
            "message": "Transfer successful",
            "transaction": transaction
        }

    except HTTPException:
        raise
    except ClientError as error:
        code = error.response.get("Error", {}).get("Code", "")

        if code == "TransactionCanceledException":
            raise HTTPException(
                status_code=409,
                detail="Transfer could not be completed. Please check account balances and try again."
            )

        raise HTTPException(
            status_code=500,
            detail="Unable to complete transfer"
        )


@router.get("/history")
def transaction_history(
    customer_id: str = Depends(get_current_customer)
):
    try:
        response = transactions_table.query(
            IndexName="CustomerTransactionsIndex",
            KeyConditionExpression=Key("customer_id").eq(customer_id)
        )

        items = response.get("Items", [])

        items.sort(
            key=lambda item: item.get("created_at", ""),
            reverse=True
        )

        return {
            "total_transactions": len(items),
            "transactions": items
        }

    except ClientError:
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve transaction history"
        )


@router.get("/mini-statement")
def mini_statement(
    customer_id: str = Depends(get_current_customer)
):
    try:
        response = transactions_table.query(
            IndexName="CustomerTransactionsIndex",
            KeyConditionExpression=Key("customer_id").eq(customer_id)
        )

        items = response.get("Items", [])

        items.sort(
            key=lambda item: item.get("created_at", ""),
            reverse=True
        )

        recent_transactions = items[:5]

        return {
            "customer_id": customer_id,
            "statement_type": "MINI STATEMENT",
            "total_transactions": len(recent_transactions),
            "transactions": recent_transactions
        }

    except ClientError:
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve mini statement"
        )
