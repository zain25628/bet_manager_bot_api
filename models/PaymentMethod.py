import sqlalchemy as sa
from models.DB import Base
from models.Country import Country
from sqlalchemy.orm import relationship, Session

import enum


class PaymentMethodType(enum.Enum):
    deposit = "إيداع"
    withdraw = "سحب"
    both = "إيداع وسحب"


class PaymentMethodMode(enum.Enum):
    auto = "آلي"
    manual = "يدوي"
    stripe = "سترايب"


class PaymentMethod(Base):
    __tablename__ = "payment_methods"

    id = sa.Column(sa.Integer, primary_key=True, autoincrement=True)
    name = sa.Column(sa.String, unique=True)
    details = sa.Column(sa.Text)
    country = sa.Column(sa.Enum(Country))
    type = sa.Column(sa.Enum(PaymentMethodType), default=PaymentMethodType.both)
    mode = sa.Column(sa.Enum(PaymentMethodMode), default=PaymentMethodMode.manual)
    is_active = sa.Column(sa.Boolean, default=True)

    transactions = relationship(
        "Transaction",
        back_populates="payment_method",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    receipts = relationship(
        "Receipt",
        back_populates="payment_method",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    def __str__(self):
        return (
            f"آيدي وسيلة الدفع: <code>{self.id}</code>"
            f"اسم الوسيلة: <b>{self.name}</b>\n"
            f"التفاصيل: <code>{self.details}</code>\n"
            f"النوع: <b>{self.type.value}</b>\n"
            f"الحالة: <i>{'فعال' if self.is_active else 'غير فعال'}</i>\n"
            f"النمط: <b>{self.mode.value}</b>\n"
            f"الدولة: <b>{self.country.value}</b>"
        )

    @classmethod
    def get_payment_methods(
        cls,
        session: Session,
        type=None,
        mode=None,
        country=None,
        is_active=True,
    ):
        """
        Retrieve payment methods filtered by type, mode, country, and is_active.

        Args:
            session: SQLAlchemy session
            type (str, optional): "deposit", "withdraw", or "both"
            mode (str, optional): "auto" or "manual"
            country (str, optional): country code (e.g., "uae")
            is_active (bool, optional): filter only active methods (default True)

        Returns:
            List[PaymentMethod]: List of matching payment methods
        """
        query = session.query(cls)
        if type:
            query = query.filter(cls.type.in_([type, "both"]))
        if mode:
            query = query.filter(cls.mode == mode)
        if country:
            query = query.filter(cls.country == country)
        if is_active is not None:
            query = query.filter(cls.is_active == is_active)
        return query.all()
