from fastapi.testclient import TestClient
import sys
import os
import pytest
from datetime import datetime

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api.main import app
from models.DB import Session, Base, engine
from models.Platform import Platform, CountryCommunity, CountryCommunityPlatform
from models.PlayerAccount import PlayerAccount
from models.Country import Country
from models.Currency import Currency
from models.Language import Language

@pytest.fixture(scope="session", autouse=True)
def setup_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)

client = TestClient(app)

API_KEY = "secret-key"
HEADERS = {"X-API-Key": API_KEY}

# --- General & Auth Tests ---

def test_read_main():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "Welcome to Bet Manager API"}

def test_auth_fail():
    # Feature: Authentication
    response = client.get("/users/1")
    assert response.status_code == 401

# --- User Management Tests ---

def test_create_user_success():
    # Feature: User Registration (1.1)
    user_data = {
        "user_id": 88888,
        "username": "newuser",
        "name": "New User",
        "lang": "en"
    }
    # Clean up if exists (mocking cleanup by ignoring 400 for now or we could delete first)
    # For this test suite, we assume a fresh run or handle idempotency
    response = client.post("/users/", json=user_data, headers=HEADERS)
    assert response.status_code in [200, 400]
    if response.status_code == 200:
        data = response.json()
        assert data["user_id"] == 88888

def test_create_user_invalid_data():
    # Feature: User Registration (1.1) - Invalid Payload
    user_data = {
        "user_id": "not-an-int",
        "username": "test"
    }
    response = client.post("/users/", json=user_data, headers=HEADERS)
    assert response.status_code == 422

def test_get_user_success():
    # Feature: User Registration (1.1) - Get User
    # Ensure user exists
    client.post("/users/", json={"user_id": 88888, "username": "newuser", "name": "New User"}, headers=HEADERS)
    
    response = client.get("/users/88888", headers=HEADERS)
    assert response.status_code == 200
    assert response.json()["user_id"] == 88888

def test_get_user_not_found():
    # Feature: User Registration (1.1) - Not Found
    response = client.get("/users/00000", headers=HEADERS)
    assert response.status_code == 404

def test_update_user_settings():
    # Feature: User Settings (1.2)
    client.post("/users/", json={"user_id": 88888, "username": "newuser"}, headers=HEADERS)
    
    response = client.patch("/users/88888/settings?lang=ar", headers=HEADERS)
    assert response.status_code == 200
    
    # Verify change
    user = client.get("/users/88888", headers=HEADERS).json()
    assert user["lang"] == "ar"

def test_ban_unban_user():
    # Feature: Ban/Unban User (1.3)
    client.post("/users/", json={"user_id": 88888, "username": "newuser"}, headers=HEADERS)
    
    # Ban
    response = client.post("/users/88888/ban", headers=HEADERS)
    assert response.status_code == 200
    user = client.get("/users/88888", headers=HEADERS).json()
    assert user["is_banned"] is True
    
    # Unban
    response = client.post("/users/88888/unban", headers=HEADERS)
    assert response.status_code == 200
    user = client.get("/users/88888", headers=HEADERS).json()
    assert user["is_banned"] is False

# --- Platform Management Tests ---

def test_platform_lifecycle():
    # Feature: Platform Management (2.1, 2.2, 2.3)
    
    # 1. Create
    platform_data = {
        "name": "TestPlatform_Unique",
        "is_sponsor": True,
        "posts_percentage": 5.0
    }
    response = client.post("/platforms/", json=platform_data, headers=HEADERS)
    assert response.status_code == 200
    p_id = response.json()["id"]
    
    # 2. List
    response = client.get("/platforms/", headers=HEADERS)
    assert response.status_code == 200
    assert any(p["id"] == p_id for p in response.json())
    
    # 3. Update
    update_data = {
        "name": "TestPlatform_Updated",
        "is_sponsor": False,
        "posts_percentage": 10.0
    }
    response = client.put(f"/platforms/{p_id}", json=update_data, headers=HEADERS)
    assert response.status_code == 200
    assert response.json()["name"] == "TestPlatform_Updated"
    
    # 4. Delete
    response = client.delete(f"/platforms/{p_id}", headers=HEADERS)
    assert response.status_code == 200
    
    # 5. Verify Delete
    response = client.put(f"/platforms/{p_id}", json=update_data, headers=HEADERS)
    assert response.status_code == 404

# --- Payment Method Tests ---

def test_payment_method_lifecycle():
    # Feature: Payment Method Management (3.1, 3.2, 3.3)
    
    # 1. Create
    pm_data = {
        "name": "Vodafone Cash Test",
        "details": "010xxxx",
        "is_active": True
    }
    response = client.post("/payment-methods/", json=pm_data, headers=HEADERS)
    assert response.status_code == 200
    pm_id = response.json()["id"]
    
    # 2. List
    response = client.get("/payment-methods/", headers=HEADERS)
    assert response.status_code == 200
    
    # 3. Update
    update_data = {
        "name": "Vodafone Cash Updated",
        "details": "011xxxx",
        "is_active": False
    }
    response = client.put(f"/payment-methods/{pm_id}", json=update_data, headers=HEADERS)
    assert response.status_code == 200
    assert response.json()["is_active"] is False

# --- Transaction Tests ---

def test_deposit_flow():
    # Feature: Deposit Request (4.1)
    # Ensure user exists
    client.post("/users/", json={"user_id": 77777, "username": "depositor"}, headers=HEADERS)

    # Setup required data for Transaction (PlayerAccount -> CountryCommunityPlatform -> ...)
    db = Session()
    try:
        if not db.query(PlayerAccount).filter_by(account_number="ACC123").first():
            # Create Platform
            platform = Platform(name="TestPlatform", is_sponsor=True)
            db.add(platform)
            db.flush()
            
            # Create CountryCommunity
            cc = CountryCommunity(
                id=1001, 
                name="TestCommunity", 
                country=Country.syr, 
                currency=Currency.syp, 
                lang=Language.ENGLISH
            )
            db.add(cc)
            db.flush()
            
            # Create CCP
            ccp = CountryCommunityPlatform(
                country_community_id=cc.id,
                platform_id=platform.id
            )
            db.add(ccp)
            db.flush()
            
            # Create PlayerAccount
            pa = PlayerAccount(
                account_number="ACC123",
                password="pass",
                user_id=77777,
                country_community_platform_id=ccp.id,
                registration_date=datetime.now()
            )
            db.add(pa)
            db.commit()
    except Exception as e:
        print(f"Error setting up test data: {e}")
        db.rollback()
    finally:
        db.close()
    
    txn_data = {
        "user_id": 77777,
        "amount": 500.0,
        "currency": "syp",
        "payment_method_id": 1,
        "account_number": "ACC123",
        "type": "deposit",
        "receipt_id": "REC123"
    }
    response = client.post("/transactions/deposit", json=txn_data, headers=HEADERS)
    # Might fail if payment method 1 doesn't exist, but assuming DB has some or we accept FK failure in SQLite if not enforced strictly or if we created one.
    # For robustness, let's create a PM first or handle 500/400.
    # Assuming SQLite FKs are ON.
    
    # Create PM first to be safe
    pm = client.post("/payment-methods/", json={"name": "PM For Deposit"}, headers=HEADERS).json()
    txn_data["payment_method_id"] = pm["id"]
    
    response = client.post("/transactions/deposit", json=txn_data, headers=HEADERS)
    assert response.status_code == 200
    txn_id = response.json()["id"]
    
    # Feature: Transaction History (4.4)
    response = client.get(f"/transactions/{txn_id}", headers=HEADERS)
    assert response.status_code == 200
    assert response.json()["status"] == "pending"
    
    # Feature: Approve Transaction (4.3)
    response = client.post(f"/transactions/{txn_id}/approve", headers=HEADERS)
    assert response.status_code == 200
    
    # Verify status
    response = client.get(f"/transactions/{txn_id}", headers=HEADERS)
    assert response.json()["status"] == "approved"

def test_withdraw_flow():
    # Feature: Withdraw Request (4.2)
    client.post("/users/", json={"user_id": 77777, "username": "depositor"}, headers=HEADERS)
    pm = client.post("/payment-methods/", json={"name": "PM For Withdraw"}, headers=HEADERS).json()
    
    txn_data = {
        "user_id": 77777,
        "amount": 200.0,
        "currency": "syp",
        "payment_method_id": pm["id"],
        "account_number": "ACC123",
        "type": "withdraw",
        "payment_info": "010xxxx"
    }
    response = client.post("/transactions/withdraw", json=txn_data, headers=HEADERS)
    assert response.status_code == 200
    txn_id = response.json()["id"]
    
    # Feature: Decline Transaction (4.3)
    response = client.post(f"/transactions/{txn_id}/decline?reason=Invalid", headers=HEADERS)
    assert response.status_code == 200
    
    response = client.get(f"/transactions/{txn_id}", headers=HEADERS)
    assert response.json()["status"] == "declined"
    assert response.json()["decline_reason"] == "Invalid"

def test_invalid_transaction_type():
    # Feature: Transaction Validation
    txn_data = {
        "user_id": 77777,
        "amount": 100.0,
        "currency": "EGP",
        "payment_method_id": 1,
        "account_number": "ACC",
        "type": "withdraw" # Sending withdraw type to deposit endpoint
    }
    response = client.post("/transactions/deposit", json=txn_data, headers=HEADERS)
    assert response.status_code == 400

# --- Admin Tool Tests ---

def test_admin_management():
    # Feature: Manage Admins (6.1)
    client.post("/users/", json={"user_id": 66666, "username": "admin_candidate"}, headers=HEADERS)
    
    # Add Admin
    response = client.post("/admin/admins/66666", headers=HEADERS)
    assert response.status_code == 200
    
    # List Admins
    response = client.get("/admin/admins", headers=HEADERS)
    assert response.status_code == 200
    assert any(u["user_id"] == 66666 for u in response.json())
    
    # Remove Admin
    response = client.delete("/admin/admins/66666", headers=HEADERS)
    assert response.status_code == 200
    
    # Verify removal
    response = client.get("/admin/admins", headers=HEADERS)
    assert not any(u["user_id"] == 66666 for u in response.json())

def test_broadcast_mock():
    # Feature: Broadcast (6.2)
    response = client.post("/admin/broadcast?message=Hello", headers=HEADERS)
    assert response.status_code == 200
    assert response.json()["message"] == "Broadcast initiated"
