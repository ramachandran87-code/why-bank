
import boto3

from app.config import AWS_REGION

dynamodb = boto3.resource(
    "dynamodb",
    region_name=AWS_REGION
)

customers_table = dynamodb.Table("WHYBANK_Customers")
accounts_table = dynamodb.Table("WHYBANK_Accounts")
transactions_table = dynamodb.Table("WHYBANK_Transactions")
beneficiaries_table = dynamodb.Table("WHYBANK_Beneficiaries")
