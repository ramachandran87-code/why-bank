# WHY BANK – Secure Digital Banking Learning Project

WHY BANK is a learning/portfolio project built with FastAPI, Python, AWS DynamoDB,
HTML, CSS and JavaScript. It demonstrates banking-style workflows and DevOps
deployment concepts. It is **not a real bank** and must not be used to store or
transfer real money.

## Features

- Customer registration and login using hashed passwords and JWT bearer tokens
- Customer profile and dashboard
- Savings/current account creation and balance enquiry
- Simulated demo funding (not a real deposit)
- Internal account-to-account transfer with transaction PIN
- Beneficiary add, list and delete
- WHY BANK QR generation and simulated QR payment
- Transaction history and mini statement
- Date-range statement generation and PDF download
- Transaction PIN set and reset
- Responsive browser UI for the above services

## Requirements

- Python 3.12 (the project was developed with Python 3.12)
- AWS CLI configured with access to the required DynamoDB tables
- AWS region configured as `ap-south-1` unless changed in `.env`

## Setup on Windows PowerShell

From the project root:

```powershell
py -3.12 -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Create a `.env` file in the project root. Do not commit or share it:

```env
SECRET_KEY=replace-with-a-long-random-secret
AWS_REGION=ap-south-1
```

Use a new random secret. Never paste the secret, JWT token, or AWS credentials into
chat, source control, screenshots, or public logs.

## DynamoDB tables

The application expects these tables and indexes to exist:

- `WHYBANK_Customers` – partition key `customer_id`; GSI `EmailIndex` on `email`
- `WHYBANK_Accounts` – partition key `account_number`; GSI `CustomerAccountsIndex` on `customer_id`
- `WHYBANK_Transactions` – partition key `transaction_id`; GSI `CustomerTransactionsIndex` on `customer_id`
- `WHYBANK_Beneficiaries` – partition key `beneficiary_id`; GSI `CustomerBeneficiariesIndex` on `customer_id`

The JSON files in the project root contain example GSI definitions. They are reference
files; confirm table names, key types, region and index status in your own AWS account.

## Run

```powershell
uvicorn app.main:app --reload
```

Open:

- `http://127.0.0.1:8000/login`
- `http://127.0.0.1:8000/register`
- `http://127.0.0.1:8000/dashboard-ui`
- `http://127.0.0.1:8000/banking`
- `http://127.0.0.1:8000/docs`
- `http://127.0.0.1:8000/health`

## Important limitations

- Demo funding creates simulated funds only.
- QR payments use a WHY BANK-specific payload; they are not UPI, Google Pay or
  a real payment network.
- This project is not production-ready. It needs independent security review,
  threat modelling, stronger session handling, rate limiting, audit controls,
  idempotency, monitoring, operational controls and regulatory/payment integrations
  before any real financial use.
- The transfer API currently chooses the first account returned for the sender.
  If a customer owns multiple accounts, select an explicit sender account before
  using this workflow or extend the API to accept one.
- Transaction history is queried using the current `customer_id` index and may not
  show incoming transfers for the receiver. The statement endpoint scans the
  transactions table and is suitable only for a small learning dataset.
- The dashboard HTML route is public; the dashboard API itself requires a valid
  JWT. Frontend redirects are not a substitute for server-side access control.
- The current registration flow checks email uniqueness through a GSI query.
  DynamoDB GSIs do not enforce unique email values; a production design should use
  a conditional email registry item or DynamoDB transaction.

## DevOps starter files

- `Dockerfile` builds the FastAPI container image.
- `Jenkinsfile` installs dependencies, compiles the Python app, runs model tests
  and builds the Docker image. It assumes a Linux Jenkins agent with Docker.
- `devops/kubernetes/deployment.yaml` and `service.yaml` provide starter Kubernetes
  manifests. Replace the image placeholder and create the `why-bank-secrets`
  Kubernetes Secret before applying them.
- `.env.example` documents local environment variables.

These are starter configurations, not a fully provisioned production pipeline.
The AWS IAM permissions for DynamoDB, container registry credentials, cluster
access, Terraform infrastructure, Ansible host configuration, and Prometheus /
Grafana monitoring still need to be configured for the target environment.
Keep deployment credentials in a secret manager or CI/CD credentials store,
never in Git.
