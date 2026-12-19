
from uuid import uuid4

from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError
from fastapi import APIRouter, Depends, HTTPException

from app.models.beneficiary import BeneficiaryCreate
from app.database import accounts_table, beneficiaries_table
from app.services.security import get_current_customer

router = APIRouter(
    prefix="/beneficiaries",
    tags=["Beneficiaries"]
)


@router.post("/add")
def add_beneficiary(
    beneficiary: BeneficiaryCreate,
    customer_id: str = Depends(get_current_customer)
):
    try:
        account_number = beneficiary.account_number

        receiver = accounts_table.get_item(
            Key={"account_number": account_number}
        ).get("Item")

        if not receiver or receiver["status"] != "ACTIVE":
            raise HTTPException(
                status_code=404,
                detail="Beneficiary account not found"
            )

        if receiver["customer_id"] == customer_id:
            raise HTTPException(
                status_code=400,
                detail="You cannot add your own account as a beneficiary"
            )

        existing = beneficiaries_table.query(
            IndexName="CustomerBeneficiariesIndex",
            KeyConditionExpression=Key("customer_id").eq(customer_id)
        )

        for item in existing.get("Items", []):
            if item["account_number"] == account_number:
                raise HTTPException(
                    status_code=409,
                    detail="Beneficiary already exists"
                )

        beneficiary_id = "BEN" + uuid4().hex[:10].upper()

        beneficiary_data = {
            "beneficiary_id": beneficiary_id,
            "customer_id": customer_id,
            "account_number": account_number,
            "nickname": beneficiary.nickname
        }

        beneficiaries_table.put_item(
            Item=beneficiary_data,
            ConditionExpression="attribute_not_exists(beneficiary_id)"
        )

        return {
            "message": "Beneficiary added successfully",
            "beneficiary": beneficiary_data
        }

    except HTTPException:
        raise
    except ClientError:
        raise HTTPException(
            status_code=500,
            detail="Unable to add beneficiary"
        )


@router.get("/")
def get_beneficiaries(
    customer_id: str = Depends(get_current_customer)
):
    try:
        response = beneficiaries_table.query(
            IndexName="CustomerBeneficiariesIndex",
            KeyConditionExpression=Key("customer_id").eq(customer_id)
        )

        items = response.get("Items", [])

        return {
            "total_beneficiaries": len(items),
            "beneficiaries": items
        }

    except ClientError:
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve beneficiaries"
        )


@router.delete("/{account_number}")
def delete_beneficiary(
    account_number: str,
    customer_id: str = Depends(get_current_customer)
):
    try:
        response = beneficiaries_table.query(
            IndexName="CustomerBeneficiariesIndex",
            KeyConditionExpression=Key("customer_id").eq(customer_id)
        )

        beneficiary = next(
            (
                item for item in response.get("Items", [])
                if item["account_number"] == account_number
            ),
            None
        )

        if not beneficiary:
            raise HTTPException(
                status_code=404,
                detail="Beneficiary not found"
            )

        beneficiaries_table.delete_item(
            Key={
                "beneficiary_id": beneficiary["beneficiary_id"]
            },
            ConditionExpression="customer_id = :customer_id",
            ExpressionAttributeValues={
                ":customer_id": customer_id
            }
        )

        return {
            "message": "Beneficiary deleted successfully"
        }

    except HTTPException:
        raise
    except ClientError:
        raise HTTPException(
            status_code=500,
            detail="Unable to delete beneficiary"
        )
