
import secrets


def generate_account_number(existing_accounts: dict) -> str:
    while True:
        account_number = str(secrets.randbelow(900000000000) + 100000000000)

        if account_number not in existing_accounts:
            return account_number
