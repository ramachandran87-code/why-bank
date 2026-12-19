from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi import Request
from fastapi import FastAPI
from app.routes import auth, customer, accounts, transactions, demo, beneficiaries, pin, statements, qr_payment, dashboard

app = FastAPI(
    title="WHY BANK",
    description="Secure Digital Banking Application",
    version="1.0.0"
)
app.mount(
    "/static",
    StaticFiles(directory="app/static"),
    name="static"
)

templates = Jinja2Templates(directory="app/templates")

app.include_router(auth.router)
app.include_router(customer.router)
app.include_router(accounts.router)
app.include_router(transactions.router)
app.include_router(demo.router)
app.include_router(beneficiaries.router)
app.include_router(pin.router)
app.include_router(statements.router)
app.include_router(qr_payment.router)
app.include_router(dashboard.router)


@app.get("/")
def home():
    return {
        "message": "Welcome to WHY BANK",
        "status": "Application is running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "WHY BANK"
    }
@app.get("/dashboard-ui")
def dashboard_ui(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={}
    )

@app.get("/login")
def login_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={}
    )


@app.get("/register")
def register_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="register.html",
        context={}
    )

@app.get("/transfer")
def transfer_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="transfer.html",
        context={}
    )


@app.get("/banking")
def banking_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="banking.html",
        context={}
    )
