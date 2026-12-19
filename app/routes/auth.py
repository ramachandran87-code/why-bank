
from uuid import uuid4

from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError
from fastapi import APIRouter, HTTPException, status

from app.models.customer import CustomerRegister, CustomerLogin
from app.services.auth_service import (
    hash_password,
    verify_password,
    create_access_token
)
from app.database import customers_table

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register_customer(customer: CustomerRegister):
    email = customer.email.lower()

    try:
        existing = customers_table.query(
            IndexName="EmailIndex",
            KeyConditionExpression=Key("email").eq(email),
            Limit=1
        )

        if existing.get("Items"):
            raise HTTPException(
                status_code=409,
                detail="Email already registered"
            )

        customer_id = "WHY" + uuid4().hex[:10].upper()

        customers_table.put_item(
            Item={
                "customer_id": customer_id,
                "full_name": customer.full_name,
                "email": email,
                "password": hash_password(customer.password)
            },
            ConditionExpression="attribute_not_exists(customer_id)"
        )

        return {
            "message": "Customer registered successfully",
            "customer_id": customer_id
        }

    except HTTPException:
        raise
    except ClientError:
        raise HTTPException(
            status_code=500,
            detail="Unable to register customer"
        )


@router.post("/login")
def login_customer(customer: CustomerLogin):
    email = customer.email.lower()

    try:
        result = customers_table.query(
            IndexName="EmailIndex",
            KeyConditionExpression=Key("email").eq(email),
            Limit=1
        )

        items = result.get("Items", [])

        if not items or not verify_password(
            customer.password,
            items[0]["password"]
        ):
            raise HTTPException(
                status_code=401,
                detail="Invalid email or password"
            )

        stored_customer = items[0]
        token = create_access_token(stored_customer["customer_id"])

        return {
            "message": "Login successful",
            "customer_id": stored_customer["customer_id"],
            "access_token": token,
            "token_type": "bearer"
        }

    except HTTPException:
        raise
    except ClientError:
        raise HTTPException(
            status_code=500,
            detail="Unable to login"
        )
