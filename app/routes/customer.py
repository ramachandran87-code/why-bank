
from fastapi import APIRouter, Depends, HTTPException
from botocore.exceptions import ClientError

from app.database import customers_table
from app.services.security import get_current_customer

router = APIRouter(prefix="/customer", tags=["Customer"])


@router.get("/profile")
def get_customer_profile(
    customer_id: str = Depends(get_current_customer)
):
    try:
        response = customers_table.get_item(
            Key={"customer_id": customer_id}
        )

        customer = response.get("Item")

        if not customer:
            raise HTTPException(
                status_code=404,
                detail="Customer not found"
            )

        return {
            "customer_id": customer["customer_id"],
            "full_name": customer["full_name"],
            "email": customer["email"]
        }

    except HTTPException:
        raise
    except ClientError:
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve customer profile"
        )
