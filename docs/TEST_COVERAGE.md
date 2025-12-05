# Test Coverage

This document tracks the testing coverage for the Bet Manager API.

## Summary

| Component | Status | Notes |
|-----------|--------|-------|
| Authentication | ✅ Covered | Verified API Key rejection/acceptance |
| User Management | ✅ Covered | Register, Get, Settings, Ban/Unban |
| Platform Management | ✅ Covered | CRUD operations |
| Payment Methods | ✅ Covered | CRUD operations |
| Transactions | ✅ Covered | Deposit/Withdraw creation, History, Approve/Decline |
| Admin Tools | ✅ Covered | Broadcast, Admin Management |

## Detailed Coverage Plan

### 1. User Management
| Endpoint | Feature | Scenarios | Status |
|----------|---------|-----------|--------|
| `POST /users` | User Registration | ✅ Success<br>✅ Duplicate User (400)<br>✅ Invalid Data (422)<br>✅ Auth Fail (403) | ✅ |
| `GET /users/{id}` | Get User | ✅ Success<br>✅ Not Found (404)<br>✅ Auth Fail (403) | ✅ |
| `PATCH /users/{id}/settings` | User Settings | ✅ Success<br>✅ Invalid Enum (422)<br>✅ Not Found (404) | ✅ |
| `POST /users/{id}/ban` | Ban User | ✅ Success<br>✅ Not Found (404) | ✅ |
| `POST /users/{id}/unban` | Unban User | ✅ Success<br>✅ Not Found (404) | ✅ |

### 2. Platform Management
| Endpoint | Feature | Scenarios | Status |
|----------|---------|-----------|--------|
| `GET /platforms` | List Platforms | ✅ Success | ✅ |
| `POST /platforms` | Add Platform | ✅ Success<br>✅ Invalid Data (422) | ✅ |
| `PUT /platforms/{id}` | Update Platform | ✅ Success<br>✅ Not Found (404) | ✅ |
| `DELETE /platforms/{id}` | Remove Platform | ✅ Success<br>✅ Not Found (404) | ✅ |

### 3. Payment Methods
| Endpoint | Feature | Scenarios | Status |
|----------|---------|-----------|--------|
| `GET /payment-methods` | List Methods | ✅ Success | ✅ |
| `POST /payment-methods` | Add Method | ✅ Success<br>✅ Invalid Data (422) | ✅ |
| `PUT /payment-methods/{id}` | Update Method | ✅ Success<br>✅ Not Found (404) | ✅ |

### 4. Transactions
| Endpoint | Feature | Scenarios | Status |
|----------|---------|-----------|--------|
| `POST /transactions/deposit` | Deposit Request | ✅ Success<br>✅ Invalid Type (400)<br>✅ Invalid Data (422) | ✅ |
| `POST /transactions/withdraw` | Withdraw Request | ✅ Success<br>✅ Invalid Type (400) | ✅ |
| `GET /transactions/{id}` | Get Transaction | ✅ Success<br>✅ Not Found (404) | ✅ |
| `GET /users/{id}/transactions` | User History | ✅ Success | ✅ |
| `POST /transactions/{id}/approve` | Approve | ✅ Success<br>✅ Not Found (404) | ✅ |
| `POST /transactions/{id}/decline` | Decline | ✅ Success<br>✅ Not Found (404) | ✅ |

### 5. Admin Tools
| Endpoint | Feature | Scenarios | Status |
|----------|---------|-----------|--------|
| `POST /admin/broadcast` | Broadcast | ✅ Success (Mocked) | ✅ |
| `GET /admin/admins` | List Admins | ✅ Success | ✅ |
| `POST /admin/admins/{id}` | Add Admin | ✅ Success<br>✅ User Not Found (404) | ✅ |
| `DELETE /admin/admins/{id}` | Remove Admin | ✅ Success<br>✅ User Not Found (404) | ✅ |

## Test Files

- `test/api_tests.py`: Main integration tests for API endpoints.

## Gaps & Legacy Features

- **MobiCash Integration**: The `approve` transaction endpoint currently mocks the success and does not call the external MobiCash service. This is a known gap documented in `FEATURES_REFERENCE.md`.
- **Broadcast**: The broadcast endpoint is a placeholder and does not actually send Telegram messages.
