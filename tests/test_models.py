from datetime import date

import pytest
from pydantic import ValidationError

from app.models.account import AccountCreate
from app.models.beneficiary import BeneficiaryCreate
from app.models.customer import CustomerRegister, TransactionPINCreate
from app.models.qr_payment import QRPaymentProcess
from app.models.statement import StatementRequest
from app.models.transaction import TransferRequest


def test_customer_registration_model_accepts_valid_data():
    customer = CustomerRegister(
        full_name="Demo Customer",
        email="demo@example.com",
        password="safe-demo-password"
    )
    assert customer.full_name == "Demo Customer"


def test_account_model_defaults_to_savings():
    assert AccountCreate().account_type == "SAVINGS"


def test_transfer_model_rejects_invalid_account_number():
    with pytest.raises(ValidationError):
        TransferRequest(
            receiver_account="1234",
            amount=100,
            pin="1234"
        )


def test_transfer_model_accepts_valid_data():
    transfer = TransferRequest(
        receiver_account="123456789012",
        amount=100,
        pin="1234"
    )
    assert transfer.amount == 100


def test_beneficiary_model_validates_account_number():
    beneficiary = BeneficiaryCreate(
        account_number="123456789012",
        nickname="Rent"
    )
    assert beneficiary.nickname == "Rent"


def test_transaction_pin_must_be_four_digits():
    with pytest.raises(ValidationError):
        TransactionPINCreate(pin="12ab")


def test_statement_model_accepts_date_range():
    statement = StatementRequest(
        start_date=date(2026, 1, 1),
        end_date=date(2026, 1, 31)
    )
    assert statement.end_date > statement.start_date


def test_qr_payment_model_requires_four_digit_pin():
    with pytest.raises(ValidationError):
        QRPaymentProcess(
            sender_account_number="123456789012",
            qr_data="WHYBANK|ACCOUNT:210987654321",
            amount=50,
            pin="123"
        )
