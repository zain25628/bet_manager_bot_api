import sys
import os

# Add parent directory to path to allow importing existing modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import APIKeyHeader
from api.routers import users, platforms, payment_methods, transactions, admin
from models import init_db

app = FastAPI(
    title="Bet Manager API",
    description="API for managing betting accounts, transactions, and users.",
    version="1.0.0",
)

# Initialize DB
init_db()

# Security
API_KEY_NAME = "X-API-Key"
api_key_header = APIKeyHeader(name=API_KEY_NAME, auto_error=True)

async def get_api_key(api_key_header: str = Depends(api_key_header)):
    # In a real scenario, check against DB or Env
    # For now, we accept a hardcoded key for demonstration or load from Config
    from Config import Config
    # Assuming we add API_KEY to Config or use a default for now
    EXPECTED_API_KEY = os.getenv("SERVICE_API_KEY", "secret-key")
    
    if api_key_header != EXPECTED_API_KEY:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Could not validate credentials"
        )
    return api_key_header

# Include Routers
app.include_router(users.router, prefix="/users", tags=["Users"], dependencies=[Depends(get_api_key)])
app.include_router(platforms.router, prefix="/platforms", tags=["Platforms"], dependencies=[Depends(get_api_key)])
app.include_router(payment_methods.router, prefix="/payment-methods", tags=["Payment Methods"], dependencies=[Depends(get_api_key)])
app.include_router(transactions.router, prefix="/transactions", tags=["Transactions"], dependencies=[Depends(get_api_key)])
app.include_router(admin.router, prefix="/admin", tags=["Admin"], dependencies=[Depends(get_api_key)])

@app.get("/")
async def root():
    return {"message": "Welcome to Bet Manager API"}
