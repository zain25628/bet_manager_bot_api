import sqlalchemy as sa
from sqlalchemy.orm import relationship
from models.DB import Base
from models.Currency import Currency
from common.common import format_datetime, now_iso, format_float


class Transaction(Base):
    """
    Represents a financial transaction, either a deposit or a withdrawal.

    Fields:
        id (int): Primary key.
        user_id (BigInteger): Foreign key to User.
        payment_method_id (int): Foreign key to PaymentMethod.
        account_number (str): Foreign key to PlayerAccount.

        type (str): Type of transaction, either 'deposit' or 'withdraw'.
        amount (float): Amount of the transaction.
        currency (str): 3-letter currency code.

        mobi_operation_id (str): Operation ID from the payment provider.

        # Deposit-specific fields:
        receipt_id (str): Associated receipt ID (for deposits).
        deposit_date (datetime): Date of deposit.

        # Withdrawal-specific fields:
        withdrawal_code (str): Code for withdrawal (for withdrawals).
        payment_info (text): Additional payment info (for withdrawals).

        # Other fields
        status (str): Status of the transaction (default: 'pending').
        created_at (datetime): Creation timestamp.
        completed_at (datetime): Completion timestamp.

        decline_reason (text): Reason for decline, if any.
        fail_reason (text): Reason for failure, if any.
        description (text): Additional description.

    Relationships:
        user: Relationship to User.
        payment_method: Relationship to PaymentMethod.
        player_account: Relationship to PlayerAccount.
        receipt: Relationship to Receipt (for deposits).
    """

    __tablename__ = "transactions"

    id = sa.Column(sa.Integer, primary_key=True, autoincrement=True)
    user_id = sa.Column(
        sa.BigInteger, sa.ForeignKey("users.user_id", ondelete="CASCADE")
    )
    payment_method_id = sa.Column(
        sa.Integer, sa.ForeignKey("payment_methods.id", ondelete="CASCADE")
    )
    account_number = sa.Column(
        sa.String, sa.ForeignKey("player_accounts.account_number", ondelete="CASCADE")
    )

    type = sa.Column(sa.String)  # deposit, withdraw
    amount = sa.Column(sa.Float)
    currency = sa.Column(sa.Enum(Currency))

    mobi_operation_id = sa.Column(sa.String)

    # deposit specific
    receipt_id = sa.Column(sa.String)
    deposit_date = sa.Column(sa.DateTime)

    # withdraw specific
    withdrawal_code = sa.Column(sa.String)
    payment_info = sa.Column(sa.Text)

    status = sa.Column(sa.String, default="pending")

    created_at = sa.Column(sa.DateTime, default=now_iso())
    completed_at = sa.Column(sa.DateTime)

    decline_reason = sa.Column(sa.TEXT)
    fail_reason = sa.Column(sa.TEXT)
    description = sa.Column(sa.TEXT)

    # Relationships
    user = relationship("User", back_populates="transactions")
    payment_method = relationship("PaymentMethod", back_populates="transactions")
    player_account = relationship("PlayerAccount", back_populates="transactions")
    receipt = relationship(
        "Receipt",
        back_populates="transaction",
        uselist=False,
        cascade="all, delete-orphan",
        passive_deletes=True,
        single_parent=True,
    )

    def __str__(self):
        base_str = (
            f"New {self.type.capitalize()} request from {f'@{self.user.username}' if self.user.username else self.user.name}:\n"
            f"Payment Method: <b>{self.payment_method.name}</b>\n"
            f"Account: <code>{self.account_number}</code>\n"
            f"Status: {self.status}\n"
            f"Amount: <code>{format_float(self.amount)}</code> {self.currency}\n"
            f"Created At: {format_datetime(self.created_at)}\n"
        )

        if self.type == "deposit":
            return base_str + (
                f"Receipt ID: <code>{self.receipt_id}</code>\n"
                + (
                    f"Deposit Date: {format_datetime(self.deposit_date)}\n"
                    if self.deposit_date
                    else ""
                )
            )
        else:
            return base_str + (
                f"Withdrawal Code: <code>{self.withdrawal_code}</code>\n"
                f"Payment Info: {self.payment_info}\n"
            )


class Receipt(Base):
    __tablename__ = "receipts"

    id = sa.Column(sa.String, primary_key=True)
    payment_method_id = sa.Column(
        sa.Integer, sa.ForeignKey("payment_methods.id", ondelete="CASCADE")
    )
    amount = sa.Column(sa.Float, nullable=False)
    issued_at = sa.Column(sa.DateTime, default=now_iso())

    transaction_id = sa.Column(
        sa.Integer,
        sa.ForeignKey("transactions.id", ondelete="SET NULL"),
        unique=True,
        nullable=True,
    )

    transaction = relationship(
        "Transaction",
        back_populates="receipt",
        uselist=False,
        cascade="all, delete-orphan",
        passive_deletes=True,
        single_parent=True,
    )
    payment_method = relationship("PaymentMethod", back_populates="receipts")
