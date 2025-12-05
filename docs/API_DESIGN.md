# API Design Document

This document outlines the architecture and design for the API-based version of the Bet Manager system.

## Architecture

- **Framework**: FastAPI (Python)
- **Database**: SQLite (Existing SQLAlchemy models will be reused/adapted)
- **Authentication**: API Key (Header: `X-API-Key`)
- **Documentation**: OpenAPI / Swagger UI (Auto-generated)

## Authentication

All endpoints (except health check) require a valid API Key.
- **Header**: `X-API-Key: <YOUR_SECRET_KEY>`
- **Validation**: The key will be checked against a store of valid keys (Environment variable or Database).

## Endpoints

### 1. User Management

| Method | URL | Description | Feature Ref |
|--------|-----|-------------|-------------|
| `POST` | `/users` | Register a new user | 1.1 |
| `GET` | `/users/{user_id}` | Get user details | 1.1 |
| `PATCH` | `/users/{user_id}` | Update user settings (lang) | 1.2 |
| `POST` | `/users/{user_id}/ban` | Ban a user | 1.3 |
| `POST` | `/users/{user_id}/unban` | Unban a user | 1.3 |

### 2. Platform Management

| Method | URL | Description | Feature Ref |
|--------|-----|-------------|-------------|
| `GET` | `/platforms` | List all platforms | 2.1 |
| `POST` | `/platforms` | Add a new platform | 2.1 |
| `PUT` | `/platforms/{platform_id}` | Update a platform | 2.2 |
| `DELETE` | `/platforms/{platform_id}` | Remove a platform | 2.3 |

### 3. Payment Methods

| Method | URL | Description | Feature Ref |
|--------|-----|-------------|-------------|
| `GET` | `/payment-methods` | List payment methods | 3.3 |
| `POST` | `/payment-methods` | Add a payment method | 3.1 |
| `PUT` | `/payment-methods/{method_id}` | Update a payment method | 3.2 |

### 4. Transactions

| Method | URL | Description | Feature Ref |
|--------|-----|-------------|-------------|
| `POST` | `/transactions/deposit` | Create deposit request | 4.1 |
| `POST` | `/transactions/withdraw` | Create withdraw request | 4.2 |
| `GET` | `/transactions/{transaction_id}` | Get transaction details | 4.4 |
| `GET` | `/users/{user_id}/transactions` | Get user history | 4.4 |
| `POST` | `/transactions/{transaction_id}/approve` | Approve transaction | 4.3 |
| `POST` | `/transactions/{transaction_id}/decline` | Decline transaction | 4.3 |

### 5. Admin Tools

| Method | URL | Description | Feature Ref |
|--------|-----|-------------|-------------|
| `POST` | `/admin/broadcast` | Broadcast message | 6.2 |
| `GET` | `/admin/admins` | List admins | 6.1 |
| `POST` | `/admin/admins` | Add admin | 6.1 |
| `DELETE` | `/admin/admins/{user_id}` | Remove admin | 6.1 |

## Data Schemas (Pydantic)

### UserSchema
```json
{
  "user_id": 123456789,
  "username": "example",
  "name": "John Doe",
  "lang": "ar"
}
```

### TransactionRequest
```json
{
  "user_id": 123456789,
  "amount": 100.0,
  "currency": "EGP",
  "payment_method_id": 1,
  "account_number": "ACC123",
  "type": "deposit",
  "receipt_id": "optional_receipt_id"
}
```

### PlatformSchema
```json
{
  "name": "1xBet",
  "is_sponsor": false,
  "posts_percentage": 10.0
}
```

## Feature Mapping Table

This table maps the original project features to the new API endpoints.

| Feature Name | Description | Original Code (File/Handler) | API Endpoint | Notes |
| :--- | :--- | :--- | :--- | :--- |
| **User Registration** | Register new user | `start.py` / `start_command` | `POST /users` | |
| **User Settings** | Change language | `user_settings.py` / `change_lang_handler` | `PATCH /users/{user_id}/settings` | |
| **Ban User** | Ban user | `admin/ban.py` / `ban_unban_user_handler` | `POST /users/{user_id}/ban` | |
| **Unban User** | Unban user | `admin/ban.py` / `ban_unban_user_handler` | `POST /users/{user_id}/unban` | |
| **List Platforms** | Show platforms | `admin/platform_settings.py` | `GET /platforms` | |
| **Add Platform** | Create platform | `admin/add_platform.py` | `POST /platforms` | |
| **Update Platform** | Edit platform | `admin/update_platform.py` | `PUT /platforms/{id}` | |
| **Remove Platform** | Delete platform | `admin/remove_platform.py` | `DELETE /platforms/{id}` | |
| **List Payment Methods** | Show methods | `admin/payment_methods_settings` | `GET /payment-methods` | |
| **Add Payment Method** | Create method | `admin/payment_methods_settings` | `POST /payment-methods` | |
| **Update Payment Method** | Edit method | `admin/payment_methods_settings` | `PUT /payment-methods/{id}` | |
| **Deposit Request** | User deposit | `transactions_manager/deposit.py` | `POST /transactions/deposit` | |
| **Withdraw Request** | User withdraw | `transactions_manager/withdraw...` | `POST /transactions/withdraw` | |
| **Approve Transaction** | Admin approve | `process_transaction.py` / `approve` | `POST /transactions/{id}/approve` | Missing MobiCash integration |
| **Decline Transaction** | Admin decline | `process_transaction.py` / `decline` | `POST /transactions/{id}/decline` | |
| **Broadcast** | Send message | `admin/broadcast.py` | `POST /admin/broadcast` | Logic needs implementation |
| **List Admins** | Show admins | `admin/show_admins.py` | `GET /admin/admins` | |
| **Add Admin** | Promote user | `admin/add_admin.py` | `POST /admin/admins/{id}` | |
| **Remove Admin** | Demote user | `admin/remove_admin.py` | `DELETE /admin/admins/{id}` | |

