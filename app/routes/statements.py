
from io import BytesIO
from datetime import datetime, time, timedelta, timezone

from boto3.dynamodb.conditions import Key, Attr
from botocore.exceptions import ClientError
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)

from app.models.statement import StatementRequest
from app.database import accounts_table, transactions_table
from app.services.security import get_current_customer

router = APIRouter(
    prefix="/statements",
    tags=["Bank Statements"]
)


def get_customer_statement_transactions(customer_id, request):
    # Find the customer's accounts
    account_response = accounts_table.query(
        IndexName="CustomerAccountsIndex",
        KeyConditionExpression=Key("customer_id").eq(customer_id)
    )

    customer_accounts = account_response.get("Items", [])

    if not customer_accounts:
        raise HTTPException(
            status_code=404,
            detail="No bank account found"
        )

    account_numbers = {
        account["account_number"]
        for account in customer_accounts
    }

    start_datetime = datetime.combine(
        request.start_date,
        time.min,
        tzinfo=timezone.utc
    )

    end_datetime = datetime.combine(
        request.end_date + timedelta(days=1),
        time.min,
        tzinfo=timezone.utc
    )

    # Scan transaction records and filter by customer account numbers
    statement_transactions = []
    scan_kwargs = {
        "FilterExpression": (
            Attr("sender_account").is_in(list(account_numbers))
            | Attr("receiver_account").is_in(list(account_numbers))
        )
    }

    while True:
        response = transactions_table.scan(**scan_kwargs)

        for transaction in response.get("Items", []):
            transaction_date = datetime.fromisoformat(
                transaction["created_at"]
            )

            if transaction_date.tzinfo is None:
                transaction_date = transaction_date.replace(
                    tzinfo=timezone.utc
                )

            if start_datetime <= transaction_date < end_datetime:
                statement_transactions.append(transaction)

        last_key = response.get("LastEvaluatedKey")

        if not last_key:
            break

        scan_kwargs["ExclusiveStartKey"] = last_key

    statement_transactions.sort(
        key=lambda item: item["created_at"],
        reverse=True
    )

    return statement_transactions


@router.post("/generate")
def generate_statement(
    request: StatementRequest,
    customer_id: str = Depends(get_current_customer)
):
    if request.start_date > request.end_date:
        raise HTTPException(
            status_code=400,
            detail="Start date cannot be after end date"
        )

    try:
        statement_transactions = get_customer_statement_transactions(
            customer_id,
            request
        )

        return {
            "customer_id": customer_id,
            "statement_type": "ACCOUNT STATEMENT",
            "start_date": str(request.start_date),
            "end_date": str(request.end_date),
            "total_transactions": len(statement_transactions),
            "transactions": statement_transactions
        }

    except HTTPException:
        raise
    except ClientError:
        raise HTTPException(
            status_code=500,
            detail="Unable to generate account statement"
        )


@router.post("/download-pdf")
def download_statement_pdf(
    request: StatementRequest,
    customer_id: str = Depends(get_current_customer)
):
    if request.start_date > request.end_date:
        raise HTTPException(
            status_code=400,
            detail="Start date cannot be after end date"
        )

    try:
        statement_transactions = get_customer_statement_transactions(
            customer_id,
            request
        )

        buffer = BytesIO()

        document = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=35,
            leftMargin=35,
            topMargin=35,
            bottomMargin=35
        )

        styles = getSampleStyleSheet()
        elements = []

        elements.append(
            Paragraph("WHY BANK - ACCOUNT STATEMENT", styles["Title"])
        )

        elements.append(Spacer(1, 15))

        elements.append(
            Paragraph(
                f"Customer ID: {customer_id}",
                styles["Normal"]
            )
        )

        elements.append(
            Paragraph(
                f"Statement Period: {request.start_date} to {request.end_date}",
                styles["Normal"]
            )
        )

        elements.append(Spacer(1, 20))

        table_data = [
            ["Transaction ID", "Amount (INR)", "Status", "Date"]
        ]

        for transaction in statement_transactions:
            table_data.append([
                transaction["transaction_id"],
                transaction["amount"],
                transaction["status"],
                transaction["created_at"][:10]
            ])

        if not statement_transactions:
            table_data.append([
                "No transactions", "-", "-", "-"
            ])

        table = Table(
            table_data,
            repeatRows=1,
            colWidths=[150, 100, 75, 120]
        )

        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.darkblue),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("PADDING", (0, 0), (-1, -1), 8),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE")
        ]))

        elements.append(table)
        elements.append(Spacer(1, 20))

        elements.append(
            Paragraph(
                f"Total Transactions: {len(statement_transactions)}",
                styles["Heading2"]
            )
        )

        document.build(elements)
        buffer.seek(0)

        return StreamingResponse(
            buffer,
            media_type="application/pdf",
            headers={
                "Content-Disposition": (
                    "attachment; filename=why_bank_statement.pdf"
                )
            }
        )

    except HTTPException:
        raise
    except ClientError:
        raise HTTPException(
            status_code=500,
            detail="Unable to generate PDF statement"
        )
