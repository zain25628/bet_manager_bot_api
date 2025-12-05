from models.DB import Base
import sqlalchemy as sa
from sqlalchemy.orm import relationship


class PlayerAccount(Base):
    __tablename__ = "player_accounts"

    account_number = sa.Column(sa.String, primary_key=True)
    password = sa.Column(sa.String)
    user_id = sa.Column(
        sa.BigInteger, sa.ForeignKey("users.user_id", ondelete="CASCADE")
    )
    country_community_platform_id = sa.Column(
        sa.BigInteger,
        sa.ForeignKey("country_community_platforms.id", ondelete="CASCADE"),
    )
    registration_date = sa.Column(sa.DateTime)

    user = relationship(
        "User",
        back_populates="player_accounts",
    )
    country_community_platform = relationship(
        "CountryCommunityPlatform",
        back_populates="player_accounts",
    )
    transactions = relationship(
        "Transaction",
        back_populates="player_account",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class PasteAccountGroup(Base):
    __tablename__ = "paste_accounts_groups"

    group_id = sa.Column(sa.Integer, primary_key=True)
    country_community_platform_id = sa.Column(
        sa.BigInteger,
        sa.ForeignKey("country_community_platforms.id", ondelete="CASCADE"),
    )

    country_community_platform = relationship(
        "CountryCommunityPlatform",
    )
