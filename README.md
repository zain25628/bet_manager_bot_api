# Bet Manager API

This project is a betting management system originally built as a Telegram Bot, now transformed into an API-based service. It manages users, betting platforms, payment methods, and financial transactions (deposits/withdrawals).

## Features

- **User Management**: Register, manage settings, ban/unban.
- **Platform Management**: Manage betting platforms and quotas.
- **Payment Methods**: Configure deposit/withdrawal methods.
- **Transactions**: Process deposits and withdrawals with approval workflows.
- **Admin Tools**: Manage admins, broadcast messages.

## API Usage

The system exposes a RESTful API built with FastAPI.

### Authentication

All API endpoints require an API Key.
Pass the key in the header:
`X-API-Key: <YOUR_SECRET_KEY>`

(Default key for testing: `secret-key`)

### Running the API

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Run the server:
   ```bash
   uvicorn api.main:app --reload
   ```

3. Access Documentation:
   - Swagger UI: `http://127.0.0.1:8000/docs`
   - ReDoc: `http://127.0.0.1:8000/redoc`

## Documentation

- **Feature Reference**: [docs/FEATURES_REFERENCE.md](docs/FEATURES_REFERENCE.md) - Detailed description of all system features.
- **API Design**: [docs/API_DESIGN.md](docs/API_DESIGN.md) - API endpoints and schemas.
- **Test Coverage**: [docs/TEST_COVERAGE.md](docs/TEST_COVERAGE.md) - Testing status.

## Project Structure

- `api/`: FastAPI application (Routers, Schemas, Auth).
- `models/`: SQLAlchemy database models.
- `handlers.py` / `main.py`: Original Telegram Bot logic (preserved).
- `docs/`: Project documentation.
