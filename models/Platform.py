import sqlalchemy as sa
from models.DB import Base
from models.Country import Country
from models.Language import Language
from models.Currency import Currency
from common.common import format_datetime, now_iso
from sqlalchemy.orm import relationship
import enum


class Policy(enum.Enum):
    manual = "يدوي"
    excel = "Excel"


class Platform(Base):
    __tablename__ = "platforms"

    id = sa.Column(sa.Integer, primary_key=True, autoincrement=True)
    name = sa.Column(sa.String, nullable=False, unique=True)

    is_sponsor = sa.Column(sa.Boolean, default=False)
    posts_percentage = sa.Column(sa.Float, default=0)
    posts_quota = sa.Column(sa.Integer, default=0)
    daily_quota = sa.Column(sa.Integer, default=0)
    logo_path = sa.Column(sa.String)
    create_account_policy = sa.Column(sa.Enum(Policy))

    join_date = sa.Column(sa.DateTime, default=now_iso())

    country_community_platforms = relationship(
        "CountryCommunityPlatform",
        back_populates="platform",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    def __str__(self):
        return (
            f"<b>Platform Details:</b>\n"
            f"Name: <code>{self.name}</code>\n"
            f"Added on:\n<b>{format_datetime(self.join_date)}</b>"
        )

    def __repr__(self):
        return f"Platform(id={self.id}, name={self.name})"


class CountryCommunity(Base):
    __tablename__ = "country_communities"

    id = sa.Column(sa.BigInteger, primary_key=True)
    name = sa.Column(sa.String)
    country = sa.Column(sa.Enum(Country))
    currency = sa.Column(sa.Enum(Currency))
    lang = sa.Column(sa.Enum(Language), default=Language.ENGLISH)
    creation_date = sa.Column(sa.DateTime, default=now_iso())

    # Relationships
    country_community_platforms = relationship(
        "CountryCommunityPlatform",
        back_populates="country_community",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    def __str__(self):
        return (
            f"<b>Country Community Details:</b>\n"
            f"Group ID: <code>{self.id}</code>\n"
            f"Language: <code>{self.lang.value}</code>\n"
            f"Country: <code>{self.country.value}</code>\n"
            f"Currency: <code>{self.currency.value}</code>\n"
            f"Created on:\n<b>{format_datetime(self.creation_date)}</b>"
        )

    def __repr__(self):
        return f"CountryCommunity(id={self.id}, country={self.country})"


class CountryCommunityPlatform(Base):
    __tablename__ = "country_community_platforms"

    id = sa.Column(sa.Integer, primary_key=True, autoincrement=True)
    country_community_id = sa.Column(
        sa.BigInteger, sa.ForeignKey("country_communities.id", ondelete="CASCADE")
    )
    platform_id = sa.Column(
        sa.Integer, sa.ForeignKey("platforms.id", ondelete="CASCADE")
    )
    topic_id = sa.Column(sa.Integer)
    added_date = sa.Column(sa.DateTime, default=now_iso())

    # Relationships
    country_community = relationship(
        "CountryCommunity",
        back_populates="country_community_platforms",
    )
    platform = relationship(
        "Platform",
        back_populates="country_community_platforms",
    )
    player_accounts = relationship(
        "PlayerAccount",
        back_populates="country_community_platform",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    sessions = relationship(
        "UserSession",
        back_populates="country_community_platform",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    mobicash_account = relationship(
        "MobiCashAccount",
        back_populates="country_community_platform",
        cascade="all, delete-orphan",
        passive_deletes=True,
        single_parent=True,  # Important for one-to-one relationships
    )
    create_account_meta_data = relationship(
        "CreateAccountMetaData",
        uselist=False,
        back_populates="country_community_platform",
        cascade="all, delete-orphan",
        passive_deletes=True,
        single_parent=True,  # Important for one-to-one relationships
    )

    def __str__(self):
        return (
            f"<b>Platform Topic Details:</b>\n"
            f"Platform: <code>{self.platform.name}</code>\n"
            f"Topic ID: <code>{self.topic_id}</code>\n"
            f"Added on:\n<b>{format_datetime(self.added_date)}</b>"
        )

    def __repr__(self):
        return f"CountryCommunityPlatform(id={self.id}, community={self.country_community_id}, platform={self.platform_id})"


class CreateAccountMetaData(Base):
    __tablename__ = "create_account_meta_data"

    country_community_platform_id = sa.Column(
        sa.Integer,
        sa.ForeignKey("country_community_platforms.id", ondelete="CASCADE"),
        primary_key=True,
    )
    wlcm = sa.Column(sa.String)
    apk = sa.Column(sa.String)
    reg = sa.Column(sa.String)
    pic = sa.Column(sa.String)

    country_community_platform = relationship(
        "CountryCommunityPlatform", back_populates="create_account_meta_data"
    )


class MobiCashAccount(Base):
    __tablename__ = "mobicash_accounts"

    country_community_platform_id = sa.Column(
        sa.Integer,
        sa.ForeignKey("country_community_platforms.id", ondelete="CASCADE"),
        primary_key=True,
    )
    country = sa.Column(sa.String, primary_key=True)

    hash = sa.Column(sa.String)
    id = sa.Column(sa.Integer)
    password = sa.Column(sa.String)

    country_community_platform = relationship(
        "CountryCommunityPlatform", back_populates="mobicash_account"
    )
