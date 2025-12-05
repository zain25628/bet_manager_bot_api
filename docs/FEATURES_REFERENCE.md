# Feature Reference

This document serves as the single source of truth for the features of the Bet Manager Bot project. It describes the existing functionality, data models, and flows as understood from the codebase.

## 1. User Management

### 1.1 User Registration / Start
- **Description**: Registers a new user in the database when they start the bot. Sets default language and initializes user data.
- **Files**: `start.py`, `handlers.py`, `models/User.py`
- **Inputs**: Telegram User ID, Username, Name.
- **Outputs**: New `User` record in DB.
- **Flow**: User sends `/start` -> Check if user exists -> Create if not -> Send welcome message.

### 1.2 User Settings
- **Description**: Allows users to change their interface language.
- **Files**: `user/user_settings/user_settings.py`, `models/User.py`
- **Inputs**: Language selection (Callback Query).
- **Outputs**: Updated `lang` field in `User` model.

### 1.3 Ban/Unban User (Admin)
- **Description**: Admins can ban or unban users from using the bot.
- **Files**: `admin/ban/ban.py`, `models/User.py`
- **Inputs**: User ID.
- **Outputs**: Updated `is_banned` field in `User` model.

## 2. Platform Management

### 2.1 Add Platform (Admin)
- **Description**: Admins can add new betting platforms.
- **Files**: `admin/platform_settings/add_platform.py`, `models/Platform.py`
- **Inputs**: Name, Logo, Quotas, Policy (Manual/Excel).
- **Outputs**: New `Platform` record.

### 2.2 Update Platform (Admin)
- **Description**: Admins can update existing platform details.
- **Files**: `admin/platform_settings/update_platform.py`
- **Inputs**: Platform ID, fields to update.
- **Outputs**: Updated `Platform` record.

### 2.3 Remove Platform (Admin)
- **Description**: Admins can remove platforms.
- **Files**: `admin/platform_settings/remove_platform.py`
- **Inputs**: Platform ID.
- **Outputs**: Deleted `Platform` record.

## 3. Payment Method Management

### 3.1 Add Payment Method (Admin)
- **Description**: Admins can add new payment methods (e.g., Vodafone Cash, Instapay).
- **Files**: `admin/payment_methods_settings/handlers.py`, `models/PaymentMethod.py`
- **Inputs**: Name, Details, Country, Type (Deposit/Withdraw/Both), Mode (Auto/Manual).
- **Outputs**: New `PaymentMethod` record.

### 3.2 Update Payment Method (Admin)
- **Description**: Admins can update payment method details or toggle active status.
- **Files**: `admin/payment_methods_settings/handlers.py`
- **Inputs**: Payment Method ID, fields to update.
- **Outputs**: Updated `PaymentMethod` record.

### 3.3 List Payment Methods
- **Description**: Lists available payment methods for users (during transaction) or admins (for management).
- **Files**: `admin/payment_methods_settings/handlers.py`, `models/PaymentMethod.py`
- **Inputs**: Filters (Type, Country, Mode).
- **Outputs**: List of `PaymentMethod` objects.

## 4. Transaction Management

### 4.1 Deposit Request (User)
- **Description**: User requests a deposit to their player account.
- **Files**: `transactions_manager/deposit.py`, `models/Transaction.py`
- **Inputs**: Amount, Payment Method, Player Account, Receipt Image (if manual).
- **Outputs**: New `Transaction` record with type `deposit` and status `pending`.

### 4.2 Withdraw Request (User)
- **Description**: User requests a withdrawal from their player account.
- **Files**: `transactions_manager/withdraw_deposit_listener/withdraw_deposit_listener.py` (inferred), `models/Transaction.py`
- **Inputs**: Amount, Payment Method, Player Account, Payment Info (e.g., wallet number).
- **Outputs**: New `Transaction` record with type `withdraw` and status `pending`.

### 4.3 Process Transaction (Admin)
- **Description**: Admins review pending transactions. They can approve, decline, or edit the amount.
- **Files**: `transactions_manager/process_transaction.py`
- **Inputs**: Transaction ID, Action (Approve/Decline/Edit), Proof (for approval), Reason (for decline).
- **Outputs**: Updated `Transaction` status (`approved`, `declined`, `failed`), updated `completed_at`.
- **Integrations**: `mobi_cash` (for auto-deposit/withdraw if applicable).

### 4.4 Transaction History
- **Description**: Users can view their past transactions.
- **Files**: `user/user_calls/user_calls.py` (inferred)
- **Inputs**: User ID.
- **Outputs**: List of transactions.

## 5. Country & Community Management

### 5.1 Manage Country Communities (Admin)
- **Description**: Admins manage groups of users based on country/currency/language.
- **Files**: `admin/country_community_settings/`
- **Inputs**: Country, Currency, Language.
- **Outputs**: `CountryCommunity` records.

## 6. Admin Tools

### 6.1 Manage Admins
- **Description**: The Owner can add or remove other admins.
- **Files**: `admin/admin_settings/`
- **Inputs**: User ID.
- **Outputs**: Updated `is_admin` flag in `User` model.

### 6.2 Broadcast Message
- **Description**: Admins can send a broadcast message to all users.
- **Files**: `admin/broadcast/broadcast.py`
- **Inputs**: Message content (Text/Media).
- **Outputs**: Messages sent to all users in DB.

### 6.3 ID Lookup
- **Description**: Helper to find User ID or Chat ID.
- **Files**: `admin/admin_calls/admin_calls.py`
- **Inputs**: Forwarded message or Contact.
- **Outputs**: ID string.

## 7. Data Models (Summary)

- **User**: `user_id`, `username`, `name`, `lang`, `is_banned`, `is_admin`.
- **Transaction**: `id`, `user_id`, `type`, `amount`, `currency`, `status`, `payment_method_id`, `account_number`, `receipt_id`, `deposit_date`, `withdrawal_code`, `payment_info`.
- **Platform**: `id`, `name`, `is_sponsor`, `posts_percentage`, `posts_quota`, `daily_quota`, `logo_path`, `create_account_policy`.
- **PaymentMethod**: `id`, `name`, `details`, `country`, `type`, `mode`, `is_active`.
- **PlayerAccount**: Links User to Platform.
- **CountryCommunity**: Grouping logic.

## 8. Integrations

- **Telegram Bot API**: For user interaction.
- **MobiCash**: For automated payment processing (referenced in `process_transaction.py`).
- **OpenAI**: Initialized but usage not fully detailed in scanned files (likely for chat support).
- **Database**: SQLite (via SQLAlchemy).

## 9. Missing or Legacy Features

The following features exist in the original codebase but are not yet fully mapped or implemented in the API layer.

### 9.1 Country Community Management
- **Description**: Managing groups of users based on country/currency/language.
- **Original Location**: `admin/country_community_settings/`
- **Status**: **Missing in API**. Needs new endpoints (CRUD for CountryCommunity).

### 9.2 Edit Transaction Amount
- **Description**: Admins can edit the amount of a pending transaction before approving it.
- **Original Location**: `transactions_manager/process_transaction.py` (`edit_amount_handler`).
- **Status**: **Missing in API**. The current API only supports Approve/Decline. Needs a `PATCH /transactions/{id}` endpoint.

### 9.3 Find ID Utility
- **Description**: Utility for admins to find User ID or Chat ID by forwarding a message.
- **Original Location**: `admin/admin_calls/admin_calls.py` (`find_id_handler`).
- **Status**: **Legacy**. This is a UI-specific tool for Telegram. Might not be needed in a pure API, or could be a utility endpoint.

### 9.4 MobiCash Integration (Automated Payments)
- **Description**: Automated deposit/withdrawal processing using `mobi_cash` utility.
- **Original Location**: `transactions_manager/process_transaction.py` (`confirm_approve` calls `mobi.deposit`).
- **Status**: **Partial**. The API `approve` endpoint updates the DB but does not yet call the `mobi_cash` service. Needs integration.

